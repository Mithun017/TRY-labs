"""Real Team browser journeys against an isolated SQLite workspace."""

import json
import os
import tempfile
import time
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from scripts.e2e import expect, service, sync_playwright
from try_labs.agents.transport import BINARY


def journey(repeats=0):
    dest = Path("test-results")
    dest.mkdir(exist_ok=True)
    with (
        tempfile.TemporaryDirectory() as tmp,
        sync_playwright() as pw,
        service(Path(tmp) / "team.sqlite") as url,
    ):
        b = pw.chromium.launch(channel="msedge" if os.name == "nt" else None)
        p = b.new_page(viewport={"width": 1440, "height": 900})
        p.set_default_timeout(25000)
        errors = []
        p.on("pageerror", lambda exc: errors.append(str(exc)))
        p.goto(url + "/team")
        expect(p.locator("#team")).to_have_class("active")
        if not BINARY.exists():
            expect(p.locator("#live")).to_contain_text("Offline")
            return

        def shot(key, width=1440, height=900):
            p.set_viewport_size({"width": width, "height": height})
            p.wait_for_timeout(350)
            p.screenshot(
                path=dest / f"desk-{key}.png", animations="disabled", full_page=True, timeout=45000
            )
            assert p.evaluate("document.documentElement.scrollWidth<=innerWidth"), key

        def action(key):
            p.locator(f'[data-act="{key}"]').first.click()

        def run():
            p.click("#compile")
            expect(p.locator("#live")).to_contain_text("completed")
            expect(p.locator("#td-info")).to_contain_text("374.1508")

        try:
            shot("roster")
            p.locator('[data-act="member:3"]').focus()
            p.keyboard.press("Enter")
            expect(p.locator('[data-act="member:10"]')).to_be_visible()
            action("view:directory")
            p.fill("#td-find", "Chemistry")
            action("member:10")
            p.select_option("#td-parent", "4")
            action("move")
            expect(p.locator("#td-parent")).to_have_value("4")
            action("undo")
            expect(p.locator("#td-parent")).to_have_value("3")
            action("side:thread")
            action("example")
            run()
            shot("results")
            action("edge:0:2")
            expect(p.locator("dialog")).to_contain_text("Pa")
            p.keyboard.press("Escape")
            action("area")
            expect(p.locator("#td-info")).to_contain_text("7,483.0164")
            expect(p.locator("#td-map")).to_contain_text("reused")
            action("review")
            expect(p.locator("#td-info")).to_contain_text("Independent review passed")
            action("side:notebook")
            p.fill("#td-note", "Synthetic example at fixed volume")
            action("propose")
            action("approve")
            expect(p.locator("#td-info")).to_contain_text("applied")
            action("side:results")
            action("volume")
            expect(p.locator("#td-info")).to_contain_text("outside")
            shot("mobile", 390, 844)
            p.click("#theme")
            shot("tablet", 768, 1024)
            p.locator("#td-scrub").focus()
            p.keyboard.press("Home")
            expect(p.locator("#live")).to_contain_text("Replay")
            action("back")
            expect(p.locator("#live")).to_contain_text("completed")
            p.set_viewport_size({"width": 1440, "height": 900})
            im = Image.new("RGB", (1200, 140), "white")
            font = ImageFont.truetype("arial.ttf" if os.name == "nt" else "DejaVuSans.ttf", 44)
            ImageDraw.Draw(im).text(
                (40, 40), "Ideal gas 10 L at 300 K to 450 K", font=font, fill="black"
            )
            im.save(dest / "team.jpg", quality=96)
            p.set_input_files("#files", dest / "team.jpg")
            p.click("#chips summary")
            assert "gas" in p.input_value("#chips textarea").lower()
            run()
            shot("light")
            p.fill("#question", "Four laptops and AI memory")
            p.click("#compile")
            expect(p.locator("#td-info")).to_contain_text("unresolved")
            expect(p.locator("#td-map")).to_contain_text("GiB")
            action("side:notebook")
            p.fill("#td-search", "devices")
            expect(p.locator("#td-source")).to_contain_text("devices")
            action("side:results")
            assert not errors, errors
            print("Team journey passed", b.version, flush=True)
            if repeats:
                durations = []
                for _ in range(repeats):
                    p.fill("#question", "Ideal gas 10 L at 300 K to 450 K")
                    prev = p.locator("#td-scrub").get_attribute("max")
                    t = time.perf_counter()
                    p.click("#compile")
                    expect(p.locator("#td-scrub")).not_to_have_attribute("max", prev)
                    expect(p.locator("#live")).to_contain_text("completed")
                    expect(p.locator("#td-info")).to_contain_text("374.1508")
                    durations.append(round((time.perf_counter() - t) * 1000, 3))
                (dest / "team-ui-ms.json").write_text(json.dumps(durations))
        except Exception:
            print(errors, p.locator("body").inner_text()[:600])
            shot("failure")
            raise
        finally:
            b.close()


if __name__ == "__main__":
    journey()
