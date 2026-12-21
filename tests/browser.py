"""Run with python -m tests.browser and locally installed Playwright Chromium."""

import os
from datetime import timedelta
from threading import Thread
from unittest.mock import patch

from playwright.sync_api import sync_playwright
from werkzeug.serving import make_server

from mai.server import create_app


def fixture(sources, now):
    event = {
        "start": (now.replace(hour=23, minute=59, second=59)).isoformat(),
        "end": (now + timedelta(days=1)).isoformat(),
        "title": "Planning session",
        "location": "123 Main & First",
        "calendar": "Work",
        "allDay": False,
    }
    return {"events": [event], "failed": [], "configured": True}


def smoke(page):
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.set_default_timeout(5000)
    page.add_init_script("""
      window.spoken=[];
      window.SpeechRecognition=class {
        abort(){}
        start(){const item=[{transcript:window.simulated}];item.isFinal=true;this.onresult({resultIndex:0,results:[item]});}
      };
      window.speechSynthesis.speak=line=>window.spoken.push(line.text);
    """)
    page.goto(url)
    page.fill("#key", "test")
    page.click("#pair button")
    page.click("#route")
    for provider, host in [
        ("Google Maps", "google.com"),
        ("Apple Maps", "apple.com"),
        ("Waze", "waze.com"),
    ]:
        page.select_option("#provider", label=provider)
        assert host in page.get_attribute("#go", "href")
    for prompt in ["Read my briefing", "Navigate to London", "Hello"]:
        page.evaluate("p=>window.simulated=p", prompt)
        page.click("#mic")
        if prompt == "Read my briefing":
            page.locator("#answer").filter(has_text="Planning session").wait_for()
        if prompt == "Hello":
            page.get_by_text("Mock response", exact=True).wait_for()
    assert page.evaluate("window.spoken.at(-1)") == "Mock response"
    assert page.input_value("#destination") == "London"
    page.uncheck("#audio")
    page.fill("#question", "Read my briefing")
    page.click("#send")
    assert page.evaluate("window.spoken.length") == 3
    page.click("#speak")
    assert page.evaluate("window.spoken.length") == 4
    page.fill("#question", "Hello")
    page.click("#send")
    page.get_by_text("Please wait a few seconds", exact=False).wait_for()
    page.fill("#question", "Read my briefing")
    page.click("#send")
    page.wait_for_selector("#speak")
    page.locator("#answer").filter(has_text="Planning session").wait_for()
    assert "Planning session" in page.inner_text("#answer")
    page.get_by_text("Draft a text", exact=True).click()
    page.fill("#phone", "+1 555 010 1000")
    assert page.get_attribute("#sms", "href") == "sms:+15550101000"
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    page.evaluate("window.simulated='Hey Mai, navigate to Boston'")
    page.click("#wake")
    assert page.input_value("#destination") == "Boston"
    assert not page.is_checked("#wake")
    page.get_by_text("Voice and personality", exact=True).click()
    page.select_option("#rate", "1.2")
    page.select_option("#tone", "witty")
    page.click("#preview")
    assert page.evaluate("localStorage.getItem('tone')") == "witty"
    assert "Mai" in page.evaluate("window.spoken.at(-1)")
    page.evaluate(
        "window.simulated='For breakfast I had 2 eggs and a slice of bacon and a coffee'"
    )
    page.click("#mic")
    page.get_by_text("About 189 calories.", exact=False).first.wait_for()
    assert page.input_value("#kcal") == "189"
    assert page.is_disabled("#addFood")
    page.check("#audio")
    page.check("#follow")
    page.evaluate("""() => {
        window.simulated="Stop listening";
        speechSynthesis.speak=line=>{window.spoken.push(line.text);line.onend?.()};
    }""")
    page.fill("#question", "What's my day looking like?")
    page.click("#send")
    page.locator("#follow:not(:checked)").wait_for()
    assert "Planning session" in page.evaluate("window.spoken.at(-1)")
    page.click("#lock")
    page.wait_for_selector("#pair")
    assert not errors, errors


if __name__ == "__main__":
    with (
        patch.dict(
            os.environ, {"OPENAI_API_KEY": "test", "MAI_DAYBOOK_WRITE_TOKEN": ""}
        ),
        patch("mai.server.answer", return_value="Mock response"),
        patch("mai.server.agenda.agenda", fixture),
        patch("mai.server.daybook.read", return_value={"status": "disconnected"}),
    ):
        server = make_server("127.0.0.1", 0, create_app({}, "test"), threaded=True)
        url = f"http://127.0.0.1:{server.server_port}"
        Thread(target=server.serve_forever, daemon=True).start()
        try:
            with sync_playwright() as pw:
                browser = pw.chromium.launch(executable_path=os.getenv("CHROMIUM_PATH"))
                for width in [390, 1366]:
                    if width > 390:
                        import time

                        time.sleep(5)
                    page = browser.new_page(viewport={"width": width, "height": 844})
                    smoke(page)
                    page.close()
                    print(width, "passed")
                browser.close()
        finally:
            server.shutdown()
