# Notes MCP Server

A simple note-taking MCP server for learning purposes.

## Quick Start (Windows)

### Easy Start with Batch Files

```bash
# Start the web dashboard
start.bat

# Start AI chat assistant
start_ai_chat.bat

# Start simple CLI
start_cli.bat

# Stop all services
stop.bat
```

## Installation

```bash
# Install dependencies
pip install mcp anthropic requests fastapi uvicorn

# For uvx deployment
pip install uv
```

## Setup

1. Get your free API keys:
   - Anthropic API: https://console.anthropic.com/
   - API Ninjas: https://api-ninjas.com/api/holidays (free tier: 50,000 requests/month)

2. Set your API keys in `.env` file:
```bash
ANTHROPIC_API_KEY=sk-ant-your-key-here
API_NINJAS_KEY=your-api-ninjas-key-here
```

## Usage

### Option 1: Web Dashboard (NEW - with SSE!)

Real-time dashboard with live updates using Server-Sent Events (FastAPI).

```bash
python web_dashboard.py
```

Then open: http://localhost:8000

Features:
- Live note updates (auto-refreshes when notes change)
- Real-time clock
- Upcoming holidays display
- No page refresh needed!

### Option 2: AI-Powered Chat Bot (Recommended)

Uses Claude 3.5 Haiku for natural language interaction.

```bash
python ai_chat_bot.py
```

Talk naturally with an AI assistant that manages your notes:
- "Create a note about buying groceries"
- "Show me all my notes"
- "Search for Python notes"

### Option 2: Simple Command Line Interface

```bash
python chat_bot.py
```

Direct command interface (no AI).

### Option 2: MCP Server (for Kiro/Claude Desktop)

```bash
# Run the server
uvx --from . notes-mcp-server
```

## Configuration

Add to your Kiro MCP config (`.kiro/settings/mcp.json`):

```json
{
  "mcpServers": {
    "notes": {
      "command": "uvx",
      "args": ["--from", "path/to/this/folder", "notes-mcp-server"],
      "disabled": false
    }
  }
}
```

## Tools

- `create_note` - Create a new note with title, content, and optional tags
- `list_notes` - List all notes
- `search_notes` - Search notes by keyword
- `update_note` - Update an existing note's title, content, or tags
- `delete_note` - Delete a note by ID
- `get_current_date` - Get current date, time, and day
- `get_holidays` - Get all holidays for a country and year
- `get_upcoming_holidays` - Get upcoming holidays in next N days
- `check_date` - Check if a specific date is a holiday
- `get_week_dates` - Get dates for current/next/previous week

## Data Storage

Notes are stored in `notes.db` (SQLite database) in the same directory as the server.
