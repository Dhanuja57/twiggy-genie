
import asyncio
import httpx2

from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client


BASE_URL = "https://twiggy-genie-khg8.onrender.com"
MCP_URL = f"{BASE_URL}/mcp/"


async def main():
    profile = {
        "diet": "veg",
        "allergens": ["peanut"],
        "city": "Chennai",
        "budget": 500,
        "address": "Demo Test Address",
    }

    async with httpx2.AsyncClient(timeout=120.0) as client:
        response = await client.post(
            f"{BASE_URL}/api/eval/token",
            json=profile,
        )
        response.raise_for_status()

        token = response.json()["token"]
        print("PASS: Public user token created")

    headers = {
        "Authorization": f"Bearer {token}"
    }

    async with httpx2.AsyncClient(
        headers=headers,
        timeout=120.0,
    ) as client:

        async with streamable_http_client(
            MCP_URL,
            http_client=client,
        ) as (read_stream, write_stream):

            async with ClientSession(
                read_stream,
                write_stream,
            ) as session:

                await session.initialize()
                print("PASS: Public MCP session initialized")

                result = await session.list_tools()
                tool_names = [tool.name for tool in result.tools]

                print(f"Tools discovered: {len(tool_names)}")

                for name in tool_names:
                    print(f" - {name}")

                required_tools = {
                    "search_restaurants",
                    "get_menu",
                    "add_to_cart",
                    "view_cart",
                    "preview_order",
                    "place_order",
                    "track_order",
                    "cancel_order",
                }

                assert required_tools.issubset(tool_names)
                print("PASS: All mandatory MCP tools available")

                search_result = await session.call_tool(
                    "search_restaurants",
                    arguments={
                        "city": "Chennai",
                        "cuisine": "Chinese",
                        "diet": "veg",
                        "max_price": 300,
                        "open_only": True,
                    },
                )

                assert not search_result.is_error

                print("PASS: Public MCP restaurant search")
                print(search_result.content)

                print("\nPUBLIC MCP TEST COMPLETED")


if __name__ == "__main__":
    asyncio.run(main())
