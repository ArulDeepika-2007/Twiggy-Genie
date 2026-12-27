"""Integration tests using the official SDK over real Streamable HTTP."""
import asyncio
import json
import socket
import threading
import time
import unittest
from unittest.mock import patch
from urllib.request import Request, urlopen

from mcp import Client
import uvicorn
from agent import Agent
from commerce import Commerce
from mcp_gateway import ToolSession
from web_app import create_app


class MCPIntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.commerce = Commerce()
        cls.agent = Agent(cls.commerce)
        cls.socket = socket.socket()
        cls.socket.bind(("127.0.0.1", 0))
        cls.socket.listen(128)
        cls.port = cls.socket.getsockname()[1]
        cls.server = uvicorn.Server(uvicorn.Config(create_app(cls.commerce, cls.agent),
                                                   log_level="error", lifespan="on"))
        cls.thread = threading.Thread(target=cls.server.run, kwargs={"sockets": [cls.socket]}, daemon=True)
        cls.thread.start()
        deadline = time.monotonic() + 15
        while not cls.server.started and cls.thread.is_alive() and time.monotonic() < deadline:
            time.sleep(0.02)
        if not cls.server.started:
            cls.server.should_exit = True
            cls.thread.join(5)
            cls.socket.close()
            raise RuntimeError("Local ASGI server did not start")
        cls.base = f"http://127.0.0.1:{cls.port}"

    @classmethod
    def tearDownClass(cls):
        cls.server.should_exit = True
        cls.thread.join(10)
        cls.socket.close()

    def test_streamable_http_discovery_and_tools(self):
        async def exercise():
            async with Client(self.base + "/mcp") as client:
                tools = ToolSession(client)
                await tools.discover()
                self.assertEqual(tools.names, {"search_restaurants", "get_menu", "create_cart",
                                               "add_to_cart", "view_cart", "place_order"})
                restaurants = await tools.call("search_restaurants", city="Bengaluru")
                self.assertTrue(any(r["id"] == "R001" for r in restaurants["restaurants"]))
                menu = await tools.call("get_menu", restaurant_id="R001")
                self.assertEqual(menu["menu"][0]["id"], "D0001")
                cart = await tools.call("create_cart", profile={"diet": "veg", "city": "Bengaluru"})
                cart_id = cart["cart_id"]
                added = await tools.call("add_to_cart", cart_id=cart_id, dish_id="D0001", quantity=1)
                viewed = await tools.call("view_cart", cart_id=cart_id)
                self.assertEqual(added, viewed)
                self.assertEqual(viewed["total"], menu["menu"][0]["price"])
                invalid = await client.call_tool("add_to_cart", {"cart_id": cart_id, "dish_id": "D0001", "quantity": 0})
                self.assertTrue(invalid.is_error)
                unknown = await client.call_tool("get_menu", {"restaurant_id": "missing"})
                self.assertTrue(unknown.is_error)
                unconfirmed = await client.call_tool("place_order", {"cart_id": cart_id, "confirmed": False})
                self.assertTrue(unconfirmed.is_error)
                order = await tools.call("place_order", cart_id=cart_id, confirmed=True)
                self.assertEqual(order["status"], "placed")
                self.assertEqual(order["total"], viewed["total"])
        asyncio.run(exercise())

    def test_agent_discovers_and_calls_mcp_tools(self):
        calls = []
        original = ToolSession.call
        async def record(session, name, **arguments):
            calls.append(name)
            return await original(session, name, **arguments)
        with patch.object(ToolSession, "call", record):
            proposal = self.agent.handle("get me a light jain lunch", {"diet": "jain", "city": "Mumbai"})
            self.assertEqual(proposal["action"], "confirm")
            order = self.agent.confirm(proposal["cart"]["cart_id"], True)
        self.assertEqual(order["status"], "placed")
        for name in ("search_restaurants", "get_menu", "create_cart", "add_to_cart", "view_cart", "place_order"):
            self.assertIn(name, calls)

    def test_rest_on_same_service(self):
        def request(path, data=None):
            req = Request(self.base + path, data=json.dumps(data).encode() if data is not None else None,
                          headers={"Content-Type": "application/json"})
            with urlopen(req, timeout=10) as response:
                self.assertEqual(response.status, 200)
                return json.load(response)
        self.assertEqual(request("/")["mcp"], "/mcp")
        self.assertEqual(len(request("/restaurants/R001/menu")), 25)
        cart = request("/carts", {"profile": {"diet": "veg"}})["cart_id"]
        added = request(f"/carts/{cart}/items", {"dish_id": "D0001", "quantity": 1})
        self.assertEqual(request(f"/carts/{cart}"), added)
        self.assertEqual(request("/orders", {"cart_id": cart, "confirmed": True})["status"], "placed")

    def test_frontend_assets_and_config(self):
        req = Request(self.base + "/", headers={"Accept": "text/html"})
        with urlopen(req, timeout=10) as response:
            self.assertEqual(response.status, 200)
            self.assertIn("text/html", response.headers["Content-Type"])
            self.assertIn(b"/static/app.js", response.read())
        for path in ("/static/app.js", "/static/styles.css", "/static/food-images.js", "/static/assets/hero.webp", "/static/credits.html"):
            with urlopen(self.base + path, timeout=10) as response:
                self.assertEqual(response.status, 200)
                self.assertTrue(response.read())
        with urlopen(self.base + "/ui-config", timeout=10) as response:
            self.assertIn("apiBaseUrl", json.load(response))

    def test_expanded_menu_over_mcp_and_rest(self):
        from urllib.request import urlopen

        dish = next(d for d in self.commerce.dishes.values() if d.get("catalog_version") == 2
                    and self.commerce.restaurants[d["restaurant_id"]]["is_open"])

        async def exercise():
            async with Client(self.base + "/mcp") as client:
                tools = ToolSession(client)
                await tools.discover()
                menu = await tools.call("get_menu", restaurant_id=dish["restaurant_id"])
                self.assertIn(dish["id"], {item["id"] for item in menu["menu"]})
                cart = await tools.call("create_cart", profile={})
                added = await tools.call("add_to_cart", cart_id=cart["cart_id"], dish_id=dish["id"])
                order = await tools.call("place_order", cart_id=cart["cart_id"], confirmed=True)
                self.assertEqual(added["total"], dish["price"])
                self.assertEqual(order["total"], dish["price"])

        asyncio.run(exercise())
        with urlopen(self.base + "/restaurants/" + dish["restaurant_id"] + "/menu") as response:
            self.assertIn(dish["id"], {item["id"] for item in json.load(response)})
        city = self.commerce.restaurants[dish["restaurant_id"]]["city"]
        proposal = self.agent.handle("I would like " + dish["name"], {"city": city})
        self.assertEqual(proposal["action"], "confirm")
        self.assertEqual(proposal["dish"], dish["name"])


if __name__ == "__main__":
    unittest.main()
