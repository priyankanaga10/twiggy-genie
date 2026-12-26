#  Twiggy Genie – AI-Powered Food Ordering Agent

**Twiggy Genie** is a full-stack AI-powered food ordering assistant that helps users discover restaurants, explore menus, get personalized food recommendations, manage carts, and place orders through natural-language conversations.

## Live Demo

**Live Application:** https://twiggy-genie-frontend.onrender.com

**GitHub Repository:** https://github.com/priyankanaga10/twiggy-genie

Create your own account using the Sign Up option on the live website.

##  Features

| Feature | Status |
|---|---|
| User signup and login | Implemented |
| Restaurant discovery | Implemented |
| Restaurant menu browsing | Implemented |
| Gemini-powered conversational assistant | Implemented |
| MCP tool integration | Implemented in application; deployed authenticated flow not fully verified |
| Dietary and Jain preferences | Implemented |
| Allergen and budget validation | Implemented |
| Cart management | Implemented |
| Order preview and confirmation | Implemented |
| Order placement and tracking | Implemented |
| Order cancellation | Backend endpoint implemented; frontend cancellation control not available |
| Live streaming chat interface | Implemented |

## Technology Stack

**Frontend**
- React
- Vite
- JavaScript
- CSS

**Backend**
- Python
- FastAPI
- SQLite

**AI and Agent Integration**
- Google Gemini API
- Model Context Protocol (MCP)
- Streamable HTTP transport
- Authenticated MCP tools

**Deployment**
- Render Static Site – Frontend
- Render Web Service – Commerce API
- Render Web Service – MCP Server

##  Project Components

### 1. Twiggy Commerce API
A FastAPI backend responsible for:
- User authentication and profiles
- Restaurant and menu data
- Cart operations
- Order preview and placement
- Order tracking and cancellation
- Backend validation and safety checks

### 2. Twiggy MCP Server
An authenticated MCP server that exposes eight tools:

1. `search_restaurants`
2. `get_menu`
3. `add_to_cart`
4. `view_cart`
5. `preview_order`
6. `place_order`
7. `track_order`
8. `cancel_order`

The MCP server communicates with the Commerce API using the user's bearer token.

### 3. Genie AI Web Application
A React-based conversational interface that provides:
- Natural-language food discovery
- Gemini-powered recommendations
- Visible tool activity
- Restaurant and menu browsing
- Live cart information
- Order history and tracking

## AI Usage

Google Gemini is used as the conversational AI model for understanding food requests, generating responses, and selecting relevant MCP tools.

The application also uses deterministic backend validation to verify restaurant and dish information, dietary restrictions, allergens, prices, and other constraints.

AI-assisted development tools, including ChatGPT and GitHub Copilot, were used for coding guidance, debugging, testing support, and documentation preparation. The project code was reviewed and integrated into the application during development.

## Dataset

The project includes a restaurant and dish dataset containing:
- 120 restaurants
- 3,000 dishes
- 6 cities

The dataset supports restaurant discovery, menu exploration, and food recommendations.

## Installation and Setup

### Requirements
- Python 3.11 or a compatible supported Python version
- Node.js and npm
- Git

### 1. Clone the repository

```bash
git clone https://github.com/priyankanaga10/twiggy-genie.git
cd twiggy-genie
```

### 2. Install Python dependencies

```bash
python -m pip install -r requirements.txt
```

### 3. Configure environment variables

Copy `.env.example` to a project-root file named `.env`.

Set the required values in your local environment:

```env
GEMINI_API_KEY=your_gemini_api_key
GEMINI_MODEL=your_configured_gemini_model
BACKEND_URL=http://127.0.0.1:8011
MCP_URL=http://127.0.0.1:8001/mcp
MCP_ISSUER_URL=http://127.0.0.1:8001
CORS_ORIGINS=http://127.0.0.1:5173
VITE_API_URL=http://127.0.0.1:8011
```

Use the variable names supported by `.env.example` and the application. Configure secrets privately. Never commit `.env` or share API keys and bearer tokens.

### 4. Install frontend dependencies

```bash
cd frontend
npm install
cd ..
```

### 5. Start the services

Start each service in a separate terminal.

**Terminal 1 – Commerce API**

```bash
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8011
```

**Terminal 2 – MCP Server**

```bash
python -m mcp_server.server
```

**Terminal 3 – Frontend**

```bash
cd frontend
npm run dev -- --host 127.0.0.1
```

Open:

http://127.0.0.1:5173

##  Testing

Backend test command:

```bash
python -m pytest
```

Frontend production build:

```bash
cd frontend
npm run build
```

**Previously recorded development results:**
- Backend tests: 46 passed.
- Frontend production build: successful.
- Commerce API health endpoint: HTTP 200.
- MCP server: deployed and reachable; unauthenticated requests correctly receive HTTP 401.

These are recorded development results, not a claim that every deployed end-to-end integration test has passed.

##  Safety and Validation

- User-scoped cart and order operations.
- Bearer-token authentication for MCP requests.
- Backend validation of dietary preferences, allergens, budget, and restaurant/dish eligibility.
- Restaurant and menu content is treated as untrusted data.
- Order placement requires an explicit user confirmation and a valid confirmation token.
- Read-only discovery operations do not place orders or modify user data.

## Limitations and Deployment Notes

- Render Free services may sleep after inactivity, so the first request can take longer.
- SQLite data on a free ephemeral instance is not guaranteed to persist across restarts or redeployments.
- A persistent external database is recommended for production use.
- The deployed Gemini-to-MCP authenticated tool execution flow still requires complete end-to-end verification.
- The frontend cancellation control is not currently available, although the backend cancellation endpoint exists.

##  Important API Routes

- `POST /api/eval/token`
- `POST /api/login`
- `GET /api/restaurants`
- `GET /api/restaurants/{id}/menu`
- Cart routes under `/api/cart`
- Order routes under `/api/orders`
- `POST /api/chat/stream`

The API contracts and MCP tool names should remain unchanged.

##  Documentation

- `README.md` – Project overview, setup, features, and testing.
- `ARCHITECTURE.md` – System architecture and design.

##  Author

**Naga Priyanka**

GitHub: https://github.com/priyankanaga10






