"""Browser test of Member 2's part of the demo. Owner: Member 2.

Needs: pip install playwright && python -m playwright install chromium
Skipped automatically if Playwright is not installed.
"""
import re
import socket
import threading
import time

import pytest
import uvicorn

from backend.core.config import Settings
from backend.main import create_app

sync_api = pytest.importorskip("playwright.sync_api")


@pytest.fixture
def site(tmp_path, monkeypatch):
    """Run the real app on a free port."""
    monkeypatch.setenv("PAYPAUSE_DEMO_CONSOLE", "1")
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        port = probe.getsockname()[1]
    settings = Settings(db_path=tmp_path / "e2e.db", auth_secret="t" * 40)
    server = uvicorn.Server(uvicorn.Config(create_app(settings), port=port,
                                           log_level="warning"))
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    for _ in range(100):
        if server.started:
            break
        time.sleep(0.1)
    assert server.started
    yield f"http://127.0.0.1:{port}"
    server.should_exit = True
    thread.join(timeout=5)


@pytest.fixture
def page(site):
    with sync_api.sync_playwright() as p:
        browser = p.chromium.launch()
        tab = browser.new_page()
        errors = []
        tab.on("pageerror", lambda e: errors.append(str(e)))
        tab.goto(site)
        yield tab
        browser.close()
        assert not errors


def test_guardian_override_history_and_recovery(page):
    button = lambda name, **kw: page.get_by_role("button", name=name, **kw)
    page.fill("#auth-form [name=username]", "demo_user")
    page.fill("#auth-form [name=password]", "password123")
    page.click("#auth-form button[value=register]")

    # Add, verify and consent a trusted person.
    button("Trusted people").click()
    people = page.locator("#view-people")
    people.get_by_label("Name").fill("Asha")
    page.locator("#view-people > label").filter(has_text="Phone number").locator("input").fill("9000000000")
    button("Add person").click()
    sync_api.expect(people).to_contain_text("The code is")
    code = re.search(r"code is (\d{6})", people.inner_text()).group(1)
    people.get_by_label("6-digit code").fill(code)
    button("Verify").click()
    button("They have agreed").click()
    sync_api.expect(people).to_contain_text("Ready")
    sync_api.expect(people).to_contain_text("Consent recorded")

    # A red warning.
    button("Pay", exact=True).click()
    page.fill("#pay-form [name=payee_vpa]", "refund.helpdesk@okdemo")
    page.fill("#pay-form [name=amount]", "4999")
    page.select_option("#pay-form [name=txn_type]", "COLLECT")
    page.fill("#pay-form [name=message]", "Approve this request to receive your refund")
    button("Pause and check").click()
    slot = page.locator("#safety-slot")

    # Trusted Guardian.
    button("Ask a trusted person to check").click()
    button("Ask", exact=True).click()
    with page.context.expect_page() as opened:
        page.get_by_role("link", name="Open guardian page").click()
    opened.value.get_by_role("button", name="Talk to me").click()
    button("Check for an answer").click()
    sync_api.expect(slot).to_contain_text("They want to talk to you")

    # Override with two confirmations.
    button("Emergency override").click()
    submit = button("Record my request")
    sync_api.expect(submit).to_be_disabled()
    page.check("input[name=verified_recipient]")
    page.check("input[name=understood_risk]")
    submit.click()
    sync_api.expect(slot).to_contain_text("Request recorded")
    sync_api.expect(slot).not_to_contain_text("Payment completed")
    button("Send for authorization").click()
    button("Success").click()
    sync_api.expect(slot).to_contain_text("Payment completed (simulated)")

    # History, notification and recovery help.
    button("History").click()
    history = page.locator("#view-history")
    sync_api.expect(history).to_contain_text("re***@okdemo")
    sync_api.expect(history).not_to_contain_text("refund.helpdesk")
    button("Incident summary").click()
    sync_api.expect(history.locator("textarea")).to_have_value(re.compile("Transaction reference"))
    button("Demo: mark delivered").click()
    sync_api.expect(history).to_contain_text("Delivered")
    sync_api.expect(history.locator('a[href="tel:1930"]')).to_be_visible()
