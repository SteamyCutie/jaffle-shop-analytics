"""Verify the saved queries, then capture the actual Metabase and dbt docs UIs."""

from pathlib import Path

from playwright.sync_api import sync_playwright
from metabase.provision import BASE, provision

out = Path("docs/screenshots")
out.mkdir(parents=True, exist_ok=True)
dash, session, api = provision()
cards = api("GET", f"dashboard/{dash}")["dashcards"]
assert len(cards) == 4
for card in cards:
    result = api("POST", f"card/{card['card_id']}/query", {"parameters": []})
    assert result["status"] == "completed" and result["data"]["rows"], card["card"][
        "name"
    ]

with sync_playwright() as pw:
    browser = pw.chromium.launch(channel="chrome", args=["--no-sandbox"])
    page = browser.new_page(viewport={"width": 1600, "height": 1100})
    page.context.add_cookies(
        [{"name": "metabase.SESSION", "value": session, "url": BASE}]
    )
    page.goto(f"{BASE}/dashboard/{dash}#fullscreen")
    page.wait_for_function(
        """() => [...document.querySelectorAll('[data-testid="dashcard"]')].filter(
        c => [...c.querySelectorAll('canvas,svg')].some(el => el.getBoundingClientRect().width > 120)
        ).length === 4""",
        timeout=90000,
    )
    page.wait_for_timeout(1200)
    page.screenshot(path=str(out / "dashboard.png"))
    page.goto("http://localhost:8080/#!/model/model.shop_analytics.daily_shop_metrics")
    page.locator('[ng-click="onLauncherClick()"]').click(timeout=60000)
    expand = page.locator('[ng-click="showExpanded()"]')
    if expand.is_visible():
        expand.click()
    page.locator("#cy canvas").first.wait_for(state="visible", timeout=60000)
    page.wait_for_timeout(1800)
    page.screenshot(path=str(out / "lineage.png"))
    browser.close()
