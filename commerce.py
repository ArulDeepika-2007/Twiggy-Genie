"""In-memory Twiggy Commerce operations backed by the supplied dataset."""
import json
import math
from pathlib import Path
from uuid import uuid4
from location_service import nearby_restaurants

DATA = Path(__file__).resolve().parent / "dataset"
KNOWN_ALLERGENS = {"peanut", "dairy", "gluten", "soy", "tree_nut", "egg", "shellfish"}
UNRATED = -1


class CommerceError(ValueError):
    pass


def normalize_profile(profile):
    if not isinstance(profile, dict):
        raise CommerceError("Profile must be an object")
    result = dict(profile)
    diet = result.get("diet", "nonveg")
    if not isinstance(diet, str) or diet.strip().lower() not in ("veg", "jain", "nonveg", "egg"):
        raise CommerceError("Unknown diet")
    result["diet"] = diet.strip().lower()
    aliases = {"peanuts": "peanut", "milk": "dairy", "eggs": "egg",
               "tree nut": "tree_nut", "tree nuts": "tree_nut", "tree-nut": "tree_nut"}
    values = result.get("allergens", [])
    if not isinstance(values, list) or any(not isinstance(v, str) for v in values):
        raise CommerceError("Allergens must be a list of names")
    normalized = set()
    for value in values:
        key = value.strip().lower()
        key = aliases.get(key, key)
        if key not in KNOWN_ALLERGENS:
            raise CommerceError("Unknown allergen: " + value)
        normalized.add(key)
    result["allergens"] = sorted(normalized)
    if "city" in result and not isinstance(result["city"], str):
        raise CommerceError("City must be a string")
    budget = result.get("budget")
    if budget is not None and (type(budget) not in (int, float) or not math.isfinite(budget) or budget < 0):
        raise CommerceError("Budget must be a finite nonnegative number")
    return result


def delivery_eta(restaurant, dishes, address):
    """Estimate travel at 25 km/h using great-circle distance."""
    try:
        lat, lng = float(address["lat"]), float(address["lng"])
    except (KeyError, TypeError, ValueError) as exc:
        raise CommerceError("Address requires latitude and longitude") from exc
    if not (-90 <= lat <= 90 and -180 <= lng <= 180):
        raise CommerceError("Invalid coordinates")
    a, b = math.radians(restaurant["lat"]), math.radians(lat)
    dlat = b - a
    dlng = math.radians(lng - restaurant["lng"])
    h = math.sin(dlat / 2) ** 2 + math.cos(a) * math.cos(b) * math.sin(dlng / 2) ** 2
    km = 6371 * 2 * math.asin(min(1, math.sqrt(h)))
    travel = math.ceil(km / 25 * 60)
    prep = max((d["prep_minutes"] for d in dishes), default=0)
    return {"prep_minutes": prep, "travel_minutes": travel, "eta_minutes": prep + travel}


def verified_allergens(dish):
    """A list alone, including an empty list, does not establish completeness."""
    values = dish.get("allergens")
    return (dish.get("allergen_data_complete") is True
            and dish.get("allergen_data_verified") is True
            and isinstance(values, list)
            and all(isinstance(value, str) and value in KNOWN_ALLERGENS for value in values))


def allergen_exclusion_reason(dish, profile):
    if profile.get("allergens") and not verified_allergens(dish):
        return "Dish allergen information is unknown or unverified"
    return None


def allowed(dish, profile):
    profile = normalize_profile(profile)
    diet = profile.get("diet", "nonveg")
    if diet not in ("veg", "jain", "nonveg", "egg"):
        raise CommerceError("Unknown diet")
    if diet in ("veg", "jain") and dish["veg_type"] != "veg":
        return False
    if diet == "jain" and not dish["jain_friendly"]:
        return False
    if diet == "egg" and dish["veg_type"] not in ("veg", "egg"):
        return False
    if allergen_exclusion_reason(dish, profile):
        return False
    return not set(dish.get("allergens", [])).intersection(profile["allergens"]) if profile["allergens"] else True


