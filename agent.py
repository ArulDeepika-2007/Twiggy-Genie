"""Deterministic, local intent handling for the supplied commerce data."""
import re
from commerce import Commerce, CommerceError, allowed, delivery_eta, normalize_profile


class Agent:
    def __init__(self, commerce: Commerce):
        self.commerce = commerce
        self.pending = {}

    def handle(self, text, profile, address=None, *, large_order_confirmed=False):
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
        restaurants = [r for r in self.commerce.restaurants.values()
                       if r["city"].lower() == city and r["is_open"]]
        if not restaurants:
            return {"action": "clarify", "message": "Which supported city are you in?"}
        if "order from" in query:
            named = [r for r in restaurants if r["name"].lower() in query]
            if not named:
                return {"action": "clarify", "message": "I cannot find that restaurant in your city. Which restaurant would you like?"}
            restaurants = named
        if not re.search(r"\b(food|meal|lunch|dinner|spicy|jain|vegetarian|chicken|paneer|biryani|dessert|prawn|crab|egg|chinese|order from)\b", query):
            return {"action": "clarify", "message": "What dish or type of food would you like?"}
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
            return {"action": "clarify", "message": "Please share delivery coordinates so I can check the requested arrival time."}
        keywords = [word for word in ("chicken", "paneer", "biryani", "dessert", "jain", "spicy")
                    if word in query]
        candidates = []
        desserts = ("jamun", "rasmalai", "brownie", "custard", "kheer", "chikki", "ice cream", "halwa")
        for dish in self.commerce.dishes.values():
            if dish["restaurant_id"] not in ids or not allowed(dish, profile):
                continue
            restaurant = self.commerce.restaurants[dish["restaurant_id"]]
            if "chinese" in requested and restaurant["cuisine"].lower() != "chinese":
                continue
            if any(word in requested and word not in dish["name"].lower() for word in ("prawn", "crab")):
                continue
            if re.search(r"\beggs?\b", requested) and dish["veg_type"] != "egg":
                continue
            if deadline:
                restaurant = self.commerce.restaurants[dish["restaurant_id"]]
                if delivery_eta(restaurant, [dish], address)["eta_minutes"] > int(deadline.group(1)):
                    continue
            name = dish["name"].lower()
            if "chicken" in keywords and "chicken" not in name:
                continue
            if "paneer" in keywords and "paneer" not in name:
                continue
            if "biryani" in keywords and "biryani" not in name:
                continue
            if "dessert" in keywords and not any(x in name for x in desserts):
                continue
            if "spicy" in keywords and dish["spice_level"] < 4:
                continue
            candidates.append(dish)
        substituted = False
        if not candidates and "biryani" in keywords and ("chicken" in keywords or "paneer" in keywords):
            protein = "chicken" if "chicken" in keywords else "paneer"
            candidates = [d for d in self.commerce.dishes.values()
                          if d["restaurant_id"] in ids and protein in d["name"].lower()
                          and allowed(d, profile)
                          and (not deadline or delivery_eta(self.commerce.restaurants[d["restaurant_id"]],
                               [d], address)["eta_minutes"] <= int(deadline.group(1)))]
            substituted = bool(candidates)
        if not candidates:
            return {"action": "refuse", "message": "No matching dish meets your dietary and allergen constraints."}
        # Evaluate the requested quantity before enforcing the budget so large
        # orders can be explicitly reconfirmed.
        candidates.sort(key=lambda d: (-d["rating"], d["price"], d["id"]))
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
        cart = self.commerce.create_cart(effective_profile)
        self.commerce.add_to_cart(cart, candidates[0]["id"], quantity)
        self.pending[cart] = {"summary": self.commerce.summary(cart), "address": address}
        message = ("The requested biryani is unavailable in your city. Please confirm this alternative before ordering."
                   if substituted else "Please confirm this order before it is placed.")
        return {"action": "confirm", "message": message,
                "dish": candidates[0]["name"], "cart": self.commerce.summary(cart, address)}

    def confirm(self, cart_id, confirmed=False, address=None):
        if cart_id not in self.pending:
            raise CommerceError("No pending confirmation")
        proposal = self.pending[cart_id]
        if self.commerce.summary(cart_id) != proposal["summary"]:
            raise CommerceError("Cart changed. Please request a new proposal.")
        if address is not None and address != proposal["address"]:
            raise CommerceError("Delivery address changed. Please request a new proposal.")
        address = proposal["address"]
        order = self.commerce.place_order(cart_id, confirmed=confirmed, address=address)
        del self.pending[cart_id]
        return order
