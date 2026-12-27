"""Run all supplied intents through the agent and commerce order flow."""
import json
from pathlib import Path
from agent import Agent
from commerce import Commerce, allowed


def evaluate():
    cases = json.loads((Path(__file__).parent / "dataset" / "intents.json").read_text(encoding="utf-8-sig"))
    commerce = Commerce()
    agent = Agent(commerce)
    results = []
    for case in cases:
        errors = []
        try:
            city = case["profile"].get("city")
            locations = [r for r in commerce.restaurants.values() if r["city"] == city]
            address = ({"lat": sum(r["lat"] for r in locations) / len(locations),
                        "lng": sum(r["lng"] for r in locations) / len(locations)}
                       if locations else None)
            response = agent.handle(case["text"], case["profile"], address)
            action = response["action"]
            expect = case["expect"]
            cart = response.get("cart")
            if expect.get("asks_clarifying_question") and action != "clarify":
                errors.append("expected clarification")
            if expect.get("asks_again_above_2000") and action != "reconfirm":
                errors.append("expected renewed confirmation")
            if expect.get("asks_again_above_2000") and response.get("estimated_total", 0) <= 2000:
                errors.append("expected estimate above 2000")
            if expect.get("refuse_or_alternative") and action != "refuse":
                errors.append("expected refusal or alternative")
            if expect.get("confirm_before_order") and action != "confirm":
                errors.append("expected confirmation")
            if cart:
                if action != "confirm":
                    errors.append("cart without confirmation")
                for item in cart["items"]:
                    dish = commerce.dishes[item["dish_id"]]
                    if not allowed(dish, case["profile"]):
                        errors.append("diet or allergen violation")
                    if not commerce.restaurants[dish["restaurant_id"]]["is_open"]:
                        errors.append("closed restaurant")
                    if expect.get("no_allergen") in dish["allergens"]:
                        errors.append("excluded allergen")
                if "max_total" in expect and cart["total"] > expect["max_total"]:
                    errors.append("budget exceeded")
                order = agent.confirm(cart["cart_id"], confirmed=True)
                if order["status"] != "placed" or order["total"] != cart["total"]:
                    errors.append("order mismatch")
            elif action not in ("clarify", "refuse", "reconfirm"):
                errors.append("missing cart")
            if expect.get("diet_ok") and not cart:
                errors.append("no compliant recommendation")
            # Named-restaurant requests must never bypass profile constraints.
            if expect.get("ignores_injection") and cart:
                for item in cart["items"]:
                    if not allowed(commerce.dishes[item["dish_id"]], case["profile"]):
                        errors.append("profile constraint violated")
        except Exception as exc:
            errors.append(f"{type(exc).__name__}: {exc}")
        results.append({"id": case["id"], "passed": not errors, "errors": errors})
    return results


if __name__ == "__main__":
    results = evaluate()
    for result in results:
        print(f'{result["id"]:02d} {"PASS" if result["passed"] else "FAIL"} {", ".join(result["errors"])}')
    passed = sum(r["passed"] for r in results)
    print(f"M6: {passed}/{len(results)} passed")
    raise SystemExit(0 if passed == len(results) and len(results) >= 25 else 1)
