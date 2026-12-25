# Twiggy Genie

An AI-powered food ordering assistant that connects natural language conversations to a food commerce backend using the Model Context Protocol (MCP).

Built for the **AccioJob India AI Open – Round 2 AI Engineer Challenge**.

## Live Demo

| Resource | URL |
|---|---|
| Live application | https://twiggy-genie-khg8.onrender.com |
| Public MCP endpoint | https://twiggy-genie-khg8.onrender.com/mcp/ |
| API documentation | https://twiggy-genie-khg8.onrender.com/docs |
| Health endpoint | https://twiggy-genie-khg8.onrender.com/health |
| GitHub repository | https://github.com/Dhanuja57/twiggy-genie |

The application is deployed on Render's free hosting tier. The first request after inactivity may experience a cold-start delay.

The MCP endpoint requires a valid bearer token and is intended for MCP-compatible clients, not direct browser navigation.

## Project Overview

Twiggy Genie enables users to discover restaurants, explore menus, manage carts and place simulated food orders through natural language conversations.

Users can specify dietary preferences, allergies, budgets, cuisine preferences, spice levels and delivery requirements.

The system combines Gemini-powered reasoning with deterministic backend validation to support personalized and controlled food ordering.

## Key Features

- Natural language food ordering

- Personalized and isolated user profiles

- Restaurant and menu discovery

- Dietary and allergen filtering

- Budget-aware recommendations

- Estimated delivery time filtering

- Multi-turn conversations

- Streaming AI responses

- Visible tool execution traces

- Live cart management

- Explicit order confirmation

- High-value order warnings

- Order tracking and cancellation

- Prompt injection sanitization

- Authenticated remote MCP integration

- Automatic database initialization and seeding

## Technology Stack

| Component | Technology |
|---|---|
| Programming language | Python 3.14 |
| Backend | FastAPI |
| Application server | Uvicorn |
| AI model | Gemini 3.5 Flash Lite |
| AI SDK | Google GenAI |
| Tool integration | Model Context Protocol |
| MCP SDK | MCP Python SDK 2.4.0 |
| MCP transport | Streamable HTTP |
| HTTP client | httpx2 |
| Database | SQLite |
| Frontend | HTML, CSS, JavaScript |
| Authentication | Per-user bearer tokens |
| Configuration | Python-dotenv |
| Validation | Pydantic |
| Deployment | Render |
| Version control | Git and GitHub |

## Dataset

The application uses the Twiggy Genie dataset supplied for the challenge.

| Dataset component | Count |
|---|---:|
| Restaurants | 120 |
| Dishes | 3,000 |
| Supported cities | 6 |
| Sample evaluation intents | 40 |
| Evaluated intents | 25 |

Supported cities:

- Bengaluru

- Mumbai

- Delhi

- Hyderabad

- Pune

- Chennai

The database is automatically initialized and seeded during application startup. Repeatable seeding prevents duplicate catalogue records.

## System Architecture

```mermaid

flowchart TD

    A[User] --> B[Genie Web Application]

    B --> C[FastAPI Chat API]

    C --> D[Gemini AI Agent]

    D --> E[MCP Client]

    E --> F[Authenticated MCP Server]

    X[External MCP Client] --> F

    F --> G[Commerce and Safety Services]

    G --> H[(SQLite Database)]

    C --> I[Conversation and Confirmation State]

```

The web assistant communicates with the MCP server through a real MCP client using Streamable HTTP.

External MCP-compatible clients can independently connect to the same authenticated MCP server.

For detailed architecture and implementation decisions, see [ARCHITECTURE.md](ARCHITECTURE.md).

## Local Installation

### 1. Clone the repository

```bash

git clone https://github.com/Dhanuja57/twiggy-genie.git

cd twiggy-genie

```

### 2. Create a virtual environment

```bash

python -m venv .venv

```

Windows PowerShell:

```powershell

.\.venv\Scripts\Activate.ps1

```

Linux or macOS:

```bash

source .venv/bin/activate

```

### 3. Install dependencies

```bash

python -m pip install -r requirements.txt

```

### 4. Configure environment variables

Windows PowerShell:

```powershell

Copy-Item .env.example .env

```

Linux or macOS:

```bash

cp .env.example .env

```

Update the private `.env` file:

```env

GEMINI_API_KEY=your_actual_api_key

MCP_URL=http://127.0.0.1:8000/mcp/

MCP_ISSUER_URL=http://localhost:8000

```

