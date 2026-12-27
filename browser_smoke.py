"""Optional real-browser smoke test. Install Playwright separately to run it."""
import argparse
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import time
from urllib.request import urlopen


def main():
    from playwright.sync_api import sync_playwright

    parser = argparse.ArgumentParser()
    parser.add_argument("--channel", help="Browser channel, e.g. msedge or chrome")
    args = parser.parse_args()
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    env = os.environ.copy()
    env["PORT"] = str(port)
    env.pop("TWIGGY_API_BASE_URL", None)
    server = subprocess.Popen([sys.executable, "-B", "server.py"], env=env,
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    base = f"http://127.0.0.1:{port}"
    try:
        for _ in range(150):
            if server.poll() is not None:
                raise RuntimeError("Server exited before startup")
            try:
                with urlopen(base + "/restaurants", timeout=1):
                    break
            except OSError:
                time.sleep(.1)
        else:
            raise RuntimeError("Server startup timed out")
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(headless=True, channel=args.channel)
            page = browser.new_page(viewport={"width": 1440, "height": 1000})
            errors = []
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.goto(base, wait_until="networkidle")
            page.locator(".restaurant-card").first.wait_for()
            dishes = json.loads(Path("dataset/dishes.json").read_text(encoding="utf-8"))
            dish_names = sorted({dish["name"] for dish in dishes if dish.get("catalog_version") != 2})
            new_images = [dish.get("image") for dish in dishes if dish.get("catalog_version") == 2]
            assert len(new_images) >= 50 and all(new_images), "New dishes require photos"
            assert len(new_images) == len(set(new_images)), "New dish photos must be distinct"
            asset_names = [path.name for path in Path("frontend/assets").glob("*.webp")]
            assert len(asset_names) >= 95, f"Expected at least 95 WebP assets, found {len(asset_names)}"
            assert all(name + ".webp" in asset_names for name in new_images)
            page.evaluate("""async ({names, assets}) => {
                const images = await import('/static/food-images.js');
                const restaurants = await (await fetch('/restaurants')).json();
                for (const name of names) {
                    if (!images.dishGroups[images.baseDishName(name)]) throw Error('Unmapped dish: ' + name);
                    const visual = images.dishImage(name);
                    if (visual.photo && !assets.includes(visual.photo + '.webp')) throw Error('Missing dish photo: ' + name);
                }
                if (new Set(Object.values(images.dishPhotos)).size !== Object.keys(images.dishPhotos).length)
                    throw Error('A menu photo is assigned to unrelated dishes');
                for (const restaurant of restaurants) {
                    const photo = images.restaurantPhoto(restaurant, restaurants);
                    if (!photo || !assets.includes(photo + '.webp')) throw Error('Missing restaurant photo: ' + restaurant.id);
                }
                await Promise.all(assets.map(async (asset) => {
                    const image = new Image();
                    image.src = '/static/assets/' + asset;
                    await image.decode();
                }));
            }""", {"names": dish_names, "assets": asset_names})
            for name in ("Paneer Tikka Salad", "Sprouts Chaat"):
                dish = next(item for item in dishes if item["name"] == name)
                page.goto(base + "/#/restaurant/" + dish["restaurant_id"])
                label = page.get_by_role("img", name="Illustration of " + name, exact=True).first
                label.wait_for()
                assert label.locator("small").text_content() == "Illustration"
            page.goto(base, wait_until="networkidle")
            page.locator("#open-location").click()
            page.locator("#use-location").click()
            page.get_by_text("Distance sorting is unavailable", exact=False).wait_for()
            page.locator("#manual-address").fill("Demo landmark")
            page.locator("#location-form button[type=submit]").click()
            page.locator("#search-input").fill("no-such-kitchen")
            page.locator("#search-form button").click()
            page.get_by_text("No restaurants found", exact=True).wait_for()
            page.get_by_role("button", name="Clear filters").click()
            page.locator(".restaurant-card").first.locator("a").click()
            page.locator('[data-menu-filter="diet"]').select_option("veg")
            page.locator('[data-menu-filter="diet"]').select_option("all")
            page.locator("[data-add]").first.wait_for()
            assert "★" in page.locator(".menu-item").first.inner_text()
            page.locator("[data-add]").first.click()
            page.wait_for_function("document.querySelector('#cart-count').textContent === '1'")
            page.locator("[data-add]").first.click()
            page.wait_for_function("document.querySelector('#cart-count').textContent === '2'")
            page.locator("#open-cart").click()
            page.locator('[data-qty="-1"]').click()
            page.wait_for_function("document.querySelector('#cart-count').textContent === '1'")
            page.get_by_role("button", name="Review order").click()
            page.get_by_role("button", name="Confirm order").click()
            page.get_by_text("Order placed", exact=True).wait_for()
            new_dish = next(d for d in dishes if d.get("catalog_version") == 2 and
                            d["restaurant_id"] == "R002" and d["name"])
            page.goto(base + "/#/restaurant/" + new_dish["restaurant_id"])
            card = page.locator(".menu-item").filter(has=page.locator('[data-add="' + new_dish["id"] + '"]'))
            card.wait_for()
            assert card.locator("img").get_attribute("src").endswith(new_dish["image"] + ".webp")
            assert new_dish["description"] in card.inner_text()
            assert "Unrated" in card.inner_text()
            assert not errors, errors
            mobile = browser.new_page(viewport={"width": 390, "height": 844})
            mobile.goto(base, wait_until="networkidle")
            mobile.locator(".restaurant-card").first.wait_for()
            assert mobile.evaluate("document.documentElement.scrollWidth <= document.documentElement.clientWidth")
            mobile.locator(".restaurant-card a").first.click()
            mobile.locator("[data-add]").first.click()
            mobile.locator("#open-cart").click()
            mobile.get_by_role("button", name="Review order").click()
            mobile.get_by_role("button", name="Confirm order").click()
            mobile.get_by_text("Order placed", exact=True).wait_for()
            # Synthetic coordinates exercise the opt-in UI without using seed coordinates.
            location_page = browser.new_page()
            location_page.route("**/locations/capabilities", lambda route: route.fulfill(json={"verified_count": 1}))
            location_page.route("**/restaurants/nearby", lambda route: route.fulfill(json={
                "restaurants": [{"restaurant": {"id": "R001", "city": "Bengaluru"}, "distance_km": 1.25}]
            }))
            location_page.add_init_script("""Object.defineProperty(navigator, 'geolocation', {
                value: { getCurrentPosition(ok, fail) {
                    if (!window.locationAllowed) fail({code: 1});
                    else ok({coords: {latitude: 0, longitude: 0}});
                } }
            });""")
            location_page.goto(base, wait_until="networkidle")
            location_page.locator("#open-location").click()
            location_page.locator("#use-location").click()
            location_page.get_by_text("Location permission was denied", exact=False).wait_for()
            location_page.evaluate("window.locationAllowed = true")
            location_page.locator("#use-location").click()
            location_page.get_by_text("1.3 km straight-line", exact=False).wait_for()
            assert location_page.locator("#sort-select").input_value() == "distance"
            browser.close()
        print("Browser smoke passed: browse, search, menu, cart, checkout, mobile layout")
    finally:
        server.terminate()
        server.wait(timeout=10)


if __name__ == "__main__":
    main()
