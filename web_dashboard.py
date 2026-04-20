#!/usr/bin/env python3
from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
import sqlite3
import json
import asyncio
from datetime import datetime
from calendar_tools import get_current_date, get_upcoming_holidays

app = FastAPI(title="Notes Dashboard")
DB_FILE = "notes.db"

def get_db():
    """Get database connection"""
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    return conn

@app.get("/", response_class=HTMLResponse)
async def index():
    """Main dashboard page"""
    with open("templates/dashboard.html", "r", encoding="utf-8") as f:
        return f.read()

@app.get("/api/notes")
async def get_notes():
    """Get all notes as JSON"""
    conn = get_db()
    notes = [dict(row) for row in conn.execute("SELECT * FROM notes ORDER BY created_at DESC")]
    conn.close()
    return notes

@app.get("/api/holidays")
async def get_holidays_api(country: str = "US", days: int = 30):
    """Get upcoming holidays"""
    holidays = get_upcoming_holidays(country, days)
    return holidays

@app.get("/api/current-time")
async def current_time():
    """Get current date/time"""
    return get_current_date()

@app.get("/stream/notes")
async def stream_notes(request: Request):
    """SSE endpoint - Stream note updates in real-time"""
    async def event_generator():
        last_count = 0
        while True:
            # Check if client disconnected
            if await request.is_disconnected():
                break
            
            conn = get_db()
            notes = [dict(row) for row in conn.execute("SELECT * FROM notes ORDER BY created_at DESC")]
            conn.close()
            
            current_count = len(notes)
            
            # Send update if notes changed
            if current_count != last_count:
                data = json.dumps({
                    'type': 'notes_update',
                    'count': current_count,
                    'notes': notes,
                    'timestamp': datetime.now().isoformat()
                })
                yield f"data: {data}\n\n"
                last_count = current_count
            
            await asyncio.sleep(2)  # Check every 2 seconds
    
    return StreamingResponse(event_generator(), media_type="text/event-stream")

@app.get("/stream/time")
async def stream_time(request: Request):
    """SSE endpoint - Stream current time"""
    async def event_generator():
        while True:
            if await request.is_disconnected():
                break
            
            data = json.dumps({
                'type': 'time_update',
                'time': get_current_date()
            })
            yield f"data: {data}\n\n"
            await asyncio.sleep(1)  # Update every second
    
    return StreamingResponse(event_generator(), media_type="text/event-stream")

@app.get("/stream/ai-response")
async def stream_ai_response(request: Request):
    """SSE endpoint - Stream AI responses (placeholder for future)"""
    async def event_generator():
        message = "This is where streaming AI responses would appear..."
        for char in message:
            if await request.is_disconnected():
                break
            
            data = json.dumps({
                'type': 'ai_token',
                'token': char
            })
            yield f"data: {data}\n\n"
            await asyncio.sleep(0.05)  # Simulate streaming
    
    return StreamingResponse(event_generator(), media_type="text/event-stream")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
