"""Local JSON HTTP API. Run with python -B server.py."""
import json
import os
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs, urlparse
from agent import Agent
from commerce import Commerce, CommerceError


def make_handler(commerce, agent):
    class Handler(BaseHTTPRequestHandler):
        def respond(self, status, data):
            body = json.dumps(data, ensure_ascii=False).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            url = urlparse(self.path)
            parts = url.path.strip("/").split("/")
            try:
                if parts == ["restaurants"]:
                    city = parse_qs(url.query).get("city", [None])[0]
                    result = [r for r in commerce.restaurants.values()
                              if city is None or r["city"].lower() == city.lower()]
                elif len(parts) == 3 and parts[0] == "restaurants" and parts[2] == "menu":
                    result = commerce.get_menu(parts[1])
                elif len(parts) == 2 and parts[0] == "carts":
                    result = commerce.summary(parts[1])
                else:
                    return self.respond(404, {"error": "Route not found"})
                self.respond(200, result)
            except CommerceError as exc:
                self.respond(400, {"error": str(exc)})

        def do_POST(self):
            try:
                length = int(self.headers.get("Content-Length", "0"))
                if length < 0 or length > 100000:
                    raise CommerceError("Invalid request size")
                data = json.loads(self.rfile.read(length) or b"{}")
                if not isinstance(data, dict):
                    raise CommerceError("Expected a JSON object")
                parts = urlparse(self.path).path.strip("/").split("/")
                if parts == ["carts"]:
                    result = {"cart_id": commerce.create_cart(data.get("profile", {}))}
                elif len(parts) == 3 and parts[0] == "carts" and parts[2] == "items":
                    result = commerce.add_to_cart(parts[1], data["dish_id"], data.get("quantity", 1))
                elif len(parts) == 3 and parts[0] == "carts" and parts[2] == "remove":
                    result = commerce.remove_from_cart(parts[1], data["dish_id"])
                elif len(parts) == 3 and parts[0] == "carts" and parts[2] == "quote":
                    result = commerce.summary(parts[1], data.get("address"))
                elif parts == ["orders"]:
                    result = commerce.place_order(data["cart_id"], confirmed=data.get("confirmed", False),
                                                  address=data.get("address"))
                elif parts == ["agent"]:
                    result = agent.handle(data["text"], data.get("profile", {}), data.get("address"),
                                          large_order_confirmed=data.get("large_order_confirmed", False))
                elif parts == ["agent", "confirm"]:
                    result = agent.confirm(data["cart_id"], data.get("confirmed", False), data.get("address"))
                else:
                    return self.respond(404, {"error": "Route not found"})
                self.respond(200, result)
            except (ValueError, KeyError, TypeError, AttributeError) as exc:
                self.respond(400, {"error": str(exc)})
    return Handler


if __name__ == "__main__":
    commerce = Commerce()
    port = int(os.environ.get("PORT", 8000))
    server = HTTPServer(("0.0.0.0", port), make_handler(commerce, Agent(commerce)))
    print(f"Twiggy Commerce listening on http://0.0.0.0:{port}", flush=True)
    server.serve_forever()
