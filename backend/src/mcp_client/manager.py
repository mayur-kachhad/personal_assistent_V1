import asyncio
from typing import List, Dict, Any
from contextlib import AsyncExitStack
from pydantic import BaseModel, create_model
from mcp import ClientSession
from mcp.client.sse import sse_client
from langchain_core.tools import StructuredTool

from src.core.config import settings

_stack = AsyncExitStack()
_sessions: Dict[str, ClientSession] = {}

# CRITICAL FIX: Cache the wrapped tools globally so the agent doesn't fetch them on every single loop
_cached_tools: List[StructuredTool] = []

async def close_connections():
    """Cleanly close all MCP SSE sessions and reset caches. Called on shutdown."""
    global _cached_tools, _sessions, _stack
    try:
        await _stack.aclose()
    except Exception as e:
        print(f"Warning: Error closing MCP connections: {e}")
    _stack = AsyncExitStack()
    _sessions = {}
    _cached_tools = []

def reset_cache():
    """Invalidate the tool cache so tools are re-fetched on the next call."""
    global _cached_tools
    _cached_tools = []

async def connect_to_mcp(server_name: str, server_url: str) -> ClientSession:
    """Establishes an SSE connection to a single MCP server."""
    if server_name in _sessions:
        return _sessions[server_name]

    try:
        # CRITICAL FIX: Removed the hardcoded "/sse" since we now include it in the .env URL
        sse_transport = await _stack.enter_async_context(sse_client(server_url))
        read_stream, write_stream = sse_transport
        
        session = await _stack.enter_async_context(ClientSession(read_stream, write_stream))
        await session.initialize()
        
        _sessions[server_name] = session
        return session
    except Exception as e:
        print(f"Failed to connect to {server_name} at {server_url}: {e}")
        raise

async def get_all_tools() -> List[StructuredTool]:
    """Connects to MCP servers, retrieves tools, and wraps them. Uses caching for speed."""
    global _cached_tools
    if _cached_tools:
        return _cached_tools

    servers = {
        "task": settings.TASK_MCP_URL,
        "calendar": settings.CALENDAR_MCP_URL,
        "mail": settings.MAIL_MCP_URL
    }
    
    langchain_tools = []
    
    for name, url in servers.items():
        try:
            session = await connect_to_mcp(name, url)
            mcp_tools_response = await session.list_tools()
            
            for mcp_tool in mcp_tools_response.tools:
                tool_wrapper = _wrap_mcp_tool(session, mcp_tool)
                langchain_tools.append(tool_wrapper)
                
        except Exception as e:
            print(f"Warning: Could not load tools from {name} server. {e}")
            
    _cached_tools = langchain_tools
    return langchain_tools

def _wrap_mcp_tool(session: ClientSession, mcp_tool: Any) -> StructuredTool:
    """Translates an MCP tool definition into a LangChain tool definition."""
    
    schema_props = mcp_tool.inputSchema.get("properties", {})
    required_fields = mcp_tool.inputSchema.get("required", [])
    
    fields = {}
    for key, value in schema_props.items():
        # CRITICAL FIX: Better type mapping so the LLM parses arrays and ints correctly
        val_type = value.get("type")
        if val_type == "string":
            field_type = str
        elif val_type == "integer":
            field_type = int
        elif val_type == "number":
            field_type = float
        elif val_type == "boolean":
            field_type = bool
        elif val_type == "array":
            field_type = list
        else:
            field_type = str  # Safe fallback — Pydantic v2 can fail with Any
            
        default = ... if key in required_fields else None
        fields[key] = (field_type, default)
        
    DynamicSchema = create_model(f"{mcp_tool.name}Schema", **fields)
    
    async def _tool_caller(**kwargs) -> str:
        try:
            result = await session.call_tool(mcp_tool.name, arguments=kwargs)
            return "\n".join([c.text for c in result.content if hasattr(c, 'text')])
        except Exception as e:
            return f"Error executing {mcp_tool.name}: {str(e)}"
            
    return StructuredTool(
        name=mcp_tool.name,
        description=mcp_tool.description,
        args_schema=DynamicSchema,
        func=None,  
        coroutine=_tool_caller
    )