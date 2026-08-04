import json
from fastapi import APIRouter, Request
from pydantic import BaseModel
from sse_starlette.sse import EventSourceResponse
from langchain_core.messages import BaseMessage, ToolMessage

router = APIRouter()

class ChatRequest(BaseModel):
    message: str = ""
    thread_id: str = "default-thread"
    # Added to handle frontend approval when a tool execution is paused
    approve_tool: bool = False

# Custom JSON encoder to handle LangChain message objects
class MessageEncoder(json.JSONEncoder):
    def default(self, obj):
        if isinstance(obj, BaseMessage):
            result = {"type": obj.type, "content": obj.content}
            # Include tool_calls if present (for AIMessage with tool invocations)
            if hasattr(obj, 'tool_calls') and obj.tool_calls:
                result["tool_calls"] = obj.tool_calls
            return result
        return super().default(obj)

@router.post("/chat/stream")
async def stream_agent_execution(request: Request, payload: ChatRequest):
    # Read the graph that was compiled at startup via the lifespan
    agent_graph = request.app.state.agent_graph

    # Reject empty messages that aren't approval/rejection actions
    if not payload.message.strip() and not payload.approve_tool:
        from starlette.responses import JSONResponse
        return JSONResponse(
            status_code=400,
            content={"detail": "Message cannot be empty"}
        )

    async def event_generator():
        try:
            config = {"configurable": {"thread_id": payload.thread_id}}
            
            # Check if we are currently interrupted waiting for approval
            state = await agent_graph.aget_state(config)
            is_interrupted = state.next and "sensitive_tools" in state.next
            
            if is_interrupted and not payload.approve_tool:
                # User rejected or provided feedback. We must mock the tool output to prevent ToolNode crash.
                last_message = state.values.get("messages", [])[-1]
                tool_messages = []
                
                # Create a ToolMessage for every pending tool call indicating rejection
                if hasattr(last_message, 'tool_calls') and last_message.tool_calls:
                    for tc in last_message.tool_calls:
                        tool_messages.append(
                            ToolMessage(
                                name=tc["name"],
                                tool_call_id=tc["id"],
                                content=f"User rejected the action. Feedback: {payload.message}"
                            )
                        )
                
                # Update the state, acting as if the sensitive_tools node ran and produced this error
                await agent_graph.aupdate_state(config, {"messages": tool_messages}, as_node="sensitive_tools")
                
                # Now we resume with no new inputs, graph will route back to the agent
                inputs = None
            else:
                # Standard flow: if approving a currently-interrupted graph, pass None to resume.
                # Otherwise, it's a new chat message.
                if payload.approve_tool:
                    if not is_interrupted:
                        # User sent approve but graph is not actually paused — nothing to resume
                        yield {
                            "event": "state_update",
                            "data": json.dumps({"agent": {"messages": [{"type": "ai", "content": "There is no pending action to approve."}]}})
                        }
                        return
                    inputs = None
                else:
                    inputs = {"messages": [("user", payload.message)]}
            
            # Stream the graph execution dynamically
            async for output in agent_graph.astream(inputs, config=config, stream_mode="updates"):
                if await request.is_disconnected():
                    break
                
                # Debug: log what we're streaming so we can diagnose issues
                print(f"[STREAM DEBUG] Streaming output keys: {list(output.keys())}", flush=True)
                for node_name, node_data in output.items():
                    if isinstance(node_data, dict) and "messages" in node_data:
                        for msg in node_data["messages"]:
                            print(f"[STREAM DEBUG]   {node_name} -> type={getattr(msg, 'type', 'unknown')}, content_len={len(str(getattr(msg, 'content', '')))}, tool_calls={bool(getattr(msg, 'tool_calls', None))}", flush=True)
                    
                yield {
                    "event": "state_update",
                    "data": json.dumps(output, cls=MessageEncoder)
                }
                
            # Check if the graph has paused because it requires user approval to use a tool
            state = await agent_graph.aget_state(config)
            if state.next and "sensitive_tools" in state.next:
                yield {
                    "event": "interrupt",
                    "data": json.dumps({
                        "requires_approval": True, 
                        "message": "The agent wants to execute a sensitive action. Do you approve?"
                    })
                }
        except Exception as e:
            import traceback
            traceback.print_exc()
            yield {
                "event": "error",
                "data": json.dumps({"message": f"Server error: {str(e)}"})
            }

    return EventSourceResponse(event_generator())