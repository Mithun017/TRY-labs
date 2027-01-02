"""Test settings with synthetic, untested connections and real local calculations."""

import os
import tempfile
from pathlib import Path

from scripts.e2e import expect, service, sync_playwright
from try_labs.agents.transport import BINARY


def journey():
    dest = Path("test-results")
    dest.mkdir(exist_ok=True)
    with (
        tempfile.TemporaryDirectory() as tmp,
        sync_playwright() as pw,
        service(Path(tmp) / "api.sqlite") as url,
    ):
        b = pw.chromium.launch(channel="msedge" if os.name == "nt" else None)
        p = b.new_page(viewport={"width": 1440, "height": 900})
        errors = []
        p.on("pageerror", lambda e: errors.append(str(e)))
        p.set_default_timeout(18000)

        def shot(name, w, h):
            p.set_viewport_size({"width": w, "height": h})
            p.wait_for_timeout(700)
            p.screenshot(path=dest / f"links-{name}.png", animations="disabled")
            assert p.evaluate("document.documentElement.scrollWidth<=innerWidth"), name

        p.goto(url + "/settings")
        expect(p.locator("#service option")).to_have_count(6)
        shot("settings", 1440, 900)
        for i, k in enumerate(["grok", "gemini", "nvidia"]):
            p.select_option("#service", k)
            p.fill("#model-id", f"example-model-{i}")
            p.fill("#credential", f"synthetic-{i}")
            p.fill("#cap", "25")
            p.click("#save-key")
            expect(p.locator(".key-row")).to_have_count(i + 1)
            expect(p.locator("#credential")).to_have_value("")
        assert "synthetic-" not in p.evaluate(
            "JSON.stringify([localStorage,sessionStorage,document.body.innerHTML])"
        )
        p.locator('[data-action="first"]').last.click()
        expect(p.locator(".key-row").first).to_contain_text("NVIDIA")
        p.locator('[data-action="pause"]').first.click()
        expect(p.locator("#stats")).to_contain_text("2 / 3")
        p.evaluate("scrollTo(0,0)")
        shot("order", 1440, 900)
        shot("mobile", 390, 844)
        p.click("#workspace")
        expect(p.locator("#assist")).to_be_visible()
        p.fill("#question", "Solve x² - 5x + 6 = 0")
        p.once("dialog", lambda dialog: dialog.dismiss())
        p.click("#assist")
        expect(p.locator("#assist")).to_be_enabled()
        p.click("#home")
        p.click("#idea-0")
        p.click("#explore-submit")
        p.click("#run-plan")
        expect(p.locator(".reports")).to_contain_text("374.1508")
        p.click("#knowledge")
        expect(p.locator("#kg button")).to_have_count(4)
        p.locator("#kg button").last.click()
        expect(p.locator("#inspect-node")).to_contain_text("Open experiment")
        shot("lab", 390, 844)
        p.set_viewport_size({"width": 1440, "height": 900})
        if BINARY.exists():
            p.click("#team")
            p.locator('[data-act="example"]').first.click()
            p.click("#compile")
            expect(p.locator("#live")).to_contain_text("completed")
            p.click("#knowledge")
            expect(p.locator("#map-status")).to_contain_text("verified")
            p.locator("#kg button").last.click()
            expect(p.locator("#inspect-node")).to_contain_text("374150")
            p.click("#kg-fit")
            expect(p.locator("#kg-fit")).to_contain_text("%")
            shot("graph", 1440, 900)
            p.click("#kg-more")
            p.select_option("#map-source", "roster")
            p.fill("#find-node", "Chemistry")
            expect(p.locator("#inspect-node")).to_contain_text("Chemistry")
            p.select_option("#map-source", index=2)
            expect(p.locator("#map-status")).to_contain_text("verified")
            shot("tablet", 768, 1024)
        assert not errors, errors
        print("Connections and knowledge graph passed", b.version, "native", BINARY.exists())
        b.close()


if __name__ == "__main__":
    journey()
