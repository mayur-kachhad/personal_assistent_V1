# Personal Assistant Frontend

A modern, responsive user interface for the Personal Assistant.

## Overview

Built with React and Vite, this frontend provides a seamless chat interface for users to interact with their AI assistant. It uses Tailwind CSS for rapid and customizable styling, ensuring a polished and premium look.

## Tech Stack

- **Framework**: React 18
- **Build Tool**: Vite
- **Styling**: Tailwind CSS
- **Icons**: Lucide React

## Development

The frontend expects the backend API to be available. By default in Docker, it connects to the backend service. 

To run locally:

1. Install dependencies:
   ```bash
   npm install
   ```
2. Start the development server:
   ```bash
   npm run dev
   ```
3. Open `http://localhost:5173` in your browser.

## Environment Variables

- `VITE_API_URL`: The URL of the backend API (default: `http://localhost:8000/api/v1`).
