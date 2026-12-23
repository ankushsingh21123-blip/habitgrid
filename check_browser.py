"""Optional Playwright + Chrome check using a private temporary SQLite store."""
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread

from playwright.sync_api import expect, sync_playwright
from werkzeug.serving import make_server

from app import create_app


def check(browser, url, width):
    page = browser.new_page(viewport={"width": width, "height": 800})
    page.set_default_timeout(4000)
    page.goto(url)
    name = "A&B <" + "x" * 35
    page.locator("#name").fill(name)
    page.locator("#name").press("Enter")
    expect(page.locator(".cell")).to_have_count(14)
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    expect(page.locator("#list")).to_contain_text(name)
    page.get_by_role("button", name="Check in " + name).press("Enter")
    expect(page.locator(".cell.on")).to_have_count(1)
    page.reload()
    expect(page.locator(".cell.on")).to_have_count(1)
    page.get_by_role("button", name="Delete " + name).press("Enter")
    expect(page.locator("#list")).to_contain_text("No habits yet.")
    page.close()
    print(width, "passed")


if __name__ == "__main__":
    with TemporaryDirectory() as folder, sync_playwright() as pw:
        app = create_app(str(Path(folder) / "demo.db"))
        with make_server("127.0.0.1", 0, app) as server:
            thread = Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                browser = pw.chromium.launch(channel="chrome")
                for width in (320, 390, 1280):
                    check(browser, f"http://127.0.0.1:{server.server_port}/", width)
                browser.close()
            finally:
                server.shutdown()
                thread.join()
