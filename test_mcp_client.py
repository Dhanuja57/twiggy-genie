import asyncio
import os
import httpx2

from dotenv import load_dotenv
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client

load_dotenv(override=True)


async def main():

    token = os.getenv("TWIGGY_TEST_TOKEN")

    if not token:
        print("Test token not found in .env")
        return

    headers = {
        "Authorization": f"Bearer {token}"
    }

    async with httpx2.AsyncClient(headers=headers) as http_client:

        async with streamable_http_client(
            "http://127.0.0.1:8000/mcp/",
            http_client=http_client
        ) as (read_stream, write_stream):

            async with ClientSession(
                read_stream,
                write_stream
            ) as session:

                await session.initialize()

                print("Connected to Twiggy Genie MCP!")

                result = await session.list_tools()

                print("\nAvailable MCP tools:")

                for tool in result.tools:
                    print("-", tool.name)

                print("\nTesting restaurant search...")

                search_result = await session.call_tool(
                    "search_restaurants",
                    arguments={
                        "city": "Chennai"
                    }
                )

                print(search_result)


if __name__ == "__main__":
    asyncio.run(main())