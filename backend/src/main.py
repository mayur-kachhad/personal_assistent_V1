from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from src.core.config import settings
from src.api.v1 import stream
from src.agent.graph import build_graph, close_db_connection
from src.mcp_client.manager import close_connections

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Build the agent graph at startup; clean up MCP sessions at shutdown."""
    app.state.agent_graph = await build_graph()
    print("Agent graph compiled and ready.")
    yield
    # Shutdown: close all MCP SSE connections and the DB checkpointer connection
    await close_connections()
    await close_db_connection()
    print("MCP connections and DB connection closed.")

app = FastAPI(
    title=settings.PROJECT_NAME,
    openapi_url=f"{settings.API_V1_STR}/openapi.json",
    lifespan=lifespan
)

# Allow React frontend to connect
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:5173"], # React/Vite defaults
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register routes
app.include_router(stream.router, prefix=settings.API_V1_STR)

@app.get("/health")
async def health_check():
    return {"status": "online", "orchestrator": "ready"}