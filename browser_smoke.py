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
            dish_names = sorted({dish["name"] for dish in dishes})
            asset_names = [path.name for path in Path("frontend/assets").glob("*.webp")]
            assert len(asset_names) == 45, f"Expected 45 WebP assets, found {len(asset_names)}"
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
            page.locator("#search-input").fill("no-such-kitchen")
            page.locator("#search-form button").click()
            page.get_by_text("No restaurants found", exact=True).wait_for()
            page.get_by_role("button", name="Clear filters").click()
            page.locator(".restaurant-card").first.locator("a").click()
            page.locator("[data-add]").first.wait_for()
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
            assert not errors, errors
            mobile = browser.new_page(viewport={"width": 390, "height": 844})
            mobile.goto(base, wait_until="networkidle")
            mobile.locator(".restaurant-card").first.wait_for()
            assert mobile.evaluate("document.documentElement.scrollWidth <= document.documentElement.clientWidth")
            browser.close()
        print("Browser smoke passed: browse, search, menu, cart, checkout, mobile layout")
    finally:
        server.terminate()
        server.wait(timeout=10)


if __name__ == "__main__":
    main()
