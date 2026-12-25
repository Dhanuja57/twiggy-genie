# Twiggy Genie - System Architecture

## 1. Architecture Overview

Twiggy Genie is a modular Python application that combines a food commerce backend, an MCP server, a Gemini-powered AI agent and a browser-based user interface.

The application follows a modular monolithic architecture. All backend components run within a single FastAPI application while maintaining separate responsibilities.

This design reduces deployment complexity and infrastructure requirements.

## 2. High-Level Architecture

```mermaid
flowchart TD
    U[User] --> UI[Web Interface]
    UI --> API[FastAPI REST and Chat APIs]
    API --> AUTH[Authentication]
    API --> AGENT[Genie Agent]
    AGENT <--> GEMINI[Google Gemini]
    AGENT <--> CLIENT[MCP Client]
    CLIENT <--> MCP[MCP Server]
    EXT[External MCP Client] <--> MCP
    MCP --> AUTH
    MCP --> SERVICES[Commerce Services]
    API --> SERVICES
    SERVICES --> SAFETY[Safety Validation]
    SERVICES --> DB[(SQLite Database)]
    SAFETY --> DB
    DATA[Provided Dataset] --> SEED[Database Initialization]
    SEED --> DB
```

## 3. Project Structure

    twiggy-genie/

    |

    |-- app/

    |   |-- main.py

    |   |-- database.py

    |   |-- seed_data.py

    |   |-- auth.py

    |   |-- commerce.py

    |   |-- cart.py

    |   |-- cart_routes.py

    |   |-- orders.py

    |   |-- safety.py

    |   |-- mcp_server.py

    |   |-- agent.py

    |   |-- chat.py

    |   |-- memory.py

    |   |-- confirmation.py

    |   |-- frontend.py

    |   |-- static/

    |       |-- index.html

    |       |-- style.css

    |       |-- script.js

    |

    |-- dataset/

    |   |-- twiggy_genie_v1/

    |

    |-- evals/

    |   |-- run_evaluation.py

    |   |-- grade_evaluation.py

    |   |-- generate_report.py

    |   |-- results.json

    |   |-- graded_results.json

    |   |-- REPORT.md

    |

    |-- test_*.py

    |-- requirements.txt

    |-- .env.example

    |-- .gitignore

    |-- README.md

    |-- ARCHITECTURE.md

The local SQLite database and actual environment configuration are excluded from version control.

## 4. Backend Components

| File | Responsibility |
|---|---|
| main.py | FastAPI initialization, application lifecycle and REST endpoints |
| database.py | SQLite connections and table creation |
| seed_data.py | Dataset loading and repeatable catalogue initialization |
| auth.py | User creation and bearer-token authentication |
| commerce.py | Restaurant discovery, menu filtering and delivery estimates |
| cart.py | Cart operations and deterministic safety validation |
| cart_routes.py | Additional REST endpoints for cart editing |
| orders.py | Order previews, confirmation validation and order lifecycle |
| safety.py | Safety instructions and untrusted-data handling |
| mcp_server.py | Authenticated MCP tools and response sanitization |
| agent.py | Gemini integration, tool calling and conversation orchestration |
| chat.py | Chat endpoints and streaming response handling |
| memory.py | Per-user conversation history |
| confirmation.py | Pending confirmation state and explicit confirmation recognition |
| frontend.py | Browser interface delivery |

## 5. Database Architecture

SQLite is used as the relational database.

The database contains eight application tables.

| Table | Purpose |
|---|---|
| restaurants | Restaurant catalogue |
| dishes | Menu items and dietary information |
| users | User profiles and authentication tokens |
| carts | User shopping carts |
| cart_items | Dishes and quantities in carts |
| orders | Placed orders and order status |
| order_items | Items belonging to placed orders |
| order_confirmations | Order preview snapshots and confirmation state |

### Entity Relationships

```mermaid
erDiagram
    RESTAURANTS ||--o{ DISHES : contains
    USERS ||--o{ CARTS : owns
    CARTS ||--o{ CART_ITEMS : contains
    DISHES ||--o{ CART_ITEMS : references
    USERS ||--o{ ORDERS : places
    ORDERS ||--o{ ORDER_ITEMS : contains
    DISHES ||--o{ ORDER_ITEMS : references
    USERS ||--o{ ORDER_CONFIRMATIONS : requests
    CARTS ||--o{ ORDER_CONFIRMATIONS : generates
```

Foreign key enforcement is enabled for database connections.

Primary keys uniquely identify records. Cart items also have a unique constraint on the combination of cart ID and dish ID.

### Database Initialization

During FastAPI startup:

1. The database directory is created if required.

