# Twiggy Genie Round 2

Food discovery and simulated ordering with a browser frontend, REST API and
MCP tools. Python 3.12 was used for testing. See [ARCHITECTURE.md](ARCHITECTURE.md)
for the request flow, data model and limitations.

## Start

From the project directory, run

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -B server.py
```

No login or test account is required. Authentication and user accounts are
not implemented. The commands above use the virtual environment directly.
For the test commands below, use its Python executable or activate it first.

The optional [`.env.example`](.env.example) lists the application settings.
The app reads environment variables from the process and does not load
`.env` automatically. No secret variables are required. In PowerShell, for
example, use `$env:PORT = "8000"` before starting the server. Leave
`TWIGGY_API_BASE_URL` unset or empty for same-origin requests.

The JSON API and MCP endpoint listen on port 8000 by default. Set `PORT` to use another port. Stop the service with Ctrl+C. Carts and orders are held in memory and reset on restart. Orders are simulated locally.

## MCP

The official Python MCP SDK v2 serves Streamable HTTP at `/mcp` on the same service as the REST API. The agent uses an SDK client connected in-process to the same MCP server and discovers tools before calling them.

The registered tools are `search_restaurants`, `get_menu`, `create_cart`, `add_to_cart`, `view_cart`, and `place_order`. Orders require `confirmed: true`.

For Render, install dependencies with `pip install -r requirements.txt` and start with `python server.py`. The service reads `PORT`. Verify MCP connectivity at the deployed URL after deployment.

Create a Render Web Service from the repository with the project root as its
root directory. Use the Python runtime, build command
`pip install -r requirements.txt` and start command `python server.py`.
Render supplies `PORT`. Open the service URL at `/` for the website, or
`/restaurants` for JSON. The MCP endpoint is `/mcp` and requires an MCP
client. No deployment or live connectivity verification is implied here.

## Website

Open `http://127.0.0.1:8000/` in a browser. The website is served by the same Starlette application as the REST API and MCP endpoint. It uses the existing cart and order APIs and requires an explicit checkout confirmation. Orders remain simulated and in memory.

The frontend uses the same origin by default. To point it at another compatible backend, set `TWIGGY_API_BASE_URL` to that backend's base URL. A different origin must support browser requests from the website origin. No API keys are needed. Browser requests to `/` receive HTML, while requests accepting JSON receive the existing service information.

Cuisine photographs are illustrative. See `frontend/ASSET_CREDITS.md` for sources and licensing.

## Catalog and location discovery

Restaurant menus can be filtered by diet, meal category and cuisine. The
expanded dishes are available through the existing REST and MCP menu tools.
New prices and preparation times are demo values. Allergy-constrained orders
require both `allergen_data_complete: true` and
`allergen_data_verified: true` with a valid declared allergen list. Missing or
unverified declarations are excluded, including the original seed records.
No seed dishes currently have verified allergen declarations. Orders without
allergy constraints continue to use the existing dietary rules.

Menu ratings are numeric. A rating of `-1` means unrated, outside the normal
0–5 rating range. Clients should display “Unrated” and exclude this sentinel
from averages and rating comparisons. Existing rated dishes retain their values.

The location dialog supports city browsing and an optional address held only
in the current page. It does not geocode or validate delivery addresses.
Browser location is requested only after an explicit click and only when
verified restaurant locations are available. Coordinates are sent to the
nearby endpoint for the request and are not stored by the application.
Distance sorting uses straight-line distances from the separate verified
registry. No verified locations are supplied, so the default experience is
city-based browsing. See `dataset/README.md` for the registry format.

`POST /restaurants/nearby` accepts `{"lat": ..., "lng": ...}` and an
optional city. `GET /locations/capabilities` reports the verified count.
Existing quote and agent ETA calculations remain demo estimates using the
unverified seed coordinates and an assumed speed. They do not establish
delivery availability or travel times.

For an optional browser smoke test, install Playwright separately and run

```powershell
python -m pip install playwright
python -m playwright install chromium
python -B browser_smoke.py
```

With Microsoft Edge installed, use `python -B browser_smoke.py --channel msedge` instead of installing Chromium.

## API

