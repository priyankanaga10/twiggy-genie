import os
from typing import Optional
from urllib.parse import urlsplit

import httpx
from mcp.server.auth.provider import AccessToken
from mcp.server.auth.settings import AuthSettings
from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.context import Context

BACKEND_URL = os.getenv("BACKEND_URL", "http://127.0.0.1:8000")
MCP_URL = os.getenv("MCP_URL", "http://127.0.0.1:8001/mcp")
_mcp_origin = urlsplit(MCP_URL)
MCP_ISSUER_URL = os.getenv(
    "MCP_ISSUER_URL",
    f"{_mcp_origin.scheme}://{_mcp_origin.netloc}",
)


class TwiggyTokenVerifier:
    async def verify_token(self, token: str):
        async with httpx.AsyncClient(timeout=10) as client:
            response = await client.get(f"{BACKEND_URL}/api/cart", headers={"Authorization": f"Bearer {token}"})
        if response.status_code != 200:
            return None
        return AccessToken(token=token, client_id="twiggy-user", scopes=["twiggy"], subject=token)


verifier = TwiggyTokenVerifier()
mcp = MCPServer(
    "Twiggy Genie",
    token_verifier=verifier,
    auth=AuthSettings(
        issuer_url=MCP_ISSUER_URL,
        resource_server_url=MCP_URL,
        validate_token_resource=False,
        required_scopes=["twiggy"],
    ),
)


def bearer_token(ctx: Context) -> str:
    headers = ctx.headers or {}
    authorization = headers.get("authorization") or headers.get("Authorization")
    if not authorization or not authorization.lower().startswith("bearer "):
        raise PermissionError("Missing bearer token")
    return authorization.split(None, 1)[1].strip()


async def call_backend(ctx: Context, method: str, endpoint: str, params=None, json=None):
    token = bearer_token(ctx)
    if params:
        params = {key: value for key, value in params.items() if value is not None}
    async with httpx.AsyncClient(timeout=30) as client:
        response = await client.request(
            method, f"{BACKEND_URL}{endpoint}",
            headers={"Authorization": f"Bearer {token}"}, params=params, json=json,
        )
    try:
        data = response.json()
    except ValueError:
        data = {"detail": response.text}
    return {"status_code": response.status_code, "data": data}


@mcp.tool()
async def search_restaurants(
    city: Optional[str] = None,
    cuisine: Optional[str] = None,
    min_rating: float = 0,
    veg_only: bool = False,
    open_only: bool = False,
    ctx: Context = None,
) -> dict:
    """Search real restaurants by city, cuisine, rating, vegetarian preference, and availability."""
    params = {"city": city, "cuisine": cuisine, "min_rating": min_rating, "veg_only": veg_only, "open_only": open_only}
    return await call_backend(ctx, "GET", "/api/restaurants", params=params)


@mcp.tool()
async def get_menu(restaurant_id: str, ctx: Context = None) -> dict:
    """Get the real menu for a restaurant."""
    return await call_backend(ctx, "GET", f"/api/restaurants/{restaurant_id}/menu")


@mcp.tool()
async def add_to_cart(dish_id: str, quantity: int = 1, ctx: Context = None) -> dict:
    """Add a dish to the authenticated user's cart."""
    return await call_backend(ctx, "POST", "/api/cart/items", json={"dish_id": dish_id, "quantity": quantity})


@mcp.tool()
async def view_cart(ctx: Context = None) -> dict:
    """View the authenticated user's live cart."""
    return await call_backend(ctx, "GET", "/api/cart")


@mcp.tool()
async def preview_order(
    confirmed_over_budget: bool = False,
    user_lat: Optional[float] = None,
    user_lng: Optional[float] = None,
    ctx: Context = None,
) -> dict:
    """Preview the authenticated user's cart and obtain a confirmation ID."""
    params = {"confirmed_over_budget": confirmed_over_budget, "user_lat": user_lat, "user_lng": user_lng}
    return await call_backend(ctx, "POST", "/api/orders/preview", params=params)


@mcp.tool()
async def place_order(confirmation_id: str, ctx: Context = None) -> dict:
    """Place an order using a preview confirmation ID; requires explicit prior preview confirmation."""
    return await call_backend(ctx, "POST", "/api/orders/place", params={"confirmation_id": confirmation_id})


@mcp.tool()
async def track_order(order_id: str, ctx: Context = None) -> dict:
    """Track one of the authenticated user's orders."""
    return await call_backend(ctx, "GET", f"/api/orders/{order_id}")


@mcp.tool()
async def cancel_order(order_id: str, ctx: Context = None) -> dict:
    """Cancel an eligible authenticated user's order."""
    return await call_backend(ctx, "POST", f"/api/orders/{order_id}/cancel")


if __name__ == "__main__":
    mcp.run(
        transport="streamable-http",
        host="0.0.0.0",
        port=int(os.getenv("PORT", "8001")),
        stateless_http=True,
        streamable_http_path="/mcp",
    )
