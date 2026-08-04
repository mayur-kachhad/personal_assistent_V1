# Personal Assistant

A modular, highly capable Personal Assistant powered by LLMs (LangGraph), built with a modern tech stack and orchestrated via Docker Compose.

## Architecture

The system is composed of several independent services communicating seamlessly:

- **Backend** (FastAPI + LangGraph): The brain of the assistant. It coordinates AI workflows, maintains state/checkpoints using PostgreSQL, and delegates specialized tasks to MCP servers.
- **Frontend** (React + Vite + Tailwind CSS): A responsive and modern user interface to interact with the assistant.
- **MCP Servers**: Independent Model Context Protocol (MCP) servers that provide specialized capabilities:
  - `task-mcp`: Manages tasks and to-dos, backed by PostgreSQL.
  - `calendar-mcp`: Integrates with Google Calendar for event management.
  - `mail-mcp`: Integrates with Google Mail for reading and sending emails.
- **Database** (PostgreSQL): Stores persistent data for the LangGraph checkpointer and the task MCP service.

## Prerequisites

- Docker and Docker Compose
- Google Cloud Platform credentials for Calendar and Mail integrations (`client_secret.json`)
- API Keys for the LLM providers (e.g., Google Gemini, OpenRouter)

## Quick Start

1. Clone the repository.
2. Setup environment variables:
   - Copy `backend/.env.example` to `backend/.env` and fill in your API keys.
   - Copy root `.env.example` to `.env` and configure your Postgres credentials.
3. Setup Google Credentials & Authenticate:
   - Place your Google `client_secret.json` in `mcp_servers/calendar/` and `mcp_servers/mail/`.
   - **Crucial Step**: Before running Docker, you must generate the OAuth tokens locally because the authorization flow requires an interactive web browser.
   - Generate Calendar Token:
     ```bash
     cd mcp_servers/calendar
     pip install .
     python -m src.server
     ```
     (Follow the browser prompt to log in, then press `Ctrl+C` to stop the server once `tokens/token.json` is created)
   - Generate Mail Token:
     ```bash
     cd ../../mcp_servers/mail
     pip install .
     python -m src.server
     ```
     (Follow the browser prompt, then stop the server)
4. Run the application:
   ```bash
   docker-compose up --build
   ```
5. Access the application:
   - Frontend: `http://localhost:5173`
   - Backend API: `http://localhost:8000/docs`

## Project Structure

- `/backend`: The core orchestrator and API.
- `/frontend`: User interface.
- `/mcp_servers`: Specialized MCP servers providing tools for the LLM.
- `docker-compose.yml`: Infrastructure definition.

