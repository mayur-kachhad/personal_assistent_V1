# Personal Assistant Backend

The core orchestrator for the Personal Assistant, built with FastAPI and LangGraph.

## Overview

This backend acts as the central brain of the system. It leverages LangGraph to create complex, stateful AI workflows and uses PostgreSQL for persistent checkpointing. It communicates with various MCP (Model Context Protocol) servers to provide the LLM with tools like calendar management, email handling, and task tracking.

## Tech Stack

- **Framework**: FastAPI
- **AI/LLM**: LangChain, LangGraph
- **Database**: PostgreSQL (via `psycopg`)
- **Integration**: MCP Client (SSE Starlette)
- **Providers**: Google Gemini, OpenRouter (fallback)

## Environment Variables

Check `.env.example` for the required environment variables. Key configurations include:

- `DATABASE_URL`: PostgreSQL connection string.
- LLM API Keys (e.g., `GOOGLE_API_KEY`).
- MCP Server URLs (e.g., `TASK_MCP_URL`, `CALENDAR_MCP_URL`, `MAIL_MCP_URL`).

## Development

To run locally (outside of Docker):

1. Install dependencies using `pip` or your preferred package manager (based on `pyproject.toml`).
2. Ensure PostgreSQL and the required MCP servers are running.
3. Start the FastAPI server:
   ```bash
   uvicorn src.main:app --host 0.0.0.0 --port 8000 --reload
   ```