A valid Gemini API key is required for AI chat functionality.

Never commit the actual `.env` file or expose API keys and bearer tokens.

### 5. Start the application

```bash

python -m uvicorn app.main:app --host 0.0.0.0 --port 8000

```

The database and restaurant catalogue are initialized automatically.

### 6. Open the application

| Resource | Local URL |
|---|---|
| Web application | http://localhost:8000 |
| Swagger documentation | http://localhost:8000/docs |
| Health endpoint | http://localhost:8000/health |
| MCP endpoint | http://localhost:8000/mcp/ |

## Authentication

The application supports isolated user profiles using bearer tokens.

Create a user through:

```http

POST /api/eval/token

Content-Type: application/json

```

Example request:

```json

{

    "diet": "veg",

    "allergens": ["peanut"],

    "city": "Chennai",

    "budget": 500,

    "address": "Demo Delivery Address"

}

```

Use the returned token in authenticated requests:

```http

Authorization: Bearer YOUR_TOKEN

```

Each user's profile, cart and orders are isolated.

The token is generated dynamically and is not hardcoded in the application or public MCP test script.

## MCP Tools

The MCP server exposes 11 tools, including all eight mandatory challenge tools.

| Tool | Purpose |
|---|---|
| `search_restaurants` | Discover matching restaurants |
| `get_menu` | Retrieve filtered restaurant menus |
| `add_to_cart` | Add a dish to the cart |
| `view_cart` | Retrieve the current cart |
| `update_cart_item` | Set an item's quantity |
| `remove_from_cart` | Remove a dish |
| `clear_cart` | Empty the cart |
| `preview_order` | Generate an order summary and confirmation ID |
| `place_order` | Place an order using a valid confirmation ID |
| `track_order` | Retrieve order status |
| `cancel_order` | Cancel an eligible order |

The server uses Streamable HTTP and per-user bearer-token authentication.

DNS rebinding protection, host validation and origin validation remain enabled. Local development hosts and the deployed Render hostname are explicitly allowed.

## Public MCP Verification

The public MCP server was successfully verified using an external Python MCP client.

The reproducible test is available in [test_public_mcp.py](test_public_mcp.py).

After installing the project dependencies, run:

```bash

python test_public_mcp.py

```

The script:

1\. Creates an isolated test user through the public API.

2\. Obtains a bearer token dynamically.

3\. Initializes a remote MCP session.

4\. Discovers all 11 registered tools.

5\. Verifies the presence of all eight mandatory tools.

6\. Executes an authenticated restaurant search.

Observed results:

| Verification | Result |
|---|---|
| Public token generation | Passed |
| Public MCP session initialization | Passed |
| Registered tools discovered | 11 |
| Mandatory tools available | 8/8 |
| Authenticated restaurant search | Passed |
| Direct unauthenticated browser access | Rejected |

Local MCP connectivity was also verified using MCP Inspector.

The public test does not require a Gemini API key and does not consume Gemini inference quota.

Its scope is authentication, tool discovery and restaurant search rather than execution of every MCP tool.

## Safety Guardrails

Safety restrictions are enforced in backend services rather than relying exclusively on AI instructions.

### Dietary Safety

Supports vegetarian, non-vegetarian, Jain and eggetarian profiles.

Authenticated dietary restrictions cannot be relaxed through MCP search parameters.

### Allergen Protection

Profile allergens are combined with additional requested exclusions during discovery.

Dishes containing allergens excluded by the authenticated profile are rejected during cart validation.

### Budget Protection

Cart additions and order placement are validated against the user's budget.

### Restaurant Availability

Closed restaurants cannot accept new orders.

### Order Confirmation

Orders require a valid, unexpired, user-specific confirmation ID generated by the preview operation.

Confirmation IDs expire after 10 minutes and cannot be reused.

Cart changes invalidate pending order previews.

The web assistant handles explicit user confirmation separately from Gemini tool selection. The final order-placement operation is not directly exposed to Gemini.

External MCP clients are responsible for obtaining genuine user approval before using a confirmation ID.

### High-Value Orders

Orders exceeding INR 2,000 generate an additional warning in the order preview.

### Prompt Injection Protection

Restaurant descriptions are treated as untrusted data and removed from exposed catalogue responses.

Sensitive fields are sanitized before tool results are supplied to the AI model.

