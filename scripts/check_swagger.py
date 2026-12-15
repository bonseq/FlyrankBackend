"""Real Swagger check. Requires playwright and Chromium (development only)."""
import json
import os
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]


with sync_playwright() as p:
    # PLAYWRIGHT_EXECUTABLE lets you reuse a Chromium that is already installed.
    browser = p.chromium.launch(headless=True, args=["--no-sandbox"],
                                executable_path=os.environ.get("PLAYWRIGHT_EXECUTABLE"))
    page = browser.new_page(viewport={"width": 1440, "height": 1100})
    page.goto("http://127.0.0.1:8000/docs")
    page.locator(".opblock").first.wait_for()

    def execute(method, path, body=None, task_id=None):
        block = page.locator(f".opblock-{method}").filter(
            has=page.locator(f'.opblock-summary-path[data-path="{path}"]')
        )
        block.locator(".opblock-summary").click()
        block.get_by_role("button", name="Try it out").click()
        if task_id is not None:
            block.locator('input[placeholder="task_id"]').fill(str(task_id))
        if body is not None:
            block.locator("textarea").fill(json.dumps(body))
        with page.expect_response(lambda r: r.request.method == method.upper()
                                  and "/tasks" in r.url) as event:
            block.get_by_role("button", name="Execute", exact=True).click()
        response = event.value
        print(method.upper(), path, response.status)
        return response, block

    created, post_block = execute("post", "/tasks", {"title": "Task from Swagger"})
    assert created.status == 201
    task_id = created.json()["id"]
    listed, _ = execute("get", "/tasks")
    assert any(t["id"] == task_id for t in listed.json())
    updated, _ = execute("put", "/tasks/{task_id}", {"done": True}, task_id)
    assert updated.status == 200 and updated.json()["done"] is True
    deleted, _ = execute("delete", "/tasks/{task_id}", task_id=task_id)
    assert deleted.status == 204 and deleted.body() == b""

    # Show every endpoint and a real POST response in the screenshot.
    while page.locator(".opblock.is-open").count():
        page.locator(".opblock.is-open .opblock-summary").first.click()
    post_block.locator(".opblock-summary").click()
    post_block.locator(".live-responses-table").wait_for()
    (ROOT / "docs").mkdir(exist_ok=True)
    output = ROOT / os.environ.get("SWAGGER_SCREENSHOT", "docs/swagger.png")
    output.parent.mkdir(parents=True, exist_ok=True)
    page.screenshot(path=str(output), full_page=True)
    browser.close()
