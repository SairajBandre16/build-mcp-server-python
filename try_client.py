"""Start logs_server.py over stdio and call its tools, the way an AI app does."""
import asyncio
import sys

from mcp import Client, StdioServerParameters

server = StdioServerParameters(
    command=sys.executable,  # the Python of this venv, which has mcp installed
    args=["logs_server.py"],
    env={"LOG_DIR": "logs"},
)


async def main() -> None:
    async with Client(server) as client:
        print("Connected:", client.server_info.name, "| protocol", client.protocol_version)

        tools = await client.list_tools()
        print("Tools:", ", ".join(tool.name for tool in tools.tools))

        result = await client.call_tool("search_logs", {"pattern": "timed out", "level": "ERROR", "limit": 2})
        for match in result.structured_content["result"]:
            print(f"{match['file']}:{match['line_no']}  {match['text'][:60]}")

        result = await client.call_tool("tail_log", {"name": "../../etc/passwd"})
        print("Error:", result.is_error, "|", result.content[0].text)


asyncio.run(main())
