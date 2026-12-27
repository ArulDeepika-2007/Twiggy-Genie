# Twiggy Genie Round 2

Local Python application using the unchanged files in `dataset/`. No external packages or API keys are required. Python 3.12 was used for testing.

## Start

From the project directory, run

```powershell
python -B server.py
```

The JSON API listens on `http://127.0.0.1:8000`. Stop it with Ctrl+C. Carts and orders are held in memory and reset on restart. Orders are simulated locally.

## API

| Method | Path | Purpose |
| --- | --- | --- |
| GET | `/restaurants?city=Delhi` | List restaurants, optionally by city |
| GET | `/restaurants/R001/menu` | Retrieve a menu |
| POST | `/carts` | Create a cart with `{"profile":{"diet":"veg","allergens":["peanut"],"city":"Bengaluru"}}` |
| POST | `/carts/{id}/items` | Add `{"dish_id":"D0001","quantity":1}` |
| POST | `/carts/{id}/remove` | Remove `{"dish_id":"D0001"}` |
| GET | `/carts/{id}` | Read the cart |
| POST | `/carts/{id}/quote` | Quote with `{"address":{"lat":12.97,"lng":77.59}}` |
| POST | `/orders` | Place a confirmed order with `{"cart_id":"…","confirmed":true}` |
| POST | `/agent` | Submit `{"text":"get me a light jain lunch","profile":{"diet":"jain","city":"Mumbai"}}` |
| POST | `/agent/confirm` | Confirm a proposal with `{"cart_id":"…","confirmed":true}` |

Order and agent requests can include an `address` object with latitude and longitude. ETA uses the maximum preparation time in the cart plus estimated travel time, calculated from great-circle distance at an assumed 25 km/h. This is an estimate, not live routing. Time-constrained requests require coordinates. The agent asks for clarification when it cannot identify a request, and identifies substitutions for confirmation. For a large order, update the profile budget and resubmit with `large_order_confirmed: true` after the user explicitly agrees to the quantity and estimate. A separate order confirmation is still required.

Diet values are `veg`, `jain`, `egg`, and `nonveg`. Allergy filtering uses the dataset's declared allergens. It cannot verify real kitchen cross-contact or ingredient changes. One cart contains dishes from one open restaurant.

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

The unit suite exercises commerce operations and HTTP request handling using in-memory connections. M6 runs all 40 supplied intents through the agent and commerce flow, including confirmation and simulated ordering where applicable. It uses each city's mean restaurant coordinates as a synthetic delivery location. Clarifications and refusals are evaluated as terminal outcomes.

The agent uses deterministic text rules and catalog matching. It does not call an external language model and may ask for clarification or offer an alternative for requests outside those rules.
