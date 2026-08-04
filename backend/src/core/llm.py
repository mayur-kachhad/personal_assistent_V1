import logging
from typing import List
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import BaseMessage
from src.core.config import settings

logger = logging.getLogger(__name__)


def get_llm() -> BaseChatModel:
    """
    Create the LLM instance based on the configured provider.
    
    Provider differences for context handling:
    
    ┌─────────────┬──────────────────────────────────────────────────────┐
    │ google      │ Native Google Gemini API.                           │
    │             │ → Implicit context caching is AUTOMATIC.            │
    │             │   The API detects repeated prefixes (system prompt  │
    │             │   + tool definitions) and caches them server-side.  │
    │             │   Subsequent calls with the same prefix skip        │
    │             │   reprocessing those tokens entirely.               │
    │             │ → Free tier: 15 RPM, 1M tokens/day.                │
    ├─────────────┼──────────────────────────────────────────────────────┤
    │ openrouter  │ OpenAI-compatible proxy with many models.           │
    │             │ → No native context caching.                        │
    │             │ → Full prefix (system + tools) re-sent every call.  │
    │             │ → Free tier varies by model.                        │
    └─────────────┴──────────────────────────────────────────────────────┘
    """
    provider = settings.LLM_PROVIDER.lower()
    
    if provider == "google":
        from langchain_google_genai import ChatGoogleGenerativeAI
        
        if not settings.GOOGLE_API_KEY:
            raise ValueError(
                "GOOGLE_API_KEY is required when LLM_PROVIDER=google. "
                "Get a free key at https://aistudio.google.com/apikey"
            )
        
        logger.info(
            "LLM Provider: Google Gemini (native API with implicit context caching). "
            f"Model: {settings.LLM_MODEL}"
        )
        return ChatGoogleGenerativeAI(
            model=settings.LLM_MODEL,
            google_api_key=settings.GOOGLE_API_KEY,
            temperature=0.0,
            max_output_tokens=4096,
            max_retries=2,
        )
    
    elif provider == "openrouter":
        from langchain_openai import ChatOpenAI
        
        if not settings.OPENROUTER_API_KEY:
            raise ValueError(
                "OPENROUTER_API_KEY is required when LLM_PROVIDER=openrouter. "
                "Get a key at https://openrouter.ai/keys"
            )
        
        logger.info(
            "LLM Provider: OpenRouter (no context caching). "
            f"Model: {settings.LLM_MODEL}"
        )
        return ChatOpenAI(
            model=settings.LLM_MODEL,
            openai_api_key=settings.OPENROUTER_API_KEY,
            openai_api_base="https://openrouter.ai/api/v1",
            temperature=0.0,
            max_tokens=4096,
            max_retries=2,
        )
    
    else:
        raise ValueError(
            f"Unknown LLM_PROVIDER '{provider}'. Use 'google' or 'openrouter'."
        )


def estimate_message_tokens(messages: List[BaseMessage]) -> int:
    """
    Fast token estimation for message trimming.
    
    Uses ~4 characters per token heuristic (standard for English text).
    Intentionally approximate — exact counting would require a Google API call
    (count_tokens) which adds ~100ms latency per trim. A ±10% margin is fine
    since MAX_HISTORY_TOKENS already includes a safety buffer.
    
    Per-message overhead accounts for role tags, separators, and metadata
    that the API adds to each message during tokenization.
    """
    total = 0
    for msg in messages:
        # Message content tokens
        content = msg.content if isinstance(msg.content, str) else str(msg.content)
        total += len(content) // 4 + 10  # +10 for per-message framing overhead
        
        # Tool call arguments (AIMessage with tool_calls)
        if hasattr(msg, 'tool_calls') and msg.tool_calls:
            for tc in msg.tool_calls:
                # Tool name + arguments JSON
                total += len(tc.get("name", "")) // 4 + 5
                total += len(str(tc.get("args", {}))) // 4
    
    return total


# ── Global LLM Instance ──────────────────────────────────────────────
# Created once at module import time. When using Google Gemini, implicit
# caching kicks in automatically from the very first call.
llm = get_llm()