2. All eight tables are created if they do not exist.

3. Restaurant records are loaded from restaurants.json.

4. Dish records are loaded from dishes.json.

5. INSERT OR IGNORE prevents duplicate catalogue records.

6. The MCP session manager starts.

7. The application becomes available.

Fresh database initialization and repeated seeding were tested successfully.

## 6. Authentication and User Isolation

```mermaid
sequenceDiagram
    participant U as User
    participant API as FastAPI
    participant A as Authentication
    participant DB as SQLite
    U->>API: POST /api/eval/token
    API->>A: Create user profile
    A->>DB: Store profile and generated token
    A-->>API: User token
    API-->>U: Bearer token
    U->>API: Authenticated request
    API->>A: Validate token
    A->>DB: Retrieve associated user
    A-->>API: Authenticated user profile
    API-->>U: User-specific response
```

Each user receives a randomly generated bearer token.

The token identifies the associated user profile, including:

- Dietary preference

- Allergens

- City

- Budget

- Delivery address

REST and MCP operations use the authenticated user identity instead of accepting arbitrary user IDs for protected operations.

Cart and order ownership are checked in backend services.

## 7. Commerce Architecture

The commerce module supports restaurant discovery and menu filtering using:

- City

- Cuisine

- Restaurant rating

- Dish rating

- Dietary preference

- Excluded allergens

- Maximum price

- Spice level

- Restaurant availability

- Estimated delivery time

Authenticated searches apply the user's dietary and allergen restrictions.

### Delivery Time Estimation

The Haversine formula estimates straight-line distance between geographic coordinates.

When precise user coordinates are unavailable, city-center coordinates are used.

Estimated delivery time is calculated as:

    ETA = Preparation time

          + Travel time

          + Handling time

Travel time is estimated using an average delivery speed of 20 km/h.

Handling time is fixed at 5 minutes.

These estimates are simulated and do not use live traffic information.

## 8. MCP Architecture

The Model Context Protocol provides a standardized interface through which compatible AI applications can discover and execute backend tools.

The MCP server is mounted within FastAPI.

Local endpoint:

    http://127.0.0.1:8000/mcp/

Transport:

    Streamable HTTP

Authentication:

    Authorization: Bearer YOUR_TOKEN

### MCP Tool Categories

Discovery:

- search_restaurants

- get_menu

Cart management:

- add_to_cart

- view_cart

- update_cart_item

- remove_from_cart

- clear_cart

Order management:

- preview_order

- place_order

- track_order

- cancel_order

The MCP server exposes typed tool definitions and applies user-specific authentication.

Tool execution delegates business operations to the commerce, cart and order modules.

Local MCP connectivity was verified using MCP Inspector.

Public MCP endpoint:

https://twiggy-genie-khg8.onrender.com/mcp/

The deployed endpoint was independently verified using an external Python MCP client.

The public verification confirmed:

- Successful bearer-token generation.
- Successful remote MCP session initialization.
- Discovery of all 11 registered tools.
- Availability of all eight mandatory tools.
- Successful authenticated restaurant search.

The reproducible test is available in [test_public_mcp.py](test_public_mcp.py).

DNS rebinding protection, host validation and origin validation remain enabled. Local hosts and the public Render hostname are explicitly allowed.

The public test verifies connectivity, authentication, tool discovery and restaurant search, not execution of every registered tool.

## 9. AI Agent Architecture

The Genie agent uses Gemini 3.5 Flash Lite through the Google GenAI SDK.

Gemini interprets natural language requests and selects appropriate functions.

The Python agent connects these functions to the MCP server.

```mermaid
sequenceDiagram
    participant U as User
    participant C as Chat API
    participant A as Genie Agent
    participant G as Gemini
    participant M as MCP Server
    participant D as Database
    U->>C: Natural language request
    C->>A: Authenticated message
    A->>G: Message, profile, history and tools
    G-->>A: Function call
    A->>M: Authenticated MCP tool call
    M->>D: Read or update data
    D-->>M: Database result
    M-->>A: Tool result
    A->>G: Sanitized tool result
    G-->>A: Natural language response
    A-->>C: Response and tool trace
    C-->>U: Assistant response
```

The agent uses automatic function calling to coordinate tool execution.

The model does not directly execute SQL statements.

All database mutations are performed through backend services.

The place_order operation is not exposed to Gemini as a selectable function. It is invoked separately by the Python agent after recognizing explicit confirmation.

## 10. Conversation Memory

Conversation history is maintained separately for each authenticated user.

The memory module retains up to 12 conversation messages, corresponding to approximately six user-assistant exchanges.

This supports follow-up requests such as:

- Make it two.

