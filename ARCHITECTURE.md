# Twiggy Genie architecture

Twiggy Genie is a Python food discovery and simulated ordering application.
The website, REST API and MCP endpoint run in one Starlette application served
by Uvicorn. There is no external language model in the request path.

## Components and request flow

```mermaid
flowchart TD
    Browser[Browser: HTML, CSS, JavaScript] -->|JSON REST| Web[Starlette routes]
    Browser -->|static assets| Static[Static files]
    Client[MCP client] -->|Streamable HTTP /mcp| MCP[MCP SDK server]
    Web --> Dispatch[server.dispatch]
    Dispatch --> Agent[Deterministic agent]
    Dispatch --> Commerce[Commerce]
    Agent -->|SDK client and ToolSession| MCP
    MCP -->|six tool handlers| Commerce
    Commerce --> Catalog[JSON restaurants and dishes]
    Commerce --> Memory[In-memory carts and orders]
    Dispatch --> Locations[Verified location registry]
    Commerce --> Locations
```

`server.py` starts Uvicorn and contains the REST dispatcher. `web_app.py`
serves the frontend, maps REST routes to the dispatcher and mounts the MCP
application. The parent lifespan runs the MCP session manager. Static files
come from `frontend/`. Browser requests use the same origin by default;
`/ui-config` can supply a different API base URL.

REST handlers call the shared `Commerce` instance. The agent in `agent.py`
interprets requests with text rules, discovers tools using an SDK client
connected to the in-process MCP server, and calls them through `ToolSession`.
The MCP handlers in `mcp_service.py` delegate to the same commerce methods
used by REST. The agent produces a proposal and requires a separate
confirmation before placing an order.

## REST and MCP

The website at `/` is returned for HTML requests; the same route returns
service information for JSON clients. `/mcp` is the SDK Streamable HTTP
endpoint. REST routes include the following.

| Method and path | Purpose |
| --- | --- |
| `GET /ui-config` | Return the frontend API base URL setting. |
| `GET /restaurants` | List restaurants with optional city and cuisine filters. |
| `GET /restaurants/{restaurant_id}/menu` | List dishes for a restaurant. |
| `GET /locations/capabilities` | Report the verified location count. |
| `POST /restaurants/nearby` | Return straight-line distances for verified locations. |
| `POST /carts` | Create a cart from a profile. |
| `GET /carts/{id}` | Read cart items and total. |
| `POST /carts/{id}/items` | Add a dish and quantity. |
| `POST /carts/{id}/remove` | Remove a dish. |
| `POST /carts/{id}/quote` | Read a cart with a demo estimate. |
| `POST /orders` | Place a confirmed simulated order. |
| `POST /agent` | Request an agent proposal. |
| `POST /agent/confirm` | Confirm a pending proposal. |

See [README.md](README.md) for example request bodies.

| MCP tool | Responsibility |
| --- | --- |
| `search_restaurants` | List restaurants, optionally filtered by city and cuisine. |
| `get_menu` | Return the dishes for a restaurant. |
| `create_cart` | Create an in-memory cart with a dietary and allergen profile. |
| `add_to_cart` | Add a quantity of a dish to an existing cart. |
| `view_cart` | Return cart items and total, optionally with a demo estimate. |
| `place_order` | Place a simulated order when explicitly confirmed. |

## Data model and storage

`dataset/restaurants.json` and `dataset/dishes.json` are loaded at startup.
Each dish has an ID and a `restaurant_id` referencing a restaurant. CSV files
provide tabular copies; the running application reads JSON. The expanded
catalog includes descriptions, cuisine, meal categories and image references.
The numeric rating `-1` means unrated. Images and their credits are in
[frontend/ASSET_CREDITS.md](frontend/ASSET_CREDITS.md).

An in-memory cart has a generated ID, profile, dish quantities and an ordered
flag. A simulated order has a generated ID, cart summary and status. The
agent also holds pending proposals in memory. These records disappear on
restart and are not shared across processes. The separate
`dataset/verified_locations.json` registry supplies locations for nearby
discovery only when populated with verified records. It is empty in the
current project.

The browser keeps the current cart ID and restaurant display details in
session storage so it can restore the cart from the API during the session.

## Validation and application boundaries

- Commerce validates profiles, quantities, restaurant opening state, city
  and one-restaurant-per-cart constraints. Totals use catalog prices.
- Allergy-constrained orders require both complete and verified allergen
  declarations. Unknown declarations are excluded. The supplied catalog has
  no verified declarations and cannot establish real kitchen safety.
- Checkout rechecks constraints and requires explicit confirmation. The
  agent checks that its pending cart and address have not changed.
- The MCP transport is configured with a hostname allowlist and DNS
  rebinding protection. Login, user accounts and per-user authorization are
  not implemented. Do not treat the demo as a production commerce system.
- Browser geolocation requires an explicit action and browser permission.
  Nearby sorting is available only when the separate registry has entries.
  The browser does not persist a precise location for discovery.

## Trade-offs and limitations

The single-process design keeps setup simple but is unsuitable for durable
or multi-worker order storage. There is no payment, actual order fulfillment,
live availability feed, verified delivery routing or external LLM. Restaurant
opening states and prices are seed/demo data. ETA calculations use seed
coordinates and an assumed speed, not live traffic or verified delivery
availability. Nearby distances are straight-line distances, and none are
available from the empty registry. The rule-based agent has limited language
coverage. See [dataset/README.md](dataset/README.md) for data details.
