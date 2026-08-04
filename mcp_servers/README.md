# Model Context Protocol (MCP) Servers

This directory contains specialized MCP servers that provide discrete capabilities to the core LangGraph assistant.

## What is MCP?

The Model Context Protocol (MCP) is a standard that allows AI models to securely and standardly interact with external tools and data sources. By decoupling these tools into separate servers, the system remains modular, scalable, and secure.

## Available Servers

- **[task](./task/)**: Manages tasks and to-do lists, backed by PostgreSQL.
- **[calendar](./calendar/)**: Integrates with Google Calendar to read events and schedule meetings.
- **[mail](./mail/)**: Integrates with Google Mail to search, read, and send emails.

## Architecture

Each server is built independently and exposes an SSE (Server-Sent Events) endpoint that the main backend connects to as an MCP client. This allows the backend's LLM to dynamically discover and invoke tools provided by these servers.
