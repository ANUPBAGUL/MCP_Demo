#!/usr/bin/env python3
import sqlite3
from datetime import datetime
from mcp.server import Server
from mcp.types import Tool, TextContent
from mcp.server.stdio import stdio_server
from calendar_tools import (
    get_current_date, 
    get_holidays, 
    get_upcoming_holidays,
    check_date_info,
    get_week_dates,
    parse_natural_date
)

DB_FILE = "notes.db"

def get_db():
    """Get database connection with row factory"""
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    return conn

def setup_database():
    """Initialize database schema"""
    conn = get_db()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS notes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            content TEXT NOT NULL,
            tags TEXT,
            created_at TEXT NOT NULL
        )
    """)
    conn.commit()
    conn.close()

def create_note(title, content, tags=None):
    """Create a new note"""
    conn = get_db()
    cursor = conn.execute(
        "INSERT INTO notes (title, content, tags, created_at) VALUES (?, ?, ?, ?)",
        (title, content, ",".join(tags) if tags else "", datetime.now().isoformat())
    )
    note_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return note_id

def get_all_notes():
    """Get all notes ordered by creation date"""
    with get_db() as conn:
        return [dict(row) for row in conn.execute("SELECT * FROM notes ORDER BY created_at DESC")]

def search_notes(query):
    """Search notes by title or content"""
    with get_db() as conn:
        return [dict(row) for row in conn.execute(
            "SELECT * FROM notes WHERE title LIKE ? OR content LIKE ? COLLATE NOCASE",
            (f"%{query}%", f"%{query}%")
        )]

def update_note(note_id, title=None, content=None, tags=None):
    """Update an existing note"""
    conn = get_db()
    
    # Build dynamic update query
    updates = []
    params = []
    
    if title is not None:
        updates.append("title = ?")
        params.append(title)
    
    if content is not None:
        updates.append("content = ?")
        params.append(content)
    
    if tags is not None:
        updates.append("tags = ?")
        params.append(",".join(tags) if tags else "")
    
    if updates:
        params.append(note_id)
        query = f"UPDATE notes SET {', '.join(updates)} WHERE id = ?"
        conn.execute(query, params)
        conn.commit()
    
    conn.close()

def delete_note(note_id):
    """Delete a note by ID"""
    conn = get_db()
    conn.execute("DELETE FROM notes WHERE id = ?", (note_id,))
    conn.commit()
    conn.close()

app = Server("notes-server")

@app.list_tools()
async def list_tools() -> list[Tool]:
    """Define available MCP tools"""
    return [
        Tool(
            name="create_note",
            description="Create a new note with title, content, and optional tags",
            inputSchema={
                "type": "object",
                "properties": {
                    "title": {"type": "string", "description": "Note title"},
                    "content": {"type": "string", "description": "Note content"},
                    "tags": {"type": "array", "items": {"type": "string"}, "description": "Optional tags"}
                },
                "required": ["title", "content"]
            }
        ),
        Tool(
            name="list_notes",
            description="List all notes ordered by creation date",
            inputSchema={"type": "object", "properties": {}}
        ),
        Tool(
            name="search_notes",
            description="Search notes by keyword in title or content",
            inputSchema={
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "Search keyword"}
                },
                "required": ["query"]
            }
        ),
        Tool(
            name="update_note",
            description="Update an existing note's title, content, or tags",
            inputSchema={
                "type": "object",
                "properties": {
                    "id": {"type": "integer", "description": "Note ID to update"},
                    "title": {"type": "string", "description": "New title (optional)"},
                    "content": {"type": "string", "description": "New content (optional)"},
                    "tags": {"type": "array", "items": {"type": "string"}, "description": "New tags (optional)"}
                },
                "required": ["id"]
            }
        ),
        Tool(
            name="delete_note",
            description="Delete a note by its ID",
            inputSchema={
                "type": "object",
                "properties": {
                    "id": {"type": "integer", "description": "Note ID to delete"}
                },
                "required": ["id"]
            }
        ),
        Tool(
            name="get_current_date",
            description="Get current date, time, and day of week",
            inputSchema={"type": "object", "properties": {}}
        ),
        Tool(
            name="get_holidays",
            description="Get all holidays for a country and year",
            inputSchema={
                "type": "object",
                "properties": {
                    "country": {"type": "string", "description": "Country code (US, IN, GB, etc.)", "default": "US"},
                    "year": {"type": "integer", "description": "Year (optional, defaults to current year)"}
                }
            }
        ),
        Tool(
            name="get_upcoming_holidays",
            description="Get upcoming holidays in the next N days",
            inputSchema={
                "type": "object",
                "properties": {
                    "country": {"type": "string", "description": "Country code", "default": "US"},
                    "days": {"type": "integer", "description": "Number of days to look ahead", "default": 30}
                }
            }
        ),
        Tool(
            name="check_date",
            description="Check if a specific date is a holiday or get info about it",
            inputSchema={
                "type": "object",
                "properties": {
                    "date": {"type": "string", "description": "Date in YYYY-MM-DD format"}
                },
                "required": ["date"]
            }
        ),
        Tool(
            name="get_week_dates",
            description="Get all dates for current week or offset weeks",
            inputSchema={
                "type": "object",
                "properties": {
                    "offset": {"type": "integer", "description": "Week offset (0=current, 1=next, -1=previous)", "default": 0}
                }
            }
        ),
        Tool(
            name="parse_natural_date",
            description="Parse natural language date references like 'this week', 'Christmas', 'Diwali', 'tomorrow', 'next week' and return actual dates",
            inputSchema={
                "type": "object",
                "properties": {
                    "text": {"type": "string", "description": "Natural language date reference"}
                },
                "required": ["text"]
            }
        )
    ]

@app.call_tool()
async def call_tool(name: str, arguments: dict) -> list[TextContent]:
    """Handle tool calls"""
    
    if name == "create_note":
        note_id = create_note(arguments["title"], arguments["content"], arguments.get("tags"))
        return [TextContent(type="text", text=f"✓ Created note #{note_id}")]
    
    elif name == "list_notes":
        notes = get_all_notes()
        if not notes:
            return [TextContent(type="text", text="No notes yet. Create one to get started!")]
        
        lines = []
        for note in notes:
            lines.append(f"#{note['id']} - {note['title']}")
            lines.append(f"  {note['content']}")
            if note['tags']:
                lines.append(f"  Tags: {note['tags']}")
            lines.append("")
        
        return [TextContent(type="text", text="\n".join(lines))]
    
    elif name == "search_notes":
        notes = search_notes(arguments["query"])
        if not notes:
            return [TextContent(type="text", text=f"No notes found matching '{arguments['query']}'")]
        
        lines = [f"Found {len(notes)} note(s):\n"]
        for note in notes:
            lines.append(f"#{note['id']} - {note['title']}: {note['content']}")
        
        return [TextContent(type="text", text="\n".join(lines))]
    
    elif name == "update_note":
        update_note(
            arguments["id"],
            arguments.get("title"),
            arguments.get("content"),
            arguments.get("tags")
        )
        return [TextContent(type="text", text=f"✓ Updated note #{arguments['id']}")]
    
    elif name == "delete_note":
        delete_note(arguments["id"])
        return [TextContent(type="text", text=f"✓ Deleted note #{arguments['id']}")]
    
    elif name == "get_current_date":
        info = get_current_date()
        return [TextContent(type="text", text=f"Today is {info['formatted']} ({info['day']})\nTime: {info['time']}")]
    
    elif name == "get_holidays":
        holidays = get_holidays(arguments.get("country", "US"), arguments.get("year"))
        if not holidays:
            return [TextContent(type="text", text="No holidays found or API error")]
        
        lines = [f"Holidays in {arguments.get('country', 'US')}:\n"]
        for h in holidays:
            lines.append(f"• {h['date']} - {h['name']} ({h['type']})")
        
        return [TextContent(type="text", text="\n".join(lines))]
    
    elif name == "get_upcoming_holidays":
        holidays = get_upcoming_holidays(arguments.get("country", "US"), arguments.get("days", 30))
        if not holidays:
            return [TextContent(type="text", text="No upcoming holidays in the next period")]
        
        lines = ["Upcoming holidays:\n"]
        for h in holidays:
            days_text = "today" if h['days_until'] == 0 else f"in {h['days_until']} days"
            lines.append(f"• {h['name']} - {h['date']} ({days_text})")
        
        return [TextContent(type="text", text="\n".join(lines))]
    
    elif name == "check_date":
        info = check_date_info(arguments["date"])
        if "error" in info:
            return [TextContent(type="text", text=f"Error: {info['error']}")]
        
        if info.get("is_holiday"):
            return [TextContent(type="text", text=f"{arguments['date']} is {info['name']} ({info['type']})")]
        else:
            return [TextContent(type="text", text=f"{arguments['date']} is {info['day']} - {info['formatted']} (not a holiday)")]
    
    elif name == "get_week_dates":
        week = get_week_dates(arguments.get("offset", 0))
        lines = ["Week dates:\n"]
        for day in week:
            lines.append(f"• {day['day']}: {day['formatted']} ({day['date']})")
        
        return [TextContent(type="text", text="\n".join(lines))]
    
    elif name == "parse_natural_date":
        result = parse_natural_date(arguments["text"])
        if result is None:
            return [TextContent(type="text", text=f"Could not parse date from: {arguments['text']}")]
        
        if result["type"] == "single":
            return [TextContent(type="text", text=f"{result['description']}\nDate: {result['date']}")]
        elif result["type"] == "range":
            return [TextContent(type="text", text=f"{result['description']}\nStart: {result['start']}\nEnd: {result['end']}")]
    
    return [TextContent(type="text", text=f"Unknown tool: {name}")]

async def main():
    """Start the MCP server"""
    setup_database()
    async with stdio_server() as (read_stream, write_stream):
        await app.run(read_stream, write_stream, app.create_initialization_options())

if __name__ == "__main__":
    import asyncio
    asyncio.run(main())