class Commerce:
    def __init__(self):
        self.restaurants = {r["id"]: r for r in json.loads((DATA / "restaurants.json").read_text(encoding="utf-8-sig"))}
        self.dishes = {d["id"]: d for d in json.loads((DATA / "dishes.json").read_text(encoding="utf-8-sig"))}
        self.carts = {}
        self.orders = {}

    def search_restaurants(self, city=None, cuisine=None):
        return [r for r in self.restaurants.values()
                if (city is None or r["city"].lower() == city.lower())
                and (cuisine is None or r["cuisine"].lower() == cuisine.lower())]

    def nearby(self, lat, lng, city=None):
        if city is not None and not isinstance(city, str):
            raise CommerceError("City must be a string")
        return nearby_restaurants(self.restaurants.values(), lat, lng, city)

    def get_menu(self, restaurant_id):
        if restaurant_id not in self.restaurants:
            raise CommerceError("Restaurant not found")
        return [d for d in self.dishes.values() if d["restaurant_id"] == restaurant_id]

    def create_cart(self, profile):
        cart_id = uuid4().hex
        self.carts[cart_id] = {"id": cart_id, "profile": normalize_profile(profile), "items": {}, "ordered": False}
        return cart_id

    def _cart(self, cart_id):
        if cart_id not in self.carts:
            raise CommerceError("Cart not found")
        cart = self.carts[cart_id]
        if cart["ordered"]:
            raise CommerceError("Cart already ordered")
        return cart

    def add_to_cart(self, cart_id, dish_id, quantity=1):
        cart = self._cart(cart_id)
        if type(quantity) is not int or quantity < 1:
            raise CommerceError("Quantity must be a positive integer")
        dish = self.dishes.get(dish_id)
        if not dish:
            raise CommerceError("Dish not found")
        restaurant = self.restaurants[dish["restaurant_id"]]
        if not restaurant["is_open"]:
            raise CommerceError("Restaurant is closed")
        city = cart["profile"].get("city")
        if city and city.casefold() != restaurant["city"].casefold():
            raise CommerceError("Restaurant is outside the requested city")
        if cart["items"] and self.dishes[next(iter(cart["items"]))]["restaurant_id"] != restaurant["id"]:
            raise CommerceError("Use one restaurant per cart")
        if not allowed(dish, cart["profile"]):
            raise CommerceError(allergen_exclusion_reason(dish, cart["profile"])
                                or "Dish conflicts with dietary or allergen constraints")
        cart["items"][dish_id] = cart["items"].get(dish_id, 0) + quantity
        return self.summary(cart_id)

    def remove_from_cart(self, cart_id, dish_id):
        cart = self._cart(cart_id)
        if dish_id not in cart["items"]:
            raise CommerceError("Dish not in cart")
        del cart["items"][dish_id]
        return self.summary(cart_id)

    def summary(self, cart_id, address=None):
        cart = self._cart(cart_id)
        items = [{"dish_id": k, "quantity": v, "price": self.dishes[k]["price"]}
                 for k, v in cart["items"].items()]
        total = sum(i["price"] * i["quantity"] for i in items)
        result = {"cart_id": cart_id, "items": items, "total": total}
        if address is not None and items:
            dishes = [self.dishes[i["dish_id"]] for i in items]
            result.update(delivery_eta(self.restaurants[dishes[0]["restaurant_id"]], dishes, address))
            result["estimate_basis"] = "demo_seed_coordinates_and_assumed_speed"
        return result

    def place_order(self, cart_id, *, confirmed=False, address=None):
        cart = self._cart(cart_id)
        if confirmed is not True:
            raise CommerceError("Explicit confirmation required")
        summary = self.summary(cart_id, address)
        if not summary["items"]:
            raise CommerceError("Cart is empty")
        for item in summary["items"]:
            dish = self.dishes[item["dish_id"]]
            reason = allergen_exclusion_reason(dish, cart["profile"])
            if reason:
                raise CommerceError(reason)
            if not self.restaurants[dish["restaurant_id"]]["is_open"] or not allowed(dish, cart["profile"]):
                raise CommerceError("Cart no longer meets order constraints")
        budget = cart["profile"].get("budget")
        if budget is not None and summary["total"] > budget:
            raise CommerceError("Cart exceeds budget")
        order_id = uuid4().hex
        order = {"order_id": order_id, **summary, "status": "placed"}
        self.orders[order_id] = order
        cart["ordered"] = True
        return order
