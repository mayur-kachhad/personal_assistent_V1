from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    PROJECT_NAME: str = "Personal Assistant API"
    API_V1_STR: str = "/api/v1"
    
    # ── LLM Provider ──────────────────────────────────────────────────
    # "google"     → Native Google Gemini API (implicit context caching built-in)
    # "openrouter" → OpenRouter proxy (broader model selection, no native caching)
    LLM_PROVIDER: str = "openrouter"
    
    # Required when LLM_PROVIDER=google — free at https://aistudio.google.com/apikey
    GOOGLE_API_KEY: str = ""
    
    # Required when LLM_PROVIDER=openrouter — get key at https://openrouter.ai/keys
    OPENROUTER_API_KEY: str = ""
    
    # Model name — "gemini-2.5-flash" for Google, "openrouter/free" for OpenRouter auto-router
    LLM_MODEL: str = "openrouter/free"
    
    # ── Context Window Management ─────────────────────────────────────
    # Maximum conversation history tokens to retain per LLM call.
    # Messages beyond this budget are trimmed (oldest first).
    # Full history is still persisted in the PostgreSQL checkpoint.
    MAX_HISTORY_TOKENS: int = 30000
    
    # PostgreSQL connection for LangGraph checkpointer persistence
    DATABASE_URL: str = "postgresql://postgres:password@postgres:5432/agent_db"
    
    # MCP Docker container URLs
    TASK_MCP_URL: str = "http://task-mcp:8000"
    CALENDAR_MCP_URL: str = "http://calendar-mcp:8000"
    MAIL_MCP_URL: str = "http://mail-mcp:8000"

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

settings = Settings()