Backend validation remains active independently of model-generated instructions.

## Order Lifecycle

```mermaid

flowchart TD

    A[PLACED] --> B[ACCEPTED]

    B --> C[PREPARING]

    C --> D[OUT_FOR_DELIVERY]

    D --> E[DELIVERED]

    A --> F[CANCELLED]

    B --> F

```

Order status transitions are simulated.

Cancellation is supported for eligible orders in the PLACED or ACCEPTED state.

No real payments or food deliveries occur.

## Evaluation Results

The first 25 supplied sample intents were evaluated end-to-end using the live local AI assistant.

| Metric | Result |
|---|---:|
| Evaluated intents | 25 |
| Passed | 18 |
| Partially passed | 4 |
| Failed | 3 |
| Strict task success rate | 72% |
| Partial-credit score | 80% |
| Recorded database constraint violations | 0 |
| Average tool calls | 2.20 |
| Average latency | 8.15 seconds |
| Reported total tokens | 115,819 |

The evaluation combines manual semantic grading with automated database safety checks.

Strict task success is calculated as:

```text

18 / 25 × 100 = 72%

```

Partial-credit scoring assigns one point to a pass, half a point to a partial pass and zero points to a failure.

```text

(18 + 4 × 0.5) / 25 × 100 = 80%

```

The reported token usage is based on available SDK response metadata and may not include every intermediate model request.

The Gemini free tier was used. Actual billing was not independently verified.

The 25-intent evaluation did not reach completed order placement. Order confirmation and placement were verified separately through targeted local tests.

Zero recorded database constraint violations applies to the evaluated cases and does not establish universal safety.

Detailed evaluation evidence:

- [Evaluation report](evals/REPORT.md)

- [Raw evaluation results](evals/results.json)

- [Graded evaluation results](evals/graded_results.json)

## Additional Verification

Targeted backend tests verified:

- Dietary and allergen restrictions

- Budget enforcement

- User isolation

- Cart editing

- Invalid confirmation rejection

- Duplicate order prevention

- Order lifecycle transitions

- Prompt injection sanitization

- High-value order warnings

- Fresh database initialization

- Repeatable dataset seeding

The final targeted guardrail test passed all 11 checks.

These targeted checks complement the natural language evaluation and public MCP connectivity test.

## Example User Requests

- Find spicy vegetarian food under INR 300.

- Suggest Jain-friendly lunch options.

- Find food without peanuts or dairy.

- Add two portions of chicken biryani.

- Change the quantity to one.

- Show my cart.

- Proceed to checkout.

- Yes, confirm the order.

- Track my order.

Recommendations and cart operations remain subject to the authenticated user's profile and backend restrictions.

## Deployment

The application is deployed as a FastAPI web service on Render.

Build command:

```bash

pip install -r requirements.txt

```

Start command:

```bash

uvicorn app.main:app --host 0.0.0.0 --port $PORT

```

Deployment configuration:

```env

MCP_URL=http://127.0.0.1:8000/mcp/

MCP_ISSUER_URL=https://twiggy-genie-khg8.onrender.com

PORT=8000

WEB_CONCURRENCY=1

```

The Gemini API key is configured privately through Render environment variables.

The deployed application initializes its database and seeds the supplied catalogue during startup.

## Known Limitations

- AI responses may occasionally require clarification or fail to complete an intended task.

- Gemini free-tier quotas may affect availability.

- The public demo shares the configured Gemini API quota.

- Render's free hosting tier may suspend inactive instances, causing cold-start delays.

- Continuous unattended availability through January 31 is not guaranteed.

- SQLite data may be lost when the hosting instance is replaced or its ephemeral filesystem is reset.

- User tokens, carts and orders may need to be recreated after a database reset.

- Conversation memory and pending confirmation state are maintained in the application process and reset after a restart.

- Delivery estimates use approximate city-center distances and preparation times rather than live traffic.

- Restaurant availability is based on the supplied dataset.

- Allergen protection relies on dataset accuracy and does not guarantee prevention of cross-contamination.

- Prompt injection sanitization tests do not establish complete resistance to all possible attacks.

- External MCP clients must obtain genuine user approval before using confirmation IDs.

- Orders and delivery status are simulated.

- No real payments or food deliveries occur.

## Author

**Dhanuja Shri P**

AccioJob India AI Open – Round 2 AI Engineer Challenge

