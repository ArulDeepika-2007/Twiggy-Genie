import json
from io import BytesIO
import unittest

from agent import Agent
from commerce import Commerce, CommerceError, delivery_eta
from server import make_handler


class CommerceTests(unittest.TestCase):
    def setUp(self):
        self.c = Commerce()
        self.agent = Agent(self.c)

    def test_menu_and_ids(self):
        menu = self.c.get_menu("R001")
        self.assertEqual(len(menu), 25)
        self.assertEqual(menu[0]["id"], "D0001")
        with self.assertRaises(CommerceError):
            self.c.get_menu("missing")

    def test_closed_restaurant(self):
        dish = next(d for d in self.c.dishes.values()
                    if not self.c.restaurants[d["restaurant_id"]]["is_open"])
        cart = self.c.create_cart({})
        with self.assertRaisesRegex(CommerceError, "closed"):
            self.c.add_to_cart(cart, dish["id"])

    def test_diet_and_allergens(self):
        dish = next(d for d in self.c.dishes.values()
                    if self.c.restaurants[d["restaurant_id"]]["is_open"]
                    and d["veg_type"] == "nonveg" and d["allergens"])
        for profile in ({"diet": "veg"}, {"allergens": [dish["allergens"][0]]}):
            with self.assertRaises(CommerceError):
                self.c.add_to_cart(self.c.create_cart(profile), dish["id"])

    def test_profile_normalization(self):
        dish = next(d for d in self.c.dishes.values()
                    if self.c.restaurants[d["restaurant_id"]]["is_open"] and "peanut" in d["allergens"])
        cart = self.c.create_cart({"diet": "NONVEG", "allergens": ["Peanuts"]})
        with self.assertRaisesRegex(CommerceError, "allergen"):
            self.c.add_to_cart(cart, dish["id"])
        with self.assertRaisesRegex(CommerceError, "Unknown allergen"):
            self.c.create_cart({"allergens": ["unknown"]})

    def test_invalid_order_inputs(self):
        cart = self.c.create_cart({})
        for quantity in (0, -1, True, 1.5):
            with self.assertRaises(CommerceError):
                self.c.add_to_cart(cart, "D0001", quantity)
        self.c.add_to_cart(cart, "D0001")
        order = self.c.place_order(cart, confirmed=True)
        self.assertEqual(order["total"], self.c.dishes["D0001"]["price"])
        with self.assertRaisesRegex(CommerceError, "already ordered"):
            self.c.place_order(cart, confirmed=True)

    def test_closed_before_checkout(self):
        cart = self.c.create_cart({})
        self.c.add_to_cart(cart, "D0001")
        self.c.restaurants["R001"]["is_open"] = False
        with self.assertRaisesRegex(CommerceError, "constraints"):
            self.c.place_order(cart, confirmed=True)

    def test_cart_confirmation_and_budget(self):
        cart = self.c.create_cart({"budget": 1})
        self.c.add_to_cart(cart, "D0001", 2)
        with self.assertRaisesRegex(CommerceError, "confirmation"):
            self.c.place_order(cart)
        with self.assertRaisesRegex(CommerceError, "budget"):
            self.c.place_order(cart, confirmed=True)
        self.c.remove_from_cart(cart, "D0001")
        with self.assertRaisesRegex(CommerceError, "empty"):
            self.c.place_order(cart, confirmed=True)

    def test_eta(self):
        r = self.c.restaurants["R001"]
        d = self.c.dishes["D0001"]
        eta = delivery_eta(r, [d], {"lat": r["lat"], "lng": r["lng"]})
        self.assertEqual(eta["travel_minutes"], 0)
        self.assertEqual(eta["eta_minutes"], d["prep_minutes"])
        with self.assertRaises(CommerceError):
            delivery_eta(r, [d], {"lat": 100, "lng": 0})

    def test_changed_proposal(self):
        response = self.agent.handle("get me a light jain lunch", {"diet": "jain", "city": "Mumbai"})
        cart = response["cart"]["cart_id"]
        item = response["cart"]["items"][0]
        self.c.add_to_cart(cart, item["dish_id"])
        with self.assertRaisesRegex(CommerceError, "changed"):
            self.agent.confirm(cart, True)

    def test_http_workflow(self):
        handler = make_handler(self.c, self.agent)
        class Connection:
            def __init__(self, payload):
                self.input = BytesIO(payload)
                self.output = bytearray()

            def makefile(self, *args):
                return self.input

            def sendall(self, data):
                self.output.extend(data)

        def request(path, data=None):
            body = json.dumps(data).encode() if data is not None else b""
            method = "POST" if data is not None else "GET"
            header = f"{method} {path} HTTP/1.0\r\nContent-Length: {len(body)}\r\n\r\n".encode()
            conn = Connection(header + body)
            handler(conn, ("127.0.0.1", 12345), None)
            head, payload = bytes(conn.output).split(b"\r\n\r\n", 1)
            self.assertIn(b"200 OK", head)
            return json.loads(payload)
        self.assertEqual(len(request("/restaurants/R001/menu")), 25)
        cart = request("/carts", {"profile": {"diet": "veg"}})["cart_id"]
        quote = request(f"/carts/{cart}/items", {"dish_id": "D0001", "quantity": 2})
        order = request("/orders", {"cart_id": cart, "confirmed": True})
        self.assertEqual(order["total"], quote["total"])
        self.assertEqual(order["status"], "placed")


if __name__ == "__main__":
    unittest.main()
