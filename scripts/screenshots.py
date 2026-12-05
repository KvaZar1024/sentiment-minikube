import base64
import subprocess
from pathlib import Path
from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parents[1]
evidence = root / "evidence"
with sync_playwright() as playwright:
    browser = playwright.chromium.launch(channel="msedge")
    page = browser.new_page(viewport={"width": 1500, "height": 1050})
    targets = page.request.get("http://127.0.0.1:19092/api/v1/targets").json()
    active = [t for t in targets["data"]["activeTargets"] if "serviceMonitor/sentiment/" in t["scrapePool"]]
    if not active or not all(t["health"] == "up" for t in active):
        raise RuntimeError(f"Sentiment scrape is not healthy: {active}")
    (evidence / "prometheus-targets.txt").write_text(
        "\n".join(f"{t['scrapeUrl']} {t['health']}" for t in active), encoding="utf-8"
    )
    page.goto("http://127.0.0.1:19092/targets")
    page.get_by_text("serviceMonitor/sentiment/sentiment/0", exact=False).first.wait_for()
    page.get_by_text("serviceMonitor/sentiment/sentiment/0", exact=False).first.scroll_into_view_if_needed()
    page.screenshot(path=str(evidence / "prometheus.png"))

    cmd = ["kubectl", "--context", "sentiment-lab", "-n", "monitoring", "get", "secret",
           "prometheus-grafana", "-o", "jsonpath={.data.admin-password}"]
    password = base64.b64decode(subprocess.check_output(cmd)).decode()
    login = page.request.post("http://127.0.0.1:13002/login", data={"user":"admin", "password":password})
    if not login.ok:
        raise RuntimeError("Grafana authentication failed")
    page.goto("http://127.0.0.1:13002/d/sentiment/sentiment-api?from=now-7m&to=now&kiosk")
    page.get_by_text("95-й процентиль задержки", exact=True).wait_for(timeout=45000)
    page.wait_for_timeout(4500)
    page.screenshot(path=str(evidence / "grafana.png"), full_page=True)
    browser.close()
