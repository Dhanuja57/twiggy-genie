

\# Twiggy Genie



An AI-powered food ordering assistant that enables users to discover restaurants, explore menus, manage carts and place orders through natural language conversations using the Model Context Protocol (MCP).



Built for the AccioJob India AI Open - Round 2 AI Engineer Challenge.



\## Project Overview



Twiggy Genie connects an AI assistant to a food commerce backend through MCP. Users can describe their food preferences, dietary restrictions, allergies, budget and delivery requirements in natural language.



The system combines Gemini-powered reasoning with deterministic backend safety checks to support personalized and controlled food ordering.



\## Key Features



\- Natural language food ordering

\- Personalized user profiles

\- Restaurant and menu discovery

\- Dietary and allergen filtering

\- Budget-aware recommendations and cart validation

\- Estimated delivery time filtering

\- Multi-turn conversations

\- Live cart management

\- Streaming AI responses

\- Visible tool execution traces

\- Explicit order confirmation

\- High-value order warnings

\- Order tracking and cancellation

\- Prompt injection sanitization

\- Remote MCP integration

\- Automated database initialization



\## Technology Stack



| Component | Technology |

|---|---|

| Programming language | Python 3.14 |

| Backend | FastAPI |

| Application server | Uvicorn |

| AI model | Gemini 3.5 Flash Lite |

| AI SDK | Google GenAI |

| Tool integration | Model Context Protocol |

| MCP transport | Streamable HTTP |

| Database | SQLite |

| Frontend | HTML, CSS, JavaScript |

| Authentication | Per-user bearer tokens |

| Configuration | Python-dotenv |

| Validation | Pydantic |



\## Dataset



The application uses the Twiggy Genie dataset provided for the challenge.



\- 120 restaurants

\- 3,000 dishes

\- 6 cities

\- 40 sample evaluation intents



Supported cities:



\- Bengaluru

\- Mumbai

\- Delhi

\- Hyderabad

\- Pune

\- Chennai



The database is automatically initialized and seeded when the application starts.



\## System Architecture



&#x20;   User

&#x20;     |

&#x20;     v

&#x20;   Genie Web Application

&#x20;     |

&#x20;     v

&#x20;   FastAPI Chat API

&#x20;     |

&#x20;     v

&#x20;   Gemini AI Agent

&#x20;     |

&#x20;     v

&#x20;   MCP Client

&#x20;     |

&#x20;     v

&#x20;   MCP Server

&#x20;     |

&#x20;     v

&#x20;   Commerce and Safety Services

&#x20;     |

&#x20;     v

&#x20;   SQLite Database



External MCP-compatible clients can also communicate directly with the authenticated MCP server.



For detailed architecture, refer to ARCHITECTURE.md.



\## Local Installation



\### 1. Clone the repository



&#x20;   git clone https://github.com/dhanuja57/twiggy-genie.git

&#x20;   cd twiggy-genie



\### 2. Create a virtual environment



&#x20;   python -m venv .venv



Windows PowerShell:



&#x20;   .\\.venv\\Scripts\\Activate.ps1



Linux or macOS:



&#x20;   source .venv/bin/activate



\### 3. Install dependencies



&#x20;   python -m pip install -r requirements.txt



\### 4. Configure environment variables



Copy .env.example to .env.



Add your own Gemini API key to the private .env file.



&#x20;   GEMINI\_API\_KEY=your\_actual\_api\_key

&#x20;   MCP\_URL=http://127.0.0.1:8000/mcp/

&#x20;   MCP\_ISSUER\_URL=http://localhost:8000



Never commit the actual .env file.



\### 5. Start the application



&#x20;   python -m uvicorn app.main:app --host 0.0.0.0 --port 8000



The database and catalogue are initialized automatically.



\### 6. Open the application



\- Web application: http://localhost:8000

\- Swagger documentation: http://localhost:8000/docs

\- Health endpoint: http://localhost:8000/health

\- MCP endpoint: http://localhost:8000/mcp/



\## Authentication



The application supports isolated user profiles using bearer tokens.



Create a user through:



&#x20;   POST /api/eval/token



Example request:



&#x20;   {

&#x20;       "diet": "veg",

&#x20;       "allergens": \["peanut"],

&#x20;       "city": "Chennai",

&#x20;       "budget": 500,

&#x20;       "address": "Demo Delivery Address"

