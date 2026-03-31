"""
LiveKit Voice Agent — uses Google Gemini (free tier) for LLM + STT + TTS.
Connects to your MCP server defined in server.py.

Run server.py first, then run this file.
"""

import logging
import os
from dotenv import load_dotenv

from livekit.agents import (
    AutoSubscribe,
    JobContext,
    WorkerOptions,
    cli,
)
from livekit.agents.voice import Agent, AgentSession
from livekit.agents.llm.mcp import MCPServerHTTP
from livekit.plugins import google, silero

load_dotenv()
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# URL of YOUR MCP server (server.py running locally or on a cloud VM)
MCP_SERVER_URL = os.environ.get("MCP_SERVER_URL", "http://localhost:8000/mcp")


async def entrypoint(ctx: JobContext):
    """Called once per LiveKit room connection."""

    await ctx.connect(auto_subscribe=AutoSubscribe.AUDIO_ONLY)

    session = AgentSession(
        vad=silero.VAD.load(),
        stt=google.STT(model="latest_long"),
        llm=google.LLM(model="gemini-2.0-flash"),
        tts=google.TTS(voice_name="en-US-Chirp3-HD-Aoede"),  # Chirp 3 HD required for streaming
    )

    agent = Agent(
        instructions=(
            "You are a helpful voice assistant with access to LiveKit room management tools. "
            "You can list rooms, create rooms, delete rooms, list participants, "
            "generate access tokens, and remove participants. "
            "Always confirm with the user before deleting rooms or removing participants."
        ),
        mcp_servers=[MCPServerHTTP(url=MCP_SERVER_URL)],
    )

    await session.start(agent=agent, room=ctx.room)


if __name__ == "__main__":
    cli.run_app(WorkerOptions(entrypoint_fnc=entrypoint))