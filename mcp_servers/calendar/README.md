# Calendar MCP Server

Provides Google Calendar integration to the Personal Assistant.

## Overview

This MCP server exposes tools allowing the LLM to interact with a user's Google Calendar. Capabilities typically include fetching upcoming events, finding free slots, and creating new calendar events.

## Prerequisites

To use this server, you must provide Google Cloud credentials:
1. Obtain a `client_secret.json` from the Google Cloud Console (with Calendar API enabled).
2. Place `client_secret.json` in this directory.
3. On first run, the server will require OAuth authorization to generate the necessary tokens in the `tokens/` directory. **Crucial:** You must run the server locally first (`pip install .` then `python -m src.server`) to complete the interactive browser login before running it inside Docker.

## Integration

The server runs independently and is discovered by the main backend via its SSE endpoint.