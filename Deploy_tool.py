import asyncio
#import oci
from mcp.client.session_group import StreamableHttpParameters
from oci.addons.adk import Agent, AgentClient
from oci.addons.adk.mcp import MCPClientStreamableHttp
import os
from dotenv import load_dotenv
load_dotenv()

AGENT_ENDPOINT = os.getenv("AGENT_ENDPOINT")


async def main():

    params = StreamableHttpParameters(
        url="http://localhost:8000/mcp",
    )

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
            name= "compute-devops",
            description= "compute devops agent, i can perform multiple compute related tasks",
            agent_endpoint_id=AGENT_ENDPOINT,
            instructions="You are responsible for any OCI Instance operations."
            + "When a user first interacts, begin with this reply: "
            + "'Hello! I am your OCI Compute Assistant. I can help you with OCI instance management tasks. Please provide your working compartment details.' " 
            + "Always check for tool response, if the tool response contains a message with 'error' or any text indicating a failure, analyze the error message and invoke respective tools."
            + "Always retry with corrected parameters and tools unless the error is unrecoverable."
            + "Do not stop after one tool call. Continue reasoning until the instance operation is complete.",
            tools=[await mcp_client.as_toolkit()],
        )

        mcp_agent.setup()


if __name__ == "__main__":
    asyncio.run(main())
