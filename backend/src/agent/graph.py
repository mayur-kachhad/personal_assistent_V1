from langchain_core.messages import SystemMessage, AIMessage, trim_messages
from langgraph.graph import StateGraph, START, END
from langgraph.prebuilt import ToolNode, tools_condition
from psycopg import AsyncConnection
from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver
from src.agent.state import AgentState
from src.core.llm import llm, estimate_message_tokens
from src.core.config import settings
from src.mcp_client.manager import get_all_tools

SYSTEM_PROMPT = """You are a highly capable personal executive assistant.
You have access to tools for managing tasks, reading/sending emails, and managing a calendar.
Always be concise. If you are taking an action (like booking a meeting or sending an email), 
confirm the details with the user first unless they have given explicit permission."""

# Tools that modify external state and require user approval before execution
SENSITIVE_TOOLS = {
    "send_mail",
    "create_event",
    "create_task",
    "update_task",
}

# Module-level reference so the connection can be closed on shutdown
_db_conn: AsyncConnection | None = None

# ── Message Trimmer ───────────────────────────────────────────────────
# Configured once at module level, reused on every call_model invocation.
# 
# How it works:
#   strategy="last"    → Keeps the most RECENT messages (trims old ones)
#   start_on="human"   → Trimmed output always starts with a HumanMessage
#                         (avoids orphaned ToolMessages or AI tool_calls)
#   include_system=False → System prompt is injected separately, not in state
#   allow_partial=False  → Never cuts a message in half
#
# The full conversation is still persisted in the PostgreSQL checkpoint.
# Trimming only affects what the LLM *sees* on each invocation.
_message_trimmer = trim_messages(
    max_tokens=settings.MAX_HISTORY_TOKENS,
    strategy="last",
    token_counter=estimate_message_tokens,
    start_on="human",
    include_system=False,
    allow_partial=False,
)


async def close_db_connection():
    """Close the PostgreSQL checkpointer connection. Called on shutdown."""
    global _db_conn
    if _db_conn is not None:
        try:
            await _db_conn.close()
        except Exception as e:
            print(f"Warning: Error closing DB connection: {e}")
        _db_conn = None


async def call_model(state: AgentState):
    """
    The primary node that invokes the LLM.
    
    Context window management happens in two layers:
    
    1. MESSAGE TRIMMING (this function):
       Conversation history is trimmed to MAX_HISTORY_TOKENS before sending.
       Old messages are dropped (oldest first), keeping the most recent ones.
       This prevents unbounded context growth and keeps costs predictable.
    
    2. CONTEXT CACHING (LLM provider level):
       When using Google Gemini (native API), the API automatically caches
       the request prefix — i.e., the SystemMessage + tool definitions that
       are identical across every call. This means:
       
       ┌──────────────────────────────────────────────────────┐
       │ First call:                                          │
       │   [SystemPrompt + Tools]  →  PROCESSED + CACHED     │
       │   [Conversation History]  →  PROCESSED              │
       │                                                      │
       │ Subsequent calls (same session):                     │
       │   [SystemPrompt + Tools]  →  CACHE HIT (free!)      │
       │   [Conversation History]  →  PROCESSED              │
       └──────────────────────────────────────────────────────┘
       
       The ~810 tokens of system prompt + tool schemas are only
       processed ONCE, then served from cache on every subsequent call.
    """
    messages = state.get("messages", [])
    
    # ── Step 1: Trim conversation history ──────────────────────────────
    # Keeps only the most recent messages within the token budget.
    # Example: if MAX_HISTORY_TOKENS=30000 and history has 50K tokens,
    # the oldest ~20K tokens of messages are dropped.
    trimmed = _message_trimmer.invoke(messages)
    
    # ── Step 2: Build invocation payload ───────────────────────────────
    # System prompt is prepended for invocation only — NOT saved to state.
    # This ensures it's always at the very start of the message list,
    # which is critical for implicit context caching to work (the API
    # detects identical prefixes and serves them from cache).
    invocation_messages = [SystemMessage(content=SYSTEM_PROMPT)] + trimmed

    # Tool definitions are cached in manager.py after first fetch
    tools = await get_all_tools()
    model_with_tools = llm.bind_tools(tools)
    
    # ── Step 3: Invoke the model ───────────────────────────────────────
    response = await model_with_tools.ainvoke(invocation_messages)
    
    # Return ONLY the new response so LangGraph appends it cleanly.
    # The full (untrimmed) history remains in the PostgreSQL checkpoint.
    return {"messages": [response]}


def route_by_sensitivity(state: AgentState) -> str:
    """Routing function: returns 'safe' or 'sensitive' based on pending tool calls."""
    messages = state.get("messages", [])
    last_message = messages[-1] if messages else None
    
    if not isinstance(last_message, AIMessage) or not last_message.tool_calls:
        return "safe"
    
    # If ANY pending tool call is sensitive, require approval
    for tool_call in last_message.tool_calls:
        if tool_call["name"] in SENSITIVE_TOOLS:
            return "sensitive"
    
    return "safe"


async def build_graph():
    """Compiles the LangGraph StateMachine asynchronously with persistent checkpointing."""
    global _db_conn
    
    workflow = StateGraph(AgentState)
    workflow.add_node("agent", call_model)
    
    tools = await get_all_tools()
    tool_node = ToolNode(tools)
    
    # Two separate tool nodes: safe tools execute immediately, sensitive tools are gated
    workflow.add_node("tools", tool_node)
    workflow.add_node("sensitive_tools", tool_node)

    workflow.add_edge(START, "agent")
    
    # Route from agent: if tools are needed, check sensitivity; otherwise end
    workflow.add_conditional_edges(
        "agent",
        tools_condition,
        {"tools": "sensitivity_gate", END: END}
    )
    
    # Pass-through node for routing decisions — returns empty dict to avoid
    # re-processing messages via add_messages and streaming unnecessary data
    workflow.add_node("sensitivity_gate", lambda state: {})
    
    # From the gate, route to safe or sensitive tool execution
    workflow.add_conditional_edges(
        "sensitivity_gate",
        route_by_sensitivity,
        {"safe": "tools", "sensitive": "sensitive_tools"}
    )
    
    workflow.add_edge("tools", "agent")
    workflow.add_edge("sensitive_tools", "agent")
    
    # Set up persistent PostgreSQL checkpointer
    _db_conn = await AsyncConnection.connect(
        settings.DATABASE_URL, 
        autocommit=True,
        prepare_threshold=0
    )
    checkpointer = AsyncPostgresSaver(_db_conn)
    await checkpointer.setup()
    
    # interrupt_before targets the actual node name — pauses before sensitive tool execution
    return workflow.compile(
        checkpointer=checkpointer,
        interrupt_before=["sensitive_tools"]
    )