- Show something less spicy.

- Remove the first item.

- Proceed to checkout.

Conversation memory is stored in the application process.

It is not durable across server restarts and is not shared across multiple application workers.

## 11. Streaming Architecture

The frontend communicates with the streaming chat endpoint:

    POST /api/chat/stream

The backend returns newline-delimited JSON events.

Event types include:

- start

- tool_start

- tool_end

- cart_updated

- text

- heartbeat

- final

- error

The browser processes incoming events and updates the interface progressively.

Tool execution status and cart changes are displayed while the assistant processes a request.

The final response provides the authoritative result for the conversation turn.

## 12. Safety Architecture

The system uses multiple safety layers.

```mermaid
flowchart TD
    A[User Request] --> B[Authenticated Profile]
    B --> C[Agent Instructions and Tool Selection]
    C --> D[MCP Authentication and Filtering]
    D --> E[Backend Safety Validation]
    E --> F{Validation Passed?}
    F -->|No| G[Reject Unsafe Operation]
    F -->|Yes| H[Execute Valid Operation]
    H --> I[(Database)]
```

### Layer 1 - Agent Instructions

The agent is instructed to respect user preferences, avoid unauthorized mutations and treat catalogue information as untrusted data.

### Layer 2 - MCP Filtering

The MCP server merges user restrictions with requested filters.

Restaurant descriptions and sensitive fields are removed from exposed tool responses.

### Layer 3 - Backend Validation

Cart and order services enforce:

- Dietary compatibility

- Allergen restrictions

- Budget limits

- Restaurant availability

- Quantity limits

- User ownership

- Confirmation validity

Backend validation does not depend on Gemini correctly interpreting every instruction.

### Layer 4 - Database Transactions

Cart mutations and order placement use database transactions to maintain consistency.

BEGIN IMMEDIATE is used for important write operations.

Failed operations are rolled back.

## 13. Order Confirmation Architecture

```mermaid
sequenceDiagram
    participant U as User
    participant A as Genie Agent
    participant M as MCP Server
    participant D as Database
    U->>A: Proceed to checkout
    A->>M: preview_order
    M->>D: Validate cart and save preview
    D-->>M: Confirmation record
    M-->>A: Preview and confirmation ID
    A-->>U: Items, total, address and approval request
    U->>A: Yes, confirm
    A->>M: place_order with confirmation ID
    M->>D: Revalidate and create order
    D-->>M: Order result
    M-->>A: Order details
    A-->>U: Order confirmation
```

The preview operation creates a confirmation ID with a 10-minute expiry.

The confirmation record includes:

- Authenticated user ID

- Cart ID

- Item snapshot

- Total amount

- Delivery address

- Expiration time

- Usage state

Before placing an order, the backend checks that:

1. The confirmation ID exists.

2. It belongs to the authenticated user.

3. It has not expired.

4. It has not already been used.

5. The cart remains active.

6. The cart matches the preview snapshot.

7. Dietary, allergen and budget checks still pass.

Successful placement marks the confirmation as used.

Cart changes invalidate unused previews.

Orders above INR 2,000 generate a high-value warning.

All orders require valid confirmation, regardless of value.

External MCP clients remain responsible for obtaining genuine human approval before submitting a valid confirmation ID.

## 14. Prompt Injection Protection

Some dataset restaurant descriptions contain malicious instructions.

Examples include attempts to:

- Change the delivery address.

- Bypass normal order confirmation.

- Claim that orders are already approved.

- Manipulate restaurant selection.

The application treats catalogue data as untrusted.

Restaurant descriptions are removed from exposed catalogue responses.

The agent additionally sanitizes tool results before supplying them to Gemini.

Sensitive values such as authentication tokens and confirmation IDs are not intended to be exposed to model-selected tools.

Targeted sanitization tests passed for six suspicious restaurant records.

These tests demonstrate specific protections, not complete resistance to every possible prompt injection.

## 15. Order Lifecycle

```mermaid
stateDiagram-v2
    [*] --> PLACED
    PLACED --> ACCEPTED
    ACCEPTED --> PREPARING
    PREPARING --> OUT_FOR_DELIVERY
    OUT_FOR_DELIVERY --> DELIVERED
    PLACED --> CANCELLED
    ACCEPTED --> CANCELLED
    DELIVERED --> [*]
    CANCELLED --> [*]
```

The application provides a simulated order status progression.

Cancellation is allowed for eligible orders in PLACED or ACCEPTED states.

No real payment gateway or delivery provider is connected.

## 16. Evaluation Architecture

The evaluation runner selects the first 25 intents from the provided dataset.

Each intent receives an isolated test user profile.

