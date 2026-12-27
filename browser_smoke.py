"""Optional real-browser smoke test. Install Playwright separately to run it."""
import argparse
import os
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
