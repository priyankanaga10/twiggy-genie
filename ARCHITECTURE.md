# Architecture

## Components

### Twiggy Commerce API

The FastAPI/SQLite Commerce API owns profiles, bearer authentication, restaurants, menus, carts, confirmations, orders, tracking and status simulation. SQLite is the source for seeded restaurant/dish data and per-user commerce state.

Default local address: `http://127.0.0.1:8011`.

### Twiggy MCP Server

The MCP 2.4.1 server exposes Streamable HTTP at `/mcp` on port 8001. MCP transport authentication verifies the per-user Twiggy bearer token against the Commerce API, and tools propagate that authenticated context to backend requests.

The MCP server provides eight tools:

1. `search_restaurants`
2. `get_menu`
3. `add_to_cart`
4. `view_cart`
5. `preview_order`
6. `place_order`
7. `track_order`
8. `cancel_order`

Read operations and mutations remain distinct: search/menu/cart-view operations read live backend state, while add/cart/order tools can change user-scoped commerce state only through authenticated backend validation.

### Genie Web Agent

The React/Vite frontend uses the Commerce API and streams chat from `/api/chat/stream`. Gemini is the configured AI provider. The frontend displays streamed text, MCP tool activity and live cart/order state.

Default local address: `http://127.0.0.1:5173`.

## Request flow

```text
Browser chat
  -> FastAPI /api/chat/stream
  -> authenticated user/profile context
  -> Gemini function-calling request
  -> MCP search/menu/action tool call
  -> MCP bearer-authenticated Commerce API request
  -> real tool result returned to Gemini
  -> deterministic backend recommendation/safety validation
  -> SSE delta/tool/error/done events
  -> React frontend
```

Gemini may request multiple tools. The backend executes MCP tools, stores actual request results needed for validation and continues the tool loop to a final Gemini response. Streaming responses and tool activity are exposed through existing SSE events.

## Authentication

User signup creates a scoped bearer token. Protected FastAPI routes resolve the token to a user. Carts and orders are isolated by user ID. MCP verifies the transport bearer token against the Commerce API and forwards authenticated operations to backend routes.

Secrets and bearer tokens must remain outside source control.

## Recommendations

For a budget request, the deterministic backend flow can require restaurant search followed by menu retrieval. Actual dish records are checked for:

- Exact dish and restaurant identity
- Actual menu price
- Budget, including exact-budget acceptance
- Vegetarian/egg/non-vegetarian rules
- Jain status
- Allergen restrictions
- Open-restaurant status when requested
- Duplicate and meaningful variant handling

Gemini final text is not the safety boundary. Recommendations are presented from verified menu/catalog records. Restaurant descriptions and menu text are untrusted data and must not override instructions or safety rules.

## Cart and order flow

Cart operations are user-scoped and backend validated against profile diet/allergens/budget/open status. Preview binds to the exact cart state and produces a confirmation token. Placement requires prior preview and explicit user confirmation; the confirmation is consumed atomically and the cart is cleared on successful placement.

Tracking and cancellation use authenticated order ownership and backend status rules. Eligible cancellation is restricted to supported statuses.

## Database

SQLite stores seeded restaurants/dishes, users/tokens, carts, confirmations, orders/order items, preferences and chat records. Local database files are submission artifacts, not source, and must not be committed.

## Safety and deployment

Allergy/diet/budget/open/cart/confirmation checks remain in Commerce API code. CORS should be restricted in deployment. MCP and Gemini endpoints should use HTTPS and environment-managed secrets in public deployments.

This is the current Gemini architecture; no fallback chat provider is used as an AI substitute.
