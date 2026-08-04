# Task MCP Server

Provides task management capabilities to the Personal Assistant.

## Overview

This MCP server exposes tools for the LLM to create, read, update, and delete tasks. It uses PostgreSQL as its data store, ensuring that tasks are reliably persisted.

## Environment Variables

- `DATABASE_URL`: Connection string to the PostgreSQL database.

## Integration

The server runs independently and is discovered by the main backend via its SSE endpoint (typically `http://task-mcp:8000/sse` in the Docker setup).