&#x20;   }



Use the returned token in authenticated requests:



&#x20;   Authorization: Bearer YOUR\_TOKEN



Each user's profile, cart and orders are isolated.



\## MCP Tools



The MCP server exposes 11 tools.



| Tool | Purpose |

|---|---|

| search\_restaurants | Discover matching restaurants |

| get\_menu | Retrieve filtered restaurant menus |

| add\_to\_cart | Add a dish to the cart |

| view\_cart | Retrieve current cart |

| update\_cart\_item | Modify item quantity |

| remove\_from\_cart | Remove a dish |

| clear\_cart | Empty the cart |

| preview\_order | Generate order summary and confirmation ID |

| place\_order | Place an order using a valid confirmation ID |

| track\_order | Retrieve order status |

| cancel\_order | Cancel an eligible order |



The server uses Streamable HTTP and per-user bearer-token authentication.



External MCP connectivity was verified using MCP Inspector.



\## Safety Guardrails



Safety restrictions are enforced in backend services rather than relying exclusively on AI instructions.



\### Dietary Safety



Supports vegetarian, non-vegetarian, Jain and eggetarian profiles.



\### Allergen Protection



Dishes containing allergens excluded by the user are rejected during cart validation.



\### Budget Protection



Cart additions and order placement are validated against the user's budget.



\### Restaurant Availability



Closed restaurants cannot accept new orders.



\### Order Confirmation



Orders require a valid, unexpired, user-specific confirmation ID generated by the preview operation.



The web assistant handles explicit confirmation separately from Gemini tool selection.



Confirmation IDs cannot be reused, and cart changes invalidate pending previews.



\### High-Value Orders



Orders exceeding INR 2,000 generate an additional warning in the order preview.



\### Prompt Injection Protection



Restaurant descriptions are treated as untrusted data and removed from exposed catalogue responses.



Sensitive fields are sanitized before tool results are supplied to the AI model.



\## Order Lifecycle



&#x20;   PLACED

&#x20;     |

&#x20;     v

&#x20;   ACCEPTED

&#x20;     |

&#x20;     v

&#x20;   PREPARING

&#x20;     |

&#x20;     v

&#x20;   OUT\_FOR\_DELIVERY

&#x20;     |

&#x20;     v

&#x20;   DELIVERED



Order status transitions are simulated.



Cancellation is supported for eligible orders.



\## Evaluation Results



The first 25 provided sample intents were evaluated end-to-end using the live local AI assistant.



| Metric | Result |

|---|---|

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



The evaluation uses manual semantic grading and automated database safety checks.



The reported token usage is based on available SDK response metadata and may not include every intermediate model request.



The Gemini free tier was used. Actual billing was not independently verified.



Detailed results are available in:



\- evals/REPORT.md

\- evals/results.json

\- evals/graded\_results.json



\## Additional Verification



Targeted backend tests verified:



\- Dietary and allergen restrictions

\- Budget enforcement

\- User isolation

\- Cart editing

\- Invalid confirmation rejection

\- Duplicate order prevention

\- Order lifecycle transitions

\- Prompt injection sanitization

\- High-value order warnings

\- Fresh database initialization

\- Repeatable dataset seeding



The final targeted guardrail test passed all 11 checks.



\## Example User Requests



\- Find spicy vegetarian food under INR 300.

\- Suggest Jain-friendly lunch options.

\- Find food without peanuts or dairy.

\- Add two portions of chicken biryani.

\- Change the quantity to one.

\- Show my cart.

\- Proceed to checkout.

\- Yes, confirm the order.

\- Track my order.



\## Known Limitations



\- AI responses may occasionally require clarification or fail to complete an intended task.

\- Gemini free-tier quotas may affect availability.

\- Delivery estimates use simulated distance and preparation time rather than live traffic.

\- Restaurant availability is based on the supplied dataset.

\- Conversation memory is maintained in the application process and resets after a restart.

\- SQLite persistence depends on the hosting environment.

\- Allergen protection relies on dataset accuracy and does not guarantee prevention of cross-contamination.

\- Prompt injection sanitization tests do not establish complete resistance to all possible attacks.

\- External MCP clients must obtain genuine user approval before using confirmation IDs.

\- Orders and delivery status are simulated; no real payments or food deliveries occur.



\## Author



Dhanuja Shri P



AccioJob India AI Open - AI Engineer Challenge



