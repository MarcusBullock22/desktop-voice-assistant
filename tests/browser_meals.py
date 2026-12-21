"""Exercise voice receipts against a disposable Daybook-compatible database."""

import os
import sqlite3
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
from unittest.mock import patch

from playwright.sync_api import sync_playwright
from werkzeug.serving import make_server

from mai.server import create_app


def run(page, url):
    page.set_default_timeout(5000)
    page.add_init_script(
        "window.spoken=[];window.speechSynthesis.speak=u=>window.spoken.push(u.text)"
    )
    page.goto(url)
    page.fill("#key", "test")
    page.click("#pair button")
    for description, amount, total in [
        ("Breakfast: two eggs, a slice of bacon and a coffee", 189, 189),
        ("Lunch: my sandwich", 510, 699),
    ]:
        page.fill("#meal", description)
        page.click("#estimate")
        page.locator("#portions").filter(has_text="kcal").wait_for()
        assert page.input_value("#kcal") == str(amount)
        page.click("#addFood")
        page.locator("#balance").filter(has_text=f"{total} kcal logged").wait_for()
        assert f"total is {total} calories" in page.evaluate("window.spoken.at(-1)")
    page.fill("#question", "How many calories do I have left?")
    page.click("#send")
    page.locator("#answer").filter(has_text="1,201 calories remaining").wait_for()
    page.fill("#question", "Navigate to my next meeting")
    page.click("#send")
    page.locator("#answer").filter(has_text="No meeting address").wait_for()
    page.fill("#question", "Add milk to my shopping list")
    page.click("#send")
    page.locator("#listItems button").filter(has_text="milk").click()
    page.locator("#listStatus").filter(has_text="empty").wait_for()
    page.fill("#question", "Log 250 ml of water")
    page.click("#send")
    page.locator("#moduleResult").filter(has_text="250 ml").wait_for()
    page.fill("#question", "I spent $12.50 at Target")
    page.click("#send")
    page.locator(
        "input[name=merchant],details[open] input[name=label]"
    ).first.wait_for()
    assert page.input_value("details[open] input[name=label]") == "Target"


def check(folder):
    path = Path(folder) / "db"
    db = sqlite3.connect(path)
    db.executescript("""
        CREATE TABLE daily_logs(day PRIMARY KEY,calories);
        CREATE TABLE milestones(day,note);
        CREATE TABLE additional_fields(day,field,value,PRIMARY KEY(day,field));
        CREATE TABLE settings(name,value);
        CREATE TABLE workouts(day,minutes);
        CREATE TABLE study_sessions(day,hours);
        CREATE TABLE goals(name PRIMARY KEY,value);
        INSERT INTO goals VALUES('Calories',1900);
        INSERT INTO settings VALUES('revision','initial');
    """)
    db.close()
    settings = {"foods": {"my sandwich": 510}, "memory_path": Path(folder) / "memory"}
    with (
        patch.dict(
            os.environ,
            TURSO_AUTH_TOKEN="test",
            TURSO_DATABASE_URL="libsql://test.turso.io",
            MAI_DAYBOOK_WRITE_TOKEN="test",
            OPENAI_API_KEY="",
        ),
        patch(
            "turso_serverless.connect",
            side_effect=lambda *a, **kw: sqlite3.connect(path, isolation_level=None),
        ),
    ):
        server = make_server(
            "127.0.0.1", 0, create_app(settings, "test"), threaded=True
        )
        Thread(target=server.serve_forever, daemon=True).start()
        try:
            with sync_playwright() as pw:
                browser = pw.chromium.launch(executable_path=os.getenv("CHROMIUM_PATH"))
                run(
                    browser.new_page(viewport={"width": 390, "height": 844}),
                    f"http://127.0.0.1:{server.server_port}",
                )
                browser.close()
        finally:
            server.shutdown()
    print("Daybook meal totals and local answers passed")


if __name__ == "__main__":
    with TemporaryDirectory() as temp:
        check(temp)
