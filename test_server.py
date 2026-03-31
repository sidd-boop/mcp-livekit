"""
Quick sanity-check: calls the MCP server directly (no LiveKit agent needed).
Run this while server.py is running to confirm tools are visible.

Usage:
    python test_server.py
"""

import asyncio
import json
from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client

MCP_URL = "http://localhost:8000/mcp"


async def main():
    print(f"Connecting to MCP server at {MCP_URL} …\n")

    async with streamablehttp_client(MCP_URL) as (read, write, _):
        async with ClientSession(read, write) as session:
            await session.initialize()

            # ── List available tools ───────────────────────────────────────
            tools_resp = await session.list_tools()
            print("=== Available tools ===")
            for tool in tools_resp.tools:
                print(f"  • {tool.name}: {tool.description}")
            print()

            # ── Call list_rooms ────────────────────────────────────────────
            print("=== Calling list_rooms ===")
            result = await session.call_tool("list_rooms", {})
            rooms = json.loads(result.content[0].text)
            print(json.dumps(rooms, indent=2))
            print()

            print("✅  MCP server is working correctly.")


if __name__ == "__main__":
    asyncio.run(main())