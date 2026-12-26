# Twiggy Genie – System Architecture

## 1. Overview

Twiggy Genie is a full-stack AI-powered food ordering agent. It combines a React frontend, FastAPI Commerce API, Google Gemini, and an authenticated Model Context Protocol (MCP) server.

The system helps users discover restaurants, explore menus, receive food recommendations, manage carts, and place orders through a conversational interface.

## 2. Architecture Diagram

```mermaid
flowchart TD
    U[User] --> F[React + Vite Frontend]
    F -->|HTTP / Streaming Requests| API[FastAPI Commerce API]
    API -->|Authentication and Chat| G[Google Gemini]
    G -->|Tool Calls| MCP[Authenticated MCP Server]
    MCP -->|Bearer Token Requests| API
    API --> DB[(SQLite Database)]
    API -->|Validated Results| G
    G -->|Final Response| API
    API -->|Streaming Response| F
    F --> U
```

## 3. System Components

### A. Frontend – React and Vite

The frontend provides the user interface.

Responsibilities:
- User signup and login.
- Conversational food discovery.
- Displaying restaurant and menu information.
- Showing AI responses and tool activity.
- Managing the shopping cart.
- Displaying order history and tracking information.
- Sending authenticated requests to the backend.

The frontend uses `VITE_API_URL` to identify the Commerce API.

### B. Commerce API – FastAPI

The Commerce API is the central application backend.

Responsibilities:
- User authentication and profile management.
- Restaurant and menu retrieval.
- Cart management.
- Order preview and placement.
- Order tracking and cancellation.
- Dietary, allergen, budget, and order validation.
- Gemini chatbot integration and streaming responses.

The backend uses SQLite for application data storage.

### C. AI Agent – Google Gemini

Gemini provides natural-language understanding and conversational intelligence.

Responsibilities:
- Understanding user food requests.
- Identifying relevant restaurant and menu searches.
- Selecting appropriate MCP tools.
- Generating conversational recommendations.
- Using tool results to prepare responses.

Backend validation checks recommendations before they are presented to users.

### D. MCP Server – Model Context Protocol

The MCP server exposes authenticated tools through Streamable HTTP.

It communicates with the Commerce API using bearer-token authentication.

The eight MCP tools are:

| Tool | Responsibility |
|---|---|
| `search_restaurants` | Search available restaurants |
| `get_menu` | Retrieve restaurant menus |
| `add_to_cart` | Add selected dishes to a cart |
| `view_cart` | Retrieve the current cart |
| `preview_order` | Calculate and preview an order |
| `place_order` | Place a confirmed order |
| `track_order` | Retrieve order status |
| `cancel_order` | Request order cancellation |

## 4. Request and Authentication Flow

1. The user signs up or logs in through the React frontend.
2. The Commerce API authenticates the user and returns an application bearer token.
3. The frontend includes the token in authenticated API requests.
4. For conversational requests, the frontend sends the user's message to the chat streaming endpoint.
5. The backend communicates with Gemini.
6. Gemini can request an appropriate MCP tool.
7. The MCP client forwards the user's bearer token to the authenticated MCP server.
8. The MCP server validates the token through the Commerce API.
9. The MCP tool executes the corresponding API operation.
10. Tool results return to Gemini.
11. The backend validates recommendation results and produces the final response.
12. The frontend displays the response and relevant cart or order information.

## 5. Data Model

The application uses SQLite to store application data.

The main logical entities include:

### User / Profile
- User identifier
- Authentication credentials
- Profile information
- Dietary preferences
- Jain preference
- Allergen restrictions

### Restaurant
- Restaurant identifier
- Restaurant name
- City
- Cuisine
- Description
- Location coordinates
- Rating
- Opening hours
- Availability status
- Price band

### Dish
- Dish identifier
- Restaurant identifier
- Dish name
- Vegetarian classification
- Jain-friendly status
- Spice level
- Allergens
- Price
- Preparation time
- Rating

### Cart
- Cart identifier
- User identifier
- Selected dishes
- Quantities
- Item prices

### Order
- Order identifier
- User identifier
- Order items
- Total amount
- Order status
- Confirmation information

### Logical Relationships

- One restaurant can contain multiple dishes.
- A user can have a cart containing multiple dishes.
- A user can place multiple orders.
- An order contains one or more order items.
- User preferences are used during recommendation and order validation.

The exact database schema and field constraints are defined in the backend source code.

## 6. Safety and Validation

The application uses backend validation to protect important operations.

- User-specific cart and order access.
- Bearer-token authentication for MCP requests.
- Dietary and Jain preference validation.
- Allergen checks.
- Budget and price validation.
- Restaurant and dish identity verification.
- Explicit user confirmation before order placement.
- Order preview before final confirmation.
- Restaurant and menu descriptions are treated as untrusted data rather than AI instructions.

The AI assistant cannot independently bypass backend validation.

## 7. Design Trade-offs

### SQLite

SQLite provides a lightweight database suitable for development and demonstration. It avoids the need for a separate database server.

However, an external persistent database is more suitable for a production system with multiple users and reliable long-term data storage.

### MCP Tool Architecture

MCP separates AI tool interaction from business logic. This makes the agent's capabilities easier to organize and extend.

The Commerce API remains responsible for validation and actual business operations.

### Gemini Integration

Gemini provides natural-language understanding and tool selection. Backend validation provides deterministic checks for important business rules.

This combination balances conversational flexibility with application-level safety.

### Render Free Deployment

The frontend and backend services are deployed using Render.

Free services can sleep after inactivity, causing slower first requests. Ephemeral storage also means SQLite data is not guaranteed to survive restarts or redeployments.

## 8. Limitations and Future Improvements

- Use a persistent managed database for production.
- Complete and verify deployed Gemini-to-MCP authenticated tool execution.
- Add comprehensive automated end-to-end tests.
- Improve order cancellation controls in the frontend.
- Improve monitoring, logging, and error reporting.
- Add stronger deployment security and production configuration.

## 9. Deployment Architecture

The project has three deployed services:

| Component | Deployment |
|---|---|
| React Frontend | Render Static Site |
| FastAPI Commerce API | Render Web Service |
| MCP Server | Render Web Service |

**Live Application:** https://twiggy-genie-frontend.onrender.com

**GitHub Repository:** https://github.com/priyankanaga10/twiggy-genie

---

**Project:** Twiggy Genie – AI-Powered Food Ordering Agent

**Author:** Naga Priyanka





