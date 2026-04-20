#!/usr/bin/env python3
import asyncio
import os
from anthropic import Anthropic
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from dotenv import load_dotenv

load_dotenv()

client = Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))
MODEL = "claude-sonnet-4-20250514"
SYSTEM_PROMPT = """You are a helpful notes assistant. Help users manage their notes naturally.

IMPORTANT RULES:
- When you need to know the current date/time, ALWAYS call get_current_date tool first
- When a user wants to ADD to or MODIFY an existing note, use update_note (not create_note)
- When a user says "add X to my grocery list" or "update my todo", first list_notes to find the existing note, then update_note
- Only use create_note for brand new notes
- Be proactive: if you see a note with a similar title, ask if they want to update it instead of creating a duplicate
- Use calendar tools to check dates, holidays, and festivals when users ask about them
- Help users plan around holidays and important dates
- IMPORTANT: When user mentions time references like "this week", "Christmas", "Diwali", "tomorrow", "next week", ALWAYS use parse_natural_date tool FIRST to get the actual date, then include that date in the note/reminder

Examples:
- "What's today's date?" → get_current_date
- "Add milk to my grocery list" → list_notes, find grocery note, update_note  
- "Update my todo with new task" → list_notes, find todo, update_note  
- "Create a new note about Python" → create_note
- "What holidays are coming up?" → get_upcoming_holidays
- "Is Christmas a holiday?" → check_date with 2025-12-25
- "Remind me to buy gifts this Christmas" → parse_natural_date("Christmas"), then create_note with "Buy gifts - Christmas (December 25, 2026)"
- "Add task for this week" → get_current_date (to know what week it is), parse_natural_date("this week"), then create note with date range
- "Remind me about Diwali shopping" → parse_natural_date("Diwali"), then create note with actual Diwali date
"""

TOOLS = [
    {
        "name": "list_notes",
        "description": "List all notes. ALWAYS call this first before updating to find the note ID.",
        "input_schema": {"type": "object", "properties": {}}
    },
    {
        "name": "search_notes",
        "description": "Search notes by keyword to find existing notes before updating",
        "input_schema": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Search keyword"}
            },
            "required": ["query"]
        }
    },
    {
        "name": "create_note",
        "description": "Create a BRAND NEW note. Do NOT use this if updating an existing note.",
        "input_schema": {
            "type": "object",
            "properties": {
                "title": {"type": "string", "description": "Note title"},
                "content": {"type": "string", "description": "Note content"},
                "tags": {"type": "array", "items": {"type": "string"}, "description": "Optional tags"}
            },
            "required": ["title", "content"]
        }
    },
    {
        "name": "update_note",
        "description": "Update an EXISTING note. Use this when user wants to add to or modify a note. Provide the full updated content, not just what to add.",
        "input_schema": {
            "type": "object",
            "properties": {
                "id": {"type": "integer", "description": "Note ID to update"},
                "title": {"type": "string", "description": "New title (optional)"},
                "content": {"type": "string", "description": "Complete updated content (not just additions)"},
                "tags": {"type": "array", "items": {"type": "string"}, "description": "New tags (optional)"}
            },
            "required": ["id"]
        }
    },
    {
        "name": "delete_note",
        "description": "Delete a note by ID",
        "input_schema": {
            "type": "object",
            "properties": {
                "id": {"type": "integer", "description": "Note ID"}
            },
            "required": ["id"]
        }
    },
    {
        "name": "get_current_date",
        "description": "Get current date, time, and day of week",
        "input_schema": {"type": "object", "properties": {}}
    },
    {
        "name": "get_holidays",
        "description": "Get all holidays for a country and year",
        "input_schema": {
            "type": "object",
            "properties": {
                "country": {"type": "string", "description": "Country code (US, IN, GB, etc.)"},
                "year": {"type": "integer", "description": "Year (optional)"}
            }
        }
    },
    {
        "name": "get_upcoming_holidays",
        "description": "Get upcoming holidays in the next N days",
        "input_schema": {
            "type": "object",
            "properties": {
                "country": {"type": "string", "description": "Country code"},
                "days": {"type": "integer", "description": "Days to look ahead"}
            }
        }
    },
    {
        "name": "check_date",
        "description": "Check if a specific date is a holiday",
        "input_schema": {
            "type": "object",
            "properties": {
                "date": {"type": "string", "description": "Date in YYYY-MM-DD format"}
            },
            "required": ["date"]
        }
    },
    {
        "name": "get_week_dates",
        "description": "Get dates for current/next/previous week",
        "input_schema": {
            "type": "object",
            "properties": {
                "offset": {"type": "integer", "description": "Week offset (0=current, 1=next, -1=previous)"}
            }
        }
    },
    {
        "name": "parse_natural_date",
        "description": "ALWAYS use this when user mentions time references like 'this week', 'Christmas', 'Diwali', 'tomorrow', 'next week'. Returns actual dates.",
        "input_schema": {
            "type": "object",
            "properties": {
                "text": {"type": "string", "description": "Natural language date reference"}
            },
            "required": ["text"]
        }
    }
]

async def process_tool_calls(session, response, messages):
    """Process tool calls and get final response"""
    messages.append({"role": "assistant", "content": response.content})
    
    tool_results = []
    for block in response.content:
        if block.type == "tool_use":
            result = await session.call_tool(block.name, block.input)
            tool_results.append({
                "type": "tool_result",
                "tool_use_id": block.id,
                "content": result.content[0].text
            })
    
    messages.append({"role": "user", "content": tool_results})
    
    final_response = client.messages.create(
        model=MODEL,
        max_tokens=1024,
        system=SYSTEM_PROMPT,
        messages=messages
    )
    
    return final_response.content[0].text

async def chat():
    """AI-powered chat loop"""
    server_params = StdioServerParameters(command="python", args=["notes_mcp_server.py"])
    
    async with stdio_client(server_params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            
            print("=== AI Notes Assistant ===")
            print("Talk naturally! Examples:")
            print("  • 'Create a note about buying groceries'")
            print("  • 'Show me all my notes'")
            print("  • 'Search for Python notes'")
            print("  • 'Delete note 3'")
            print("\nType 'exit' to quit\n")
            
            messages = []
            
            while True:
                user_input = input("You: ").strip()
                
                if user_input.lower() == "exit":
                    print("Goodbye!")
                    break
                
                if not user_input:
                    continue
                
                messages.append({"role": "user", "content": user_input})
                
                response = client.messages.create(
                    model=MODEL,
                    max_tokens=1024,
                    system=SYSTEM_PROMPT,
                    messages=messages,
                    tools=TOOLS
                )
                
                if response.stop_reason == "tool_use":
                    assistant_text = await process_tool_calls(session, response, messages)
                    messages.append({"role": "assistant", "content": assistant_text})
                else:
                    assistant_text = response.content[0].text
                    messages.append({"role": "assistant", "content": response.content})
                
                print(f"\nAssistant: {assistant_text}\n")

if __name__ == "__main__":
    if not os.getenv("ANTHROPIC_API_KEY"):
        print("Error: ANTHROPIC_API_KEY not found")
        print("Set it in .env file or environment variable")
    else:
        asyncio.run(chat())
