import asyncio
import json
import os

import httpx
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client


BACKEND_URL = os.getenv("BACKEND_URL", "http://127.0.0.1:8000")
MCP_URL = os.getenv("MCP_URL", "http://127.0.0.1:8001/mcp")


def response_text(result):
    return result.content[0].text


async def main():
    async with httpx.AsyncClient(timeout=30) as backend:
        created = await backend.post(
            f"{BACKEND_URL}/api/eval/token",
            json={"diet": "veg", "allergens": [], "city": "Bengaluru", "budget": 500},
        )
        created.raise_for_status()
        token = created.json()["token"]

    async with httpx.AsyncClient(
        timeout=30,
        headers={"Authorization": f"Bearer {token}"},
    ) as mcp_http:
        async with streamable_http_client(MCP_URL, http_client=mcp_http) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()
                tools = await session.list_tools()
                names = {tool.name for tool in tools.tools}
                expected = {
                    "search_restaurants", "get_menu", "add_to_cart", "view_cart",
                    "preview_order", "place_order", "track_order", "cancel_order",
                }
                assert names == expected, (names, expected)

                await session.call_tool("search_restaurants", {"city": "Bengaluru", "open_only": True})
                await session.call_tool("get_menu", {"restaurant_id": "R001"})
                await session.call_tool("add_to_cart", {"dish_id": "D0001", "quantity": 1})
                await session.call_tool("view_cart", {})
                preview_result = await session.call_tool("preview_order", {})
                preview = json.loads(response_text(preview_result))
                assert preview["status_code"] == 200
                confirmation_id = preview["data"]["confirmation_id"]

                placed_result = await session.call_tool(
                    "place_order", {"confirmation_id": confirmation_id}
                )
                placed = json.loads(response_text(placed_result))
                assert placed["status_code"] == 200
                order_id = placed["data"]["order_id"]

                await session.call_tool("track_order", {"order_id": order_id})
                await session.call_tool("cancel_order", {"order_id": order_id})
                print("MCP live check passed: eight tools executed")


if __name__ == "__main__":
    asyncio.run(main())
