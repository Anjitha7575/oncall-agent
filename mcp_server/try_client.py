import asyncio
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def call(session, tool_name: str, inputs: dict) -> str:
    """Small helper: call a tool and return its text answer."""
    result = await session.call_tool(tool_name, inputs)
    return result.content[0].text


async def main():
    server = StdioServerParameters(command="python", args=["mcp_server/log_server.py"])
    async with stdio_client(server) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()

            # 1. What tools does the server have?
            tools = await session.list_tools()
            print("TOOLS:")
            for tool in tools.tools:
                print(" -", tool.name)

            # 2. Look at the errors
            errors = await call(session, "get_errors", {"limit": 5})
            print("\nERRORS:\n" + errors)

            # 3. The "brain" (for now, a simple if). Later the AI decides this.
            if "FAKE50" in errors:
                jira_result = await call(session, "create_jira_ticket", {
                    "summary": "Checkout crashes (500) on unknown coupon FAKE50",
                    "details": errors,
                })
                print("\n" + jira_result)

                ticket_id = jira_result.split(": ")[1]     # "JIRA ticket created: ONCALL-777" -> "ONCALL-777"

                slack_result = await call(session, "post_slack_message", {
                    "channel": "#oncall",
                    "message": f"New incident: {ticket_id} - checkout 500 on coupon FAKE50",
                })
                print(slack_result)


asyncio.run(main())