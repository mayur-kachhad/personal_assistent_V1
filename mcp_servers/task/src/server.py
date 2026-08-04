from mcp.server.fastmcp import FastMCP
from typing import Optional
from . import database

# Initialize FastMCP server
mcp = FastMCP("Task Manager", host="0.0.0.0", port=8000)

@mcp.tool()
async def create_task(title: str, description: Optional[str] = None) -> str:
    """Create a new task in the database."""
    try:
        new_task = await database.create_task(title, description)
        return f"Task created successfully: ID {new_task['id']} - {new_task['title']}"
    except Exception as e:
        return f"Failed to create task: {str(e)}"

@mcp.tool()
async def list_tasks(status: Optional[str] = None) -> str:
    """List all tasks. Optionally filter by status ('pending' or 'completed')."""
    try:
        tasks = await database.list_tasks(status)
        if not tasks:
            return "No tasks found."
        
        result = []
        for t in tasks:
            desc = f" - {t['description']}" if t['description'] else ""
            result.append(f"[{t['id']}] {t['title']} ({t['status']}){desc}")
        return "\n".join(result)
    except Exception as e:
        return f"Failed to retrieve tasks: {str(e)}"

@mcp.tool()
async def update_task(task_id: int, title: Optional[str] = None, description: Optional[str] = None, status: Optional[str] = None) -> str:
    """Update an existing task (title, description, or status)."""
    try:
        updated = await database.update_task(
            task_id=task_id,
            title=title,
            description=description,
            status=status
        )
        return f"Task {updated['id']} updated successfully. Current status: {updated['status']}"
    except Exception as e:
        return f"Failed to update task: {str(e)}"

if __name__ == "__main__":
    # Runs an SSE HTTP server on port 8000, bound to all network interfaces (0.0.0.0)
    mcp.run(transport='sse')