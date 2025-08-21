import os
import oci
import ast
import asyncio
from slack_bolt import App
from slack_bolt.adapter.socket_mode import SocketModeHandler
from oci.exceptions import ServiceError, RequestException
from oci.addons.adk import Agent, AgentClient, tool
from oci.addons.adk.tool.prebuilt import AgenticRagTool
from mcp.client.session_group import StreamableHttpParameters
from oci.addons.adk.mcp import MCPClientStreamableHttp
from dotenv import load_dotenv
from slack_sdk import WebClient
from slack_bolt.async_app import AsyncApp
from slack_bolt.adapter.socket_mode.aiohttp import AsyncSocketModeHandler
from oci.addons.adk.run.types import RequiredAction, PerformedAction
import logging
logging.getLogger('adk').setLevel(logging.DEBUG)
load_dotenv()

SLACK_BOT_TOKEN = os.getenv("SLACK_BOT_TOKEN")
SLACK_APP_TOKEN = os.getenv("SLACK_APP_TOKEN")
AGENT_ENDPOINT = os.getenv("AGENT_ENDPOINT")



# A callback function that is called when a required action is fulfilled
def handle_fulfilled_required_action(required_action: RequiredAction, performed_action: PerformedAction):
    # Implement your custom logging or processing here
    # Access the required action and performed action objects to get the details
    pass

# A callback function that is called when a remote service is invoked
def handle_invoked_remote_service(chat_request, chat_response):
    # Implement your custom logging or processing here
    # Access the chat request and response objects to get the details
    pass

params = StreamableHttpParameters(
    url="http://localhost:8000/mcp",
)

mcp_agent = None

async def setup_agent():
    global mcp_agent
    async with MCPClientStreamableHttp(
        params=params,
        name="Streamable MCP Server",
        client_session_timeout_seconds= 30
    ) as mcp_client:
        client = AgentClient(
            auth_type="api_key",
            profile="AIAgent",
            region="us-chicago-1"
        )
        mcp_agent = Agent(
            client=client,
            agent_endpoint_id=AGENT_ENDPOINT,
            instructions="Use the tools to answer the questions.",
            tools=[await mcp_client.as_toolkit()],
        )
        await asyncio.Event().wait()  # Keep alive

app = AsyncApp(token=SLACK_BOT_TOKEN)

# Maintain session IDs per user
user_sessions = {}

@app.event("message")
async def handle_message_events(body, say):
    event = body.get("event", {})
    user_input = event.get("text", "")
    user_id = event.get("user")
    if not user_input.strip() or "bot_id" in event:
        return
    global mcp_agent
    try:
        while mcp_agent is None:
            await asyncio.sleep(0.5)
        last_session_id = user_sessions.get(user_id)
        response = await mcp_agent.run_async(user_input, session_id=last_session_id)
        user_sessions[user_id] = getattr(response, "session_id", None)
        await say(getattr(response, "final_output", str(response)))
    except Exception as e:
        pass  # Optionally log or handle errors here

async def main():
    agent_task = asyncio.create_task(setup_agent())
    handler = AsyncSocketModeHandler(app, SLACK_APP_TOKEN)
    await handler.start_async()
    await agent_task  # This will never finish, keeps agent alive

if __name__ == "__main__":
    asyncio.run(main())