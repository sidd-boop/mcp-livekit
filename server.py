"""
MCP Server with LiveKit integration.
Exposes tools that a LiveKit AI agent (or Claude/Cursor/etc.) can call.
"""

import os
import asyncio
import json
from dotenv import load_dotenv
from mcp.server.fastmcp import FastMCP
from livekit import api

load_dotenv()

# ── Create the MCP server ──────────────────────────────────────────────────────
mcp = FastMCP("My LiveKit MCP Server")

# ── Helper: build a LiveKit API client ────────────────────────────────────────
def livekit_client() -> api.LiveKitAPI:
    url    = os.environ["LIVEKIT_URL"]
    key    = os.environ["LIVEKIT_API_KEY"]
    secret = os.environ["LIVEKIT_API_SECRET"]
    return api.LiveKitAPI(url, key, secret)


# ══════════════════════════════════════════════════════════════════════════════
#  TOOLS  — these are what the LLM can call
# ══════════════════════════════════════════════════════════════════════════════

@mcp.tool()
async def list_rooms() -> str:
    """List all active LiveKit rooms."""
    async with livekit_client() as lk:
        rooms = await lk.room.list_rooms(api.ListRoomsRequest())
    return json.dumps([
        {"name": r.name, "num_participants": r.num_participants, "sid": r.sid}
        for r in rooms.rooms
    ], indent=2)


@mcp.tool()
async def create_room(name: str, empty_timeout: int = 300, max_participants: int = 20) -> str:
    """
    Create a new LiveKit room.

    Args:
        name: Room name (must be unique).
        empty_timeout: Seconds before an empty room is destroyed (default 300).
        max_participants: Maximum number of participants allowed (default 20).
    """
    async with livekit_client() as lk:
        room = await lk.room.create_room(
            api.CreateRoomRequest(
                name=name,
                empty_timeout=empty_timeout,
                max_participants=max_participants,
            )
        )
    return json.dumps({"name": room.name, "sid": room.sid, "created": True})


@mcp.tool()
async def delete_room(room_name: str) -> str:
    """
    Delete a LiveKit room by name.

    Args:
        room_name: The exact name of the room to delete.
    """
    async with livekit_client() as lk:
        await lk.room.delete_room(api.DeleteRoomRequest(room=room_name))
    return json.dumps({"deleted": room_name})


@mcp.tool()
async def list_participants(room_name: str) -> str:
    """
    List all participants in a given room.

    Args:
        room_name: The room to inspect.
    """
    async with livekit_client() as lk:
        resp = await lk.room.list_participants(
            api.ListParticipantsRequest(room=room_name)
        )
    return json.dumps([
        {"identity": p.identity, "name": p.name, "state": p.state}
        for p in resp.participants
    ], indent=2)


@mcp.tool()
async def generate_token(
    room_name: str,
    participant_identity: str,
    participant_name: str = "",
    can_publish: bool = True,
    can_subscribe: bool = True,
    ttl_seconds: int = 3600,
) -> str:
    """
    Generate a LiveKit access token for a participant.

    Args:
        room_name: The room the token grants access to.
        participant_identity: Unique identity string for the participant.
        participant_name: Display name (optional).
        can_publish: Allow publishing audio/video (default True).
        can_subscribe: Allow subscribing to others (default True).
        ttl_seconds: Token lifetime in seconds (default 3600 = 1 hour).
    """
    key    = os.environ["LIVEKIT_API_KEY"]
    secret = os.environ["LIVEKIT_API_SECRET"]

    token = (
        api.AccessToken(key, secret)
        .with_identity(participant_identity)
        .with_name(participant_name or participant_identity)
        .with_ttl(ttl_seconds)
        .with_grants(
            api.VideoGrants(
                room_join=True,
                room=room_name,
                can_publish=can_publish,
                can_subscribe=can_subscribe,
            )
        )
        .to_jwt()
    )
    return json.dumps({"token": token, "room": room_name, "identity": participant_identity})


@mcp.tool()
async def remove_participant(room_name: str, participant_identity: str) -> str:
    """
    Remove (kick) a participant from a room.

    Args:
        room_name: The room the participant is in.
        participant_identity: The identity of the participant to remove.
    """
    async with livekit_client() as lk:
        await lk.room.remove_participant(
            api.RoomParticipantIdentity(room=room_name, identity=participant_identity)
        )
    return json.dumps({"removed": participant_identity, "from_room": room_name})


# ══════════════════════════════════════════════════════════════════════════════
#  RESOURCES  — read-only data the LLM can inspect
# ══════════════════════════════════════════════════════════════════════════════

@mcp.resource("livekit://config")
def get_config() -> str:
    """Return the current LiveKit server URL (no secrets)."""
    return json.dumps({"url": os.environ.get("LIVEKIT_URL", "not set")})


# ══════════════════════════════════════════════════════════════════════════════
#  Entry point
# ══════════════════════════════════════════════════════════════════════════════

if __name__ == "__main__":
    # transport="streamable-http"  →  server listens at  http://localhost:8000/mcp
    # This is what LiveKit agents expect when using MCPServerHTTP(url="http://…/mcp")
    mcp.run(transport="streamable-http")