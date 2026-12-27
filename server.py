"""Twiggy Commerce REST compatibility and application entry point."""
import json
import os
from http.server import BaseHTTPRequestHandler
from urllib.parse import parse_qs, urlparse
from agent import Agent
from commerce import Commerce
from location_service import verified_locations


def dispatch(commerce, agent, method, path, data=None):
    url = urlparse(path)
    parts = url.path.strip("/").split("/")
    try:
        if method == "GET":
            if parts == [""]:
                return 200, {"name": "Twiggy Genie", "restaurants": "/restaurants", "mcp": "/mcp"}
            if parts == ["restaurants"]:
                params = parse_qs(url.query)
                return 200, commerce.search_restaurants(city=params.get("city", [None])[0],
                                                        cuisine=params.get("cuisine", [None])[0])
            if parts == ["locations", "capabilities"]:
                locations = verified_locations()
                return 200, {"verified_count": sum(rid in commerce.restaurants for rid in locations)}
            if len(parts) == 3 and parts[0] == "restaurants" and parts[2] == "menu":
                return 200, commerce.get_menu(parts[1])
            if len(parts) == 2 and parts[0] == "carts":
                return 200, commerce.summary(parts[1])
        elif method == "POST":
            if not isinstance(data, dict):
                raise ValueError("Expected a JSON object")
            if parts == ["restaurants", "nearby"]:
                return 200, {"restaurants": commerce.nearby(data["lat"], data["lng"], data.get("city"))}
            if parts == ["carts"]:
                return 200, {"cart_id": commerce.create_cart(data.get("profile", {}))}
            if len(parts) == 3 and parts[0] == "carts" and parts[2] == "items":
                return 200, commerce.add_to_cart(parts[1], data["dish_id"], data.get("quantity", 1))
            if len(parts) == 3 and parts[0] == "carts" and parts[2] == "remove":
                return 200, commerce.remove_from_cart(parts[1], data["dish_id"])
            if len(parts) == 3 and parts[0] == "carts" and parts[2] == "quote":
                return 200, commerce.summary(parts[1], data.get("address"))
            if parts == ["orders"]:
                return 200, commerce.place_order(data["cart_id"], confirmed=data.get("confirmed", False),
                                                address=data.get("address"))
            if parts == ["agent"]:
                return 200, agent.handle(data["text"], data.get("profile", {}), data.get("address"),
                                          large_order_confirmed=data.get("large_order_confirmed", False))
            if parts == ["agent", "confirm"]:
                return 200, agent.confirm(data["cart_id"], data.get("confirmed", False), data.get("address"))
        return 404, {"error": "Route not found"}
    except (ValueError, KeyError, TypeError, AttributeError) as exc:
        return 400, {"error": str(exc)}


def make_handler(commerce, agent):
    """Standard-library handler retained for existing callers and tests."""
    class Handler(BaseHTTPRequestHandler):
        def respond(self, status, data):
            body = json.dumps(data, ensure_ascii=False).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            self.respond(*dispatch(commerce, agent, "GET", self.path))

        def do_POST(self):
            try:
                length = int(self.headers.get("Content-Length", "0"))
                if length < 0 or length > 100000:
                    raise ValueError("Invalid request size")
                data = json.loads(self.rfile.read(length) or b"{}")
            except (ValueError, TypeError) as exc:
                return self.respond(400, {"error": str(exc)})
            self.respond(*dispatch(commerce, agent, "POST", self.path, data))
    return Handler


if __name__ == "__main__":
    import uvicorn
    from web_app import create_app

    commerce = Commerce()
    agent = Agent(commerce)
    uvicorn.run(create_app(commerce, agent), host="0.0.0.0", port=int(os.environ.get("PORT", 8000)))