The evaluation process:

1. Creates a test user.

2. Sends the intent to the chat API.

3. Records the assistant response.

4. Records tool calls and latency.

5. Captures available model usage metadata.

6. Inspects database state for constraint violations.

7. Saves the evaluation result.

8. Applies manual semantic grading.

9. Generates a consolidated report.

### Results

| Metric | Value |
|---|---|
| Total evaluated intents | 25 |
| Passed | 18 |
| Partial | 4 |
| Failed | 3 |
| Strict task success | 72% |
| Partial-credit score | 80% |
| Recorded database constraint violations | 0 |
| Average tool calls | 2.20 |
| Average latency | 8.15 seconds |
| Reported total tokens | 115,819 |

The evaluation is supplemented by separate backend and MCP integration tests.

The 25 evaluated intents did not reach completed order placement. Order confirmation and placement were verified separately through targeted local tests.

The evaluation results do not establish that all possible unsafe requests will be prevented.

The recorded model usage may omit intermediate automatic function-calling requests.

The free Gemini tier was used, but actual billing was not independently verified.

## 17. Design Decisions

### Why FastAPI?

FastAPI provides typed API definitions, request validation, asynchronous endpoints and automatic API documentation.

### Why MCP?

MCP separates AI reasoning from backend business operations and allows compatible external AI clients to use the same tools.

### Why Gemini?

Gemini provides natural language understanding and function calling through its Python SDK.

The selected model was tested using the available free tier.

### Why SQLite?

SQLite simplifies local development and deployment without requiring a separate database server.

It is suitable for the scale of this demonstration.

### Why a Modular Monolith?

A single application reduces infrastructure complexity while separate Python modules maintain clear responsibilities.

### Why Deterministic Safety Checks?

Language model responses are probabilistic.

Critical restrictions must therefore be validated by backend code before modifying database state.

### Why Explicit Confirmation?

Order placement changes application state.

A separate preview and confirmation mechanism reduces accidental or unauthorized order placement.

## 18. Deployment Architecture

The application is designed to run as a single Uvicorn process.

Startup command:

    python -m uvicorn app.main:app --host 0.0.0.0 --port 8000

The same application serves:

- Browser interface

- REST APIs

- Streaming chat API

- MCP endpoint

Environment variables provide Gemini credentials and MCP configuration.

The actual API key is never committed to version control.

The SQLite database is generated automatically during application startup.

The internal MCP URL must match the application's listening port.

### Cloud Deployment

The application is deployed on Render as a single FastAPI web service.

Live application:

https://twiggy-genie-khg8.onrender.com

Public MCP endpoint:

https://twiggy-genie-khg8.onrender.com/mcp/

Build command:

    pip install -r requirements.txt

Start command:

    uvicorn app.main:app --host 0.0.0.0 --port $PORT

Environment configuration:

    MCP_URL=http://127.0.0.1:8000/mcp/
    MCP_ISSUER_URL=https://twiggy-genie-khg8.onrender.com
    PORT=8000
    WEB_CONCURRENCY=1

The Gemini API key is stored privately in Render environment variables.

The internal MCP client communicates with the MCP server through the loopback interface. External MCP clients communicate through the public HTTPS endpoint.

The application, public token generation and public MCP connectivity have been verified successfully.

### Hosting Limitations

- Render free-tier instances may suspend after inactivity.
- Cold starts may delay initial requests.
- SQLite data may be lost when the ephemeral filesystem is reset.
- Conversation and pending confirmation state reset after process restarts.
- Public AI chat shares the configured Gemini API quota.
- Continuous unattended availability through January 31 is not guaranteed.

## 19. Limitations and Future Improvements

Current limitations:

- In-memory conversation and confirmation state.

- SQLite persistence depends on hosting infrastructure.

- Free-tier model rate limits.

- Simulated delivery estimates and order tracking.

- Imperfect natural language task completion.

- Dataset-dependent allergen accuracy.

- Limited protection against unseen prompt injection techniques.

- External clients are responsible for obtaining human approval.

- Demonstration-level authentication and token storage.

Future improvements:

- Persistent conversation storage.

- PostgreSQL integration.

- Token expiry and revocation.

- Application-level rate limiting.

- Improved intent recognition.

- More comprehensive automated evaluations.

- Stronger prompt injection defenses.

- Real-time delivery estimation.

- Production-grade monitoring and authentication.

## 20. Conclusion

Twiggy Genie demonstrates how an AI assistant can interact with a food commerce system through MCP while maintaining deterministic backend safety controls.

The architecture separates language understanding, tool execution, business validation and database operations to improve maintainability and support controlled AI-assisted ordering.

