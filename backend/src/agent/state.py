from typing import TypedDict, Annotated, List, Optional
from langchain_core.messages import AnyMessage
from langgraph.graph.message import add_messages

class AgentState(TypedDict):
    # The standard conversation history. 
    # 'add_messages' ensures new messages are appended to the list.
    messages: Annotated[List[AnyMessage], add_messages]
    
    # --- Dashboard UI State ---
    # These keys exist specifically so your React frontend can listen to the SSE stream
    # and instantly update widgets when these values change.
    ui_tasks: Optional[List[dict]]
    ui_calendar_events: Optional[List[dict]]