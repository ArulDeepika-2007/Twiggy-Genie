"""Deterministic, local intent handling for the supplied commerce data."""
import re
import asyncio
from mcp import Client
from commerce import Commerce, CommerceError, UNRATED, allowed, delivery_eta, normalize_profile
from mcp_service import build_mcp
from mcp_gateway import ToolSession


class Agent:
    def __init__(self, commerce: Commerce):
        self.mcp = build_mcp(commerce)
        self.pending = {}

    def handle(self, text, profile, address=None, *, large_order_confirmed=False):
        async def run():
            async with Client(self.mcp) as client:
                try:
                    tools = ToolSession(client)
                    await tools.discover()
                    result = await self._handle(text, profile, address, large_order_confirmed, tools)
                except CommerceError as exc:
                    result = exc
            if isinstance(result, CommerceError):
                raise result
            return result
        return asyncio.run(run())

    async def _handle(self, text, profile, address, large_order_confirmed, tools):
        query = text.lower().strip()
        profile = normalize_profile(profile)
        allergens = set(profile.get("allergens", []))
        aliases = {"peanut": ("peanut", "peanuts"), "dairy": ("dairy", "milk"),
                   "gluten": ("gluten",), "soy": ("soy",), "egg": ("egg", "eggs"),
                   "shellfish": ("shellfish",), "tree_nut": ("tree nut", "tree nuts")}
        for allergen, names in aliases.items():
            for name in names:
                if re.search(r"\b(?:no|without|allergic to) " + re.escape(name) + r"\b|\b" + re.escape(name) + r"[- ]free\b", query):
                    allergens.add(allergen)
        profile["allergens"] = sorted(allergens)
        if re.search(r"\bjain\b", query):
            profile["diet"] = "jain"
        elif re.search(r"\bvegetarian\b", query) and profile.get("diet") != "jain":
            profile["diet"] = "veg"
        if re.search(r"\b(make it|change it) (two|three|\d+)\b", query):
            return {"action": "clarify", "message": "Which item should I change?"}
        if query in ("something nice", "anything", "surprise me"):
            return {"action": "clarify", "message": "What food or budget would you prefer?"}
        city = profile.get("city", "").lower()
        catalog = (await tools.call("search_restaurants", city=city))["restaurants"]
        restaurants = [r for r in catalog if r["is_open"]]
        restaurant_map = {r["id"]: r for r in restaurants}
        if not restaurants:
            return {"action": "clarify", "message": "Which supported city are you in?"}
        if "order from" in query:
            named = [r for r in restaurants if r["name"].lower() in query]
            if not named:
                return {"action": "clarify", "message": "I cannot find that restaurant in your city. Which restaurant would you like?"}
            restaurants = named
        standard_request = re.search(r"\b(food|meal|lunch|dinner|spicy|jain|vegetarian|chicken|paneer|biryani|dessert|prawn|crab|egg|chinese|order from)\b", query)
        ids = {r["id"] for r in restaurants}
        allergens = set(profile.get("allergens", []))
        requested = query
        for names in aliases.values():
            for name in names:
                requested = re.sub(r"\b(?:no|without|allergic to) " + re.escape(name) + r"\b|\b"
                                   + re.escape(name) + r"[- ]free\b", "", requested)
        # Explicit food requests that conflict with the profile need an alternative.
        conflicts = (("prawn" in requested or "crab" in requested) and "shellfish" in allergens
                     or re.search(r"\beggs?\b", requested) and "egg" in allergens
                     or "chinese" in query and "soy" in allergens)
        if conflicts:
            return {"action": "refuse", "message": "I cannot recommend that request with your stated allergy. Would you like a different dish?"}
        quantity = 1
        match = re.search(r"\border (\d+)\b", query)
        if match:
            quantity = int(match.group(1))
        elif "for two" in query:
            quantity = 2
        if quantity < 1:
            return {"action": "clarify", "message": "How many servings would you like?"}
        budget = profile.get("budget")
        limit = re.search(r"\bunder (\d+)\b", query)
        if limit:
            budget = min(budget, int(limit.group(1))) if budget is not None else int(limit.group(1))
        deadline = re.search(r"\b(?:in|within|arrives in) (\d+) minutes\b", query)
        if deadline and address is None:
            return {"action": "clarify", "message": "A demo time estimate requires coordinates. It cannot confirm delivery availability or arrival."}
        keywords = [word for word in ("chicken", "paneer", "biryani", "dessert", "jain", "spicy")
                    if word in query]
        candidates = []
        desserts = ("jamun", "rasmalai", "brownie", "custard", "kheer", "chikki", "ice cream", "halwa")
        menus = await asyncio.gather(*(tools.call("get_menu", restaurant_id=r["id"]) for r in restaurants))
        dishes = [d for menu in menus for d in menu["menu"]]
        named_dishes = {d["name"].lower() for d in dishes if d.get("catalog_version") == 2
                        and re.search(r"(?<!\w)" + re.escape(d["name"].lower()) + r"(?!\w)", query)}
        if not standard_request and not named_dishes:
            return {"action": "clarify", "message": "What dish or type of food would you like?"}
        for dish in dishes:
            if dish["restaurant_id"] not in ids or not allowed(dish, profile):
                continue
            restaurant = restaurant_map[dish["restaurant_id"]]
            if "chinese" in requested and restaurant["cuisine"].lower() != "chinese":
                continue
            if any(word in requested and word not in dish["name"].lower() for word in ("prawn", "crab")):
                continue
            if re.search(r"\beggs?\b", requested) and dish["veg_type"] != "egg":
                continue
            if deadline:
                restaurant = restaurant_map[dish["restaurant_id"]]
                if delivery_eta(restaurant, [dish], address)["eta_minutes"] > int(deadline.group(1)):
                    continue
            name = dish["name"].lower()
            if named_dishes and name not in named_dishes:
                continue
            if "chicken" in keywords and "chicken" not in name:
                continue
            if "paneer" in keywords and "paneer" not in name:
                continue
            if "biryani" in keywords and "biryani" not in name:
                continue
            if "dessert" in keywords and dish.get("meal_category") != "Dessert" and not any(x in name for x in desserts):
                continue
            if "spicy" in keywords and dish["spice_level"] < 4:
                continue
            candidates.append(dish)
        substituted = False
        if not candidates and "biryani" in keywords and ("chicken" in keywords or "paneer" in keywords):
            protein = "chicken" if "chicken" in keywords else "paneer"
            candidates = [d for d in dishes
                          if d["restaurant_id"] in ids and protein in d["name"].lower()
                          and allowed(d, profile)
                          and (not deadline or delivery_eta(restaurant_map[d["restaurant_id"]],
                               [d], address)["eta_minutes"] <= int(deadline.group(1)))]
            substituted = bool(candidates)
        if not candidates:
            message = "No matching dish meets your dietary and allergen constraints."
            if allergens:
                message += " Dishes with unknown or unverified allergen information are excluded."
            return {"action": "refuse", "message": message}
        # Evaluate the requested quantity before enforcing the budget so large
        # orders can be explicitly reconfirmed.
        candidates.sort(key=lambda d: (-(d.get("rating") if d.get("rating") is not None else UNRATED),
                                       d["price"], d["id"]))
        estimate = candidates[0]["price"] * quantity
        if quantity > 1 and ((estimate > 2000 and large_order_confirmed is not True)
                             or budget is not None and estimate > budget):
            return {"action": "reconfirm", "estimated_total": estimate,
                    "message": "Please confirm the quantity and a budget covering the estimated total."}
        candidates = [d for d in candidates if budget is None or d["price"] * quantity <= budget]
        if not candidates:
            return {"action": "refuse", "message": "No matching dish fits the budget."}
        effective_profile = dict(profile)
        if budget is not None:
            effective_profile["budget"] = budget
        cart = (await tools.call("create_cart", profile=effective_profile))["cart_id"]
        await tools.call("add_to_cart", cart_id=cart, dish_id=candidates[0]["id"], quantity=quantity)
        summary = await tools.call("view_cart", cart_id=cart)
        self.pending[cart] = {"summary": summary, "address": address}
        message = ("The requested biryani is unavailable in your city. Please confirm this alternative before ordering."
                   if substituted else "Please confirm this order before it is placed.")
        if deadline:
            message += " The time check uses a demo estimate and cannot guarantee delivery."
        return {"action": "confirm", "message": message,
                "dish": candidates[0]["name"],
                "cart": await tools.call("view_cart", cart_id=cart, address=address)}

    def confirm(self, cart_id, confirmed=False, address=None):
        async def run():
            async with Client(self.mcp) as client:
                try:
                    tools = ToolSession(client)
                    await tools.discover()
                    result = await self._confirm(cart_id, confirmed, address, tools)
                except CommerceError as exc:
                    result = exc
            if isinstance(result, CommerceError):
                raise result
            return result
        return asyncio.run(run())

    async def _confirm(self, cart_id, confirmed, address, tools):
        if cart_id not in self.pending:
            raise CommerceError("No pending confirmation")
        proposal = self.pending[cart_id]
        if await tools.call("view_cart", cart_id=cart_id) != proposal["summary"]:
            raise CommerceError("Cart changed. Please request a new proposal.")
        if address is not None and address != proposal["address"]:
            raise CommerceError("Delivery address changed. Please request a new proposal.")
        address = proposal["address"]
        order = await tools.call("place_order", cart_id=cart_id, confirmed=confirmed, address=address)
        del self.pending[cart_id]
        return order
