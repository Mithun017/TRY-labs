"""Home to Workspace without URL leaks or premature saves."""

import os
import tempfile
from pathlib import Path

from scripts.e2e import expect, service, sync_playwright


def journey():
    dest = Path("test-results")
    dest.mkdir(exist_ok=True)
    with (
        tempfile.TemporaryDirectory() as tmp,
        sync_playwright() as pw,
        service(Path(tmp) / "home.sqlite") as url,
    ):
        b = pw.chromium.launch(channel="msedge" if os.name == "nt" else None)
        p = b.new_page()
        p.set_default_timeout(30000)
        errors = []
        p.on("pageerror", lambda e: errors.append(str(e)))
        p.goto(url)
        expect(p.locator("#home")).to_have_class("active")
        expect(p.locator("#workspace")).to_have_attribute("href", "/workspace")

        def shot(name, width, height):
            p.set_viewport_size({"width": width, "height": height})
            p.wait_for_timeout(760)
            p.screenshot(
                path=dest / f"entry-{name}.png", full_page=name != "outline", animations="disabled"
            )
            assert p.evaluate("document.documentElement.scrollWidth<=innerWidth"), name
            if name != "outline":
                expect(p.locator("#explore-submit")).to_be_in_viewport()
                assert p.evaluate(
                    "document.querySelector('.front-content').nextElementSibling.contains(document.querySelector('#question'))"
                )

        shot("home", 1440, 900)
        shot("phone", 390, 844)
        p.click("#theme")
        expect(p.locator("html")).to_have_attribute("data-theme", "light")
        shot("tablet", 768, 1024)
        p.click("#idea-0")
        q = p.input_value("#question")
        p.press("#question", "Enter")
        expect(p).to_have_url(url + "/workspace")
        expect(p.locator("#question")).to_have_value(q)
        expect(p.locator("#handoff")).to_contain_text("Ideal gas chamber")
        assert not p.evaluate(
            "sessionStorage.getItem('trylabs.explore') || localStorage.getItem('try_labs.draft')"
        )
        shot("outline", 1440, 900)
        p.click("#run-plan")
        expect(p.locator(".reports")).to_contain_text("374.1508")
        p.click("#home")
        p.emulate_media(reduced_motion="reduce")
        p.fill("#question", "Solve x² - 5x + 6 = 0")
        p.click("#explore-submit")
        expect(p.locator("#view-plan")).to_be_visible()
        p.click("#view-plan")
        expect(p).to_have_url(url + "/canvas")
        expect(p.locator(".block")).to_have_count(1)
        p.click("#home")
        p.click("#idea-1")
        p.click("#explore-submit")
        expect(p.locator("#view-plan")).to_have_text("Review inputs")
        p.set_input_files(
            "#files",
            {"name": "data.csv", "mimeType": "text/csv", "buffer": b"x,y\n0,1"},
        )
        expect(p.locator("#handoff")).to_be_hidden()
        p.click("#home")
        p.fill("#question", "Solve x² - 5x + 6 = 0")
        p.click("#workspace-files")
        expect(p.locator("#view-plan")).to_be_visible()
        p.fill("#question", "A different problem")
        expect(p.locator("#handoff")).to_be_hidden()
        p.click("#home")
        p.fill("#question", "unregistered topic")
        p.click("#explore-submit")
        expect(p.locator("#handoff")).to_contain_text("Unsupported")
        expect(p.locator("#question")).to_have_value("unregistered topic")
        p.reload()
        expect(p.locator("#example0")).to_be_visible()
        expect(p.locator("#question")).to_have_value("A different problem")
        expect(p.locator("#handoff")).to_be_hidden()
        assert not errors, errors
        print("Home and Workspace passed", b.version)
        b.close()


if __name__ == "__main__":
    journey()
