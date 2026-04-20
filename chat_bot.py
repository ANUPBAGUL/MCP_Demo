#!/usr/bin/env python3
import asyncio
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

async def call_tool(session, tool_name, arguments):
    """Call MCP tool and return result text"""
    result = await session.call_tool(tool_name, arguments)
    return result.content[0].text

async def chat():
    """Simple command-line chat interface"""
    server_params = StdioServerParameters(command="python", args=["notes_mcp_server.py"])
    
    async with stdio_client(server_params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            
            print("=== Notes CLI ===")
            print("Commands: create | list | search | update | delete | exit\n")
            
            while True:
                cmd = input("Command: ").strip().lower()
                
                if cmd == "exit":
                    print("Goodbye!")
                    break
                
                elif cmd == "list":
                    result = await call_tool(session, "list_notes", {})
                    print(f"\n{result}\n")
                
                elif cmd == "create":
                    title = input("  Title: ").strip()
                    content = input("  Content: ").strip()
                    tags_input = input("  Tags (comma-separated): ").strip()
                    tags = [t.strip() for t in tags_input.split(",")] if tags_input else []
                    
                    result = await call_tool(session, "create_note", {
                        "title": title,
                        "content": content,
                        "tags": tags
                    })
                    print(f"\n{result}\n")
                
                elif cmd == "search":
                    query = input("  Search: ").strip()
                    result = await call_tool(session, "search_notes", {"query": query})
                    print(f"\n{result}\n")
                
                elif cmd == "update":
                    note_id = input("  Note ID: ").strip()
                    title = input("  New title (leave empty to keep): ").strip()
                    content = input("  New content (leave empty to keep): ").strip()
                    tags_input = input("  New tags (leave empty to keep): ").strip()
                    
                    args = {"id": int(note_id)}
                    if title:
                        args["title"] = title
                    if content:
                        args["content"] = content
                    if tags_input:
                        args["tags"] = [t.strip() for t in tags_input.split(",")]
                    
                    result = await call_tool(session, "update_note", args)
                    print(f"\n{result}\n")
                
                elif cmd == "delete":
                    note_id = input("  Note ID: ").strip()
                    result = await call_tool(session, "delete_note", {"id": int(note_id)})
                    print(f"\n{result}\n")
                
                else:
                    print("Unknown command\n")

if __name__ == "__main__":
    asyncio.run(chat())