| Method | Path | Purpose |
| --- | --- | --- |
| GET | `/restaurants?city=Delhi` | List restaurants, optionally by city |
| GET | `/restaurants/R001/menu` | Retrieve a menu |
| POST | `/carts` | Create a cart with `{"profile":{"diet":"veg","city":"Bengaluru"}}` |
| POST | `/carts/{id}/items` | Add `{"dish_id":"D0001","quantity":1}` |
| POST | `/carts/{id}/remove` | Remove `{"dish_id":"D0001"}` |
| GET | `/carts/{id}` | Read the cart |
| POST | `/carts/{id}/quote` | Quote with `{"address":{"lat":12.97,"lng":77.59}}` |
| POST | `/orders` | Place a confirmed order with `{"cart_id":"…","confirmed":true}` |
| POST | `/agent` | Submit `{"text":"get me a light jain lunch","profile":{"diet":"jain","city":"Mumbai"}}` |
| POST | `/agent/confirm` | Confirm a proposal with `{"cart_id":"…","confirmed":true}` |

Order and agent requests can include an `address` object with latitude and longitude. ETA uses the maximum preparation time in the cart plus estimated travel time, calculated from great-circle distance at an assumed 25 km/h. This is an estimate, not live routing. Time-constrained requests require coordinates. The agent asks for clarification when it cannot identify a request, and identifies substitutions for confirmation. For a large order, update the profile budget and resubmit with `large_order_confirmed: true` after the user explicitly agrees to the quantity and estimate. A separate order confirmation is still required.

Diet values are `veg`, `jain`, `egg`, and `nonveg`. Allergy filtering uses the dataset's declared allergens. It cannot verify real kitchen cross-contact or ingredient changes. One cart contains dishes from one open restaurant.

## Feature status

| Status | Features |
| --- | --- |
| Working | Catalog browsing and filtering, cart totals, explicit order confirmation, REST and six MCP tools, rule-based agent, city selection. |
| Demo | Prices, availability and preparation times come from seed data. Orders are simulated and lost on restart. ETA uses seed coordinates and assumed speed. |
| Unavailable | Authentication, payments, fulfillment, live availability or traffic, external LLM, durable storage and verified nearby results from the currently empty location registry. |

Browser geolocation is requested only after a user action and permission when
verified locations exist. City browsing works without it. Allergy-constrained
orders cannot be fulfilled from the current seed catalog because its allergen
declarations are not verified.

## AI usage log

AI assistance in this submission included reviewing the source and writing
this documentation. Earlier development assistance included the allergen
handling, numeric unrated display and associated regression tests. The
application itself uses deterministic text rules and MCP tool calls; it
does not invoke an external LLM. The repository does not provide a complete
historical record of prompts or tools used for every earlier change.

## Example

```powershell
Invoke-RestMethod -Uri 'http://127.0.0.1:8000/restaurants/R001/menu'
$body = @{text='get me a light jain lunch'; profile=@{diet='jain'; city='Mumbai'}} | ConvertTo-Json -Depth 5
$proposal = Invoke-RestMethod -Method Post -Uri 'http://127.0.0.1:8000/agent' -ContentType 'application/json' -Body $body
$proposal
# After the user confirms the displayed proposal
$confirm = @{cart_id=$proposal.cart.cart_id; confirmed=$true} | ConvertTo-Json
Invoke-RestMethod -Method Post -Uri 'http://127.0.0.1:8000/agent/confirm' -ContentType 'application/json' -Body $confirm
```

## Tests

```powershell
python -B -m unittest -v
python -B eval_m6.py
```

The unit suite exercises commerce operations and HTTP request handling. `test_mcp.py` starts a local service and uses a real SDK client over Streamable HTTP to test discovery and tool calls, alongside REST and agent checks. M6 runs all 40 supplied intents through the agent and commerce flow, including confirmation and simulated ordering where applicable. It uses each city's mean restaurant coordinates as a synthetic delivery location. Clarifications and refusals are evaluated as terminal outcomes.

Latest local results for this documentation update

- `python -B -m unittest -v` — 21 tests passed.
- `python -B eval_m6.py` — 29/40 passed, exit code 1. Eleven cases require
  recommendations under allergy constraints, but no seed dishes have verified
  allergen declarations. Do not interpret the failed cases as safe matches.
- `python -B browser_smoke.py --channel msedge` — passed browse, search,
  menu, cart, checkout and mobile layout checks.

See [dataset/README.md](dataset/README.md) for the data format and
[frontend/IMAGE_AUDIT.md](frontend/IMAGE_AUDIT.md) for image mapping notes.

The agent uses deterministic text rules and catalog matching. It does not call an external language model and may ask for clarification or offer an alternative for requests outside those rules.
