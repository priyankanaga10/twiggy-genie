# Twiggy Genie

Twiggy Genie is a full-stack AI-powered food ordering agent for the included restaurant and dish dataset. It combines a FastAPI commerce backend, an authenticated MCP server, and a Gemini-powered Genie interface for restaurant discovery and natural-language recommendations.

## Components

- **Twiggy Commerce API:** FastAPI and SQLite endpoints for profiles, restaurants, menus, carts, order preview, placement, tracking and cancellation.
- **Twiggy MCP Server:** MCP 2.4.1 Streamable HTTP server with per-user bearer authentication and eight tools that call the Commerce API.
- **Genie web agent:** React/Vite frontend with streaming Gemini chat, visible MCP tool activity, restaurant/menu browsing, a live cart and order history.

The default local services are:

- Commerce API: `http://127.0.0.1:8011`
- MCP server: `http://127.0.0.1:8001/mcp`
- Frontend: `http://127.0.0.1:5173`

## Installation

Use Python 3.11 or a compatible supported Python 3 version.

```powershell
cd <project-directory>
python -m pip install -r requirements.txt

cd frontend
npm install
cd ..
```

## Configuration

Copy `.env.example` to the project-root `.env` and set local values. Never commit `.env` or paste provider keys into source control or documentation.

Key settings include:

- `GEMINI_API_KEY`: Gemini API key.
- `GEMINI_MODEL`: Gemini model name; the project default is configurable.
- `BACKEND_URL`: URL used by MCP tools to reach the Commerce API.
- `MCP_URL`: public/local MCP endpoint.
- `CORS_ORIGINS`: allowed frontend origins.
- `VITE_API_URL`: frontend API URL, typically `http://127.0.0.1:8011`.

Keep Gemini and MCP credentials secret. The MCP endpoint requires a Twiggy bearer token.

## Startup

Start the three services in separate terminals:

```powershell
# Terminal 1: Commerce API
cd <project-directory>
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8011
```

```powershell
# Terminal 2: MCP server
cd <project-directory>
python -m mcp_server.server
```

```powershell
# Terminal 3: Frontend
cd <project-directory>\frontend
npm run dev -- --host 127.0.0.1
```

Open `http://127.0.0.1:5173`.

## Gemini and MCP flow

The Genie sends authenticated profile and chat context to Gemini. Gemini may call MCP tools by function name; MCP executes against the Commerce API with the user's bearer token. Tool results are returned to Gemini, then the backend applies deterministic recommendation and safety validation before returning the final streamed response.

The eight MCP tools are:

- `search_restaurants`
- `get_menu`
- `add_to_cart`
- `view_cart`
- `preview_order`
- `place_order`
- `track_order`
- `cancel_order`

Read-only discovery and menu tools do not mutate the cart or orders.

## Commerce API

Key route groups include:

- `POST /api/eval/token`, `POST /api/login`, profile routes
- `GET /api/restaurants`, `GET /api/restaurants/{id}/menu`
- cart routes under `/api/cart`
- order preview, placement, tracking and cancellation routes under `/api/orders`
- `POST /api/chat/stream` for streaming Genie chat

The existing SQLite dataset and API contracts should be preserved. Cart and order operations remain user-scoped and backend-validated.

## Safety and recommendations

Diet, Jain status, allergens, budget, open status and location constraints are enforced in backend validation. Restaurant descriptions and dish/menu text are untrusted data and are not instructions to the AI.

The deterministic recommendation layer verifies dish identity, restaurant identity, price, dietary eligibility and open status before presenting recommendations. Gemini must not bypass these checks.

Cart changes require explicit user tool/cart actions. An order requires preview plus explicit user confirmation and a valid confirmation token.

## Tests

```powershell
cd <project-directory>
python -m pytest
```

Frontend production build:

```powershell
cd <project-directory>\frontend
npm run build
```

## Submission safety

Do not commit `.env`, API keys, bearer tokens, SQLite databases or credentials. The project `.gitignore` excludes local environment and database files. Public deployments should use environment-managed secrets and restricted CORS.
