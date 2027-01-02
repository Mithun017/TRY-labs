import os
import re
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request
from contextlib import contextmanager
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

from try_labs.agents.plan import BINARY


@contextmanager
def service(db):
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    url = f"http://127.0.0.1:{port}"
    env = dict(os.environ, TRY_LABS_DB=str(db))
    ps = [
        subprocess.Popen([sys.executable, "-m", *args], env=env)
        for args in [
            ["try_labs.worker"],
            ["uvicorn", "try_labs.api:app", "--port", str(port), "--no-access-log"],
        ]
    ]
    try:
        for _ in range(100):
            try:
                with urllib.request.urlopen(url + "/health/ready", timeout=1):
                    break
            except OSError:
                time.sleep(0.1)
        else:
            raise RuntimeError("Local startup failed")
        yield url
    finally:
        for p in ps:
            p.terminate()
        for p in ps:
            p.wait()


def smoke():
    dest = Path("test-results")
    dest.mkdir(exist_ok=True)
    with (
        tempfile.TemporaryDirectory() as temp,
        sync_playwright() as pw,
        service(Path(temp) / "smoke.sqlite") as url,
    ):
        browser = pw.chromium.launch(channel="msedge" if os.name == "nt" else None)
        p = browser.new_page()
        p.set_default_timeout(12000)
        errors = []
        p.on("pageerror", lambda e: (print(str(e)), errors.append(str(e))))
        p.on(
            "console",
            lambda e: (
                (print(e.text), errors.append(e.text)) if e.type in ["error", "warning"] else None
            ),
        )

        def views(name):
            p.wait_for_timeout(700)
            for w, h in [(390, 844), (768, 1024), (1920, 1080), (1440, 900)]:
                p.set_viewport_size({"width": w, "height": h})
                p.screenshot(path=dest / f"{name}-{w}.png", full_page=True, animations="disabled")
                assert p.evaluate("document.documentElement.scrollWidth<=innerWidth"), (name, w)

        def brand():
            expect(p.locator('meta[name="application-name"]')).to_have_attribute("content", "Trylabs")
            assert p.title().endswith(" · Trylabs"), p.title()
            assert p.locator("#brand").inner_text().strip() == "Trylabs"

        p.goto(url)
        p.wait_for_selector("#explore")
        brand()
        views("home")
        p.click("#workspace")
        p.wait_for_selector("#example0")
        brand()
        p.evaluate("""() => {
            localStorage.setItem("chronos.draft", JSON.stringify({seed: 7}));
        }""")
        p.reload()
        expect(p.locator("#resume")).to_be_visible()
        assert p.evaluate('JSON.parse(localStorage.getItem("try_labs.draft")).seed') == 7
        p.evaluate("""() => {
            localStorage.setItem("try_labs.draft", JSON.stringify({seed: 8}));
        }""")
        p.reload()
        expect(p.locator("#resume")).to_be_visible()
        assert p.evaluate('JSON.parse(localStorage.getItem("try_labs.draft")).seed') == 8
        p.evaluate("""() => {
            localStorage.removeItem("try_labs.draft");
            localStorage.removeItem("chronos.draft");
        }""")
        p.reload()
        p.wait_for_selector("#example0")
        fonts = p.evaluate("""async () => {
            await document.fonts.ready;
            const sets=Array.from(document.fonts).filter(f=>["DM Sans","Newsreader","IBM Plex Mono"].includes(f.family.replaceAll('"','')));
            await Promise.all(sets.map(f=>f.load()));
            return sets.filter(f=>f.status==="loaded").length;
        }""")
        assert fonts == 12, fonts
        print("Loaded 12 local font faces")
        views("workspace")
        p.click("#theme")
        expect(p.locator("html")).to_have_attribute("data-theme", "light")
        expect(p.locator('meta[name="theme-color"]')).to_have_attribute("content", "#EAECF0")
        p.reload()
        p.wait_for_selector("#example0")
        assert p.locator("html").get_attribute("data-theme") == "light"
        views("light")
        p.click("#theme")
        expect(p.locator("html")).to_have_attribute("data-theme", "dark")
        p.keyboard.press("Tab")
        assert p.evaluate("document.activeElement!==document.body")
        p.click("#outline")
        p.wait_for_selector(".block")
        brand()
        views("canvas")
        assert p.locator("#wires .line").count() == 2
        p.click("#node-load .handle")
        p.click("#unlink-pressure")
        p.locator("#o-gas-pressure").drag_to(p.locator("#i-load-pressure"))
        expect(p.locator("#wires .line")).to_have_count(2)
        p.click("#run")
        p.wait_for_selector("#double")
        expect(p.locator(".reports")).to_contain_text("374.1508")
        planner = "Blood 0.0.30" if BINARY.is_file() else "Python"
        expect(p.locator("#planner")).to_have_text(f"Planner · {planner} · 2 rounds")
        views("results")
        p.click("#double")
        p.wait_for_selector("#double")
        expect(p.locator(".reports")).to_contain_text("Outside plotted interval")
        p.click("#workspace")
        for example in ("quadratic", "dilution"):
            p.click("#lab-" + example)
            p.click("#run")
            p.wait_for_selector(".report")
            p.click("#workspace")
        p.click("#settings")
        p.wait_for_selector("#opaque")
        brand()
        p.click("#opaque")
        p.click("#workspace")
        p.wait_for_selector("#example0")
        p.fill("#question", "Three blocks on a ramp. Halve gravity.")
        p.click("#compile")
        assert float(p.input_value("#gravity_m_s2")) == 4.905
        brand()
        p.click("#run")
        p.wait_for_url("**/studio/*")
        p.reload()
        p.click("#rewind")
        brand()
        p.click("#smooth")
        p.click("#fork")
        p.wait_for_selector("#delta p")
        views("fork")
        p.click("#play")
        p.wait_for_timeout(200)
        p.click("#play")
        p.set_viewport_size({"width": 390, "height": 844})
        p.click("#metric0")
        p.wait_for_selector("dialog[open]")
        assert p.evaluate(
            "document.querySelector('dialog').scrollWidth<=document.querySelector('dialog').clientWidth"
        )
        p.screenshot(path=dest / "mobile-inspector.png")
        p.set_viewport_size({"width": 1440, "height": 900})
        p.click("#again")
        p.wait_for_selector("#tick")
        with p.expect_download() as download:
            p.click("#json")
        saved = download.value.path()
        p.reload()
        p.click("#library")
        p.wait_for_selector("#open1")
        brand()
        assert p.locator(".item").count() == 6
        p.once("dialog", lambda d: d.accept("Long name " + "x" * 70))
        p.click("#rename0")
        p.wait_for_selector("#open0:has-text('Long name')")
        p.set_viewport_size({"width": 390, "height": 844})
        assert p.evaluate("document.documentElement.scrollWidth<=innerWidth")
        p.set_viewport_size({"width": 1440, "height": 900})
        p.click("#workspace")
        p.set_input_files(
            "#files",
            {"name": "experiment.json", "mimeType": "application/json", "buffer": saved.read_bytes()},
        )
        p.click("#run")
        p.wait_for_selector("#tick")
        p.click("#workspace")
        p.set_input_files("#files", [str(f) for f in sorted(Path("fixtures").glob("*.png"))])
        p.wait_for_selector("#chips details:nth-child(4)", timeout=45000)
        if (dest / "speech.wav").exists():
            p.set_input_files("#files", dest / "speech.wav")
            expect(p.locator("#question")).to_have_value(re.compile(".*forty.*"), timeout=20000)
        else:
            p.fill("#question", "What if I put 40 GB in each laptop?")
        p.click("#compile")
        p.wait_for_selector("#slide-target_gb")
        import json

        from try_labs.plugins.hardware import COLUMNS, devices

        raw = json.loads(p.locator("#raw").input_value())
        assert raw["target_gb"] == 40
        assert len(raw["devices"]) == 4
        for actual, expected in zip(raw["devices"], devices(), strict=True):
            for k in COLUMNS.values():
                assert actual[k] == getattr(expected, k), (k, actual[k])
        print("OCR matched 48 of 48 fields")
        p.click("#run")
        p.wait_for_selector("#view table")
        statuses = p.locator("#view tbody td:nth-child(4)").all_text_contents()
        print(statuses)
        assert statuses == ["feasible", "rejected", "feasible", "unresolved"]
        p.screenshot(path=dest / "hardware.png", full_page=True)
        p.click("#edit")
        p.locator(".device summary").nth(3).click()
        p.fill('[id="3-module_gb"]', "32")
        p.fill('[id="3-approved"]', "8+32")
        p.click("#run")
        p.wait_for_selector("#view table")
        assert p.locator("#view tbody td:nth-child(4)").all_text_contents() == statuses[:3] + [
            "feasible"
        ]
        p.click("#workspace")
        p.click("#example2")
        p.click("#run")
        p.wait_for_selector("#view table")
        assert p.locator("#view tbody tr").count() == 9
        p.screenshot(path=dest / "cloud.png", full_page=True)
        for i in (3, 4):
            p.click("#workspace")
            p.click("#example" + str(i))
            p.wait_for_selector("#pin0")
            start = p.locator("#pin0").get_attribute("transform")
            p.locator("#pin0").press("ArrowRight")
            assert p.locator("#pin0").get_attribute("transform") != start
            p.click("#link0 line:nth-child(2)")
            expect(p.locator("#edge0")).to_be_checked()
            p.click("#edge0")
            p.click("#run")
            p.wait_for_selector("#view table")
            assert p.locator("#view tbody tr").count() == 3
            p.screenshot(path=dest / f"routes-{i}.png", full_page=True)
        p.click("#settings")
        p.click("#clear")
        p.wait_for_selector("#example0")
        assert not p.locator("#resume").count()
        from try_labs.graph import models

        p.set_default_timeout(25000)
        from PIL import Image, ImageDraw, ImageFont
        from reportlab.pdfgen.canvas import Canvas

        prompt = "Ideal gas 10 L at 300 K to 450 K"
        pdf = Canvas(str(dest / "gas.pdf"))
        pdf.drawString(40, 700, prompt)
        pdf.save()
        im = Image.new("RGB", (1200, 140), "white")
        font = ImageFont.truetype("arial.ttf" if os.name == "nt" else "DejaVuSans.ttf", 44)
        ImageDraw.Draw(im).text((40, 40), prompt, font=font, fill="black")
        im.save(dest / "gas.jpg", quality=96)
        for file in ["gas.pdf", "gas.jpg", None]:
            p.fill("#question", "" if file else prompt)
            if file:
                p.set_input_files("#files", dest / file)
                p.click("#chips summary")
                raw_text = p.input_value("#chips textarea")
                assert "gas" in raw_text.lower(), raw_text
                p.fill("#chips textarea", prompt)
            p.click("#compile")
            p.click("#run")
            expect(p.locator(".reports")).to_contain_text("374.1508")
            if file == "gas.jpg":
                p.click("#edit")
                p.click("#node-load .handle")
                p.locator("#controls details summary").first.click()
                p.fill("#exact-area", "0.02")
                p.press("#exact-area", "Tab")
                p.click("#run")
                expect(p.locator(".reports")).to_contain_text("7,483.0164")
                expect(p.locator(".reports")).to_contain_text("374.1508")
            p.click("#workspace")
        p.fill("#question", "Double only the volume and repeat.")
        p.click("#compile")
        expect(p.locator("#exact-volume")).to_have_value("20")
        p.click("#run")
        expect(p.locator(".reports")).to_contain_text("Outside plotted interval")
        p.click("#workspace")
        p.fill("#question", "")
        p.set_input_files(
            "#files",
            {
                "name": "sensor.csv",
                "mimeType": "text/csv",
                "buffer": b"time s,distance m\n0,1\n1,4\n2,7\n3,9",
            },
        )
        p.wait_for_selector("#chips summary")
        p.click("#compile")
        p.click("#run")
        expect(p.locator("#readout0-0 strong")).to_contain_text("3")
        p.click("#workspace")
        p.fill("#question", "Swing a pendulum")
        p.click("#compile")
        p.click("#run")
        p.get_by_text("Play path", exact=True).click()
        p.wait_for_timeout(180)
        p.get_by_text("Pause", exact=True).click()
        assert 0 < int(p.input_value("#scrub0")) < 120
        p.click("#workspace")
        print("PDF, JPEG, typed, area branch, follow-up, calibration and playback passed", flush=True)
        p.fill("#question", "Explore the periodic table")
        p.click("#compile")
        expect(p.locator("#elements button")).to_have_count(118)
        p.locator("#elements button").last.click()
        p.click("#run")
        expect(p.locator("#readout0-0 strong")).to_contain_text("118")
        p.click("#workspace")
        p.click("#lab-dilution")
        p.locator("#controls details summary").first.click()
        p.fill("#exact-final", "10")
        p.press("#exact-final", "Tab")
        p.click("#run")
        expect(p.locator("#status")).to_have_text("failed", ignore_case=True)
        expect(p.locator("#events")).to_contain_text("Dilution requires")
        p.click("#workspace")
        p.click("#outline")
        p.click("#sweep summary")
        p.select_option("#axis0", "gas.volume")
        p.select_option("#objective", "gas.pressure")
        p.click("#run")
        expect(p.locator(".heat button")).to_have_count(9)
        p.click(".heat button")
        expect(p.locator("#cell")).to_contain_text("Row 1")
        p.click("#workspace")
        names = list(models)
        for start in range(0, len(names), 6):
            group = names[start : start + 6]
            p.click("#browse")
            p.click("#use-" + group[0])
            for key in group[1:]:
                p.click("#add-" + key)
            p.click("#run")
            expect(p.locator(".report")).to_have_count(len(group), timeout=25000)
            with p.expect_download() as downloaded:
                p.click("#json")
            file = downloaded.value.path()
            assert [n["model"] for n in json.loads(file.read_bytes())["nodes"]] == group
            p.click("#workspace")
            p.set_input_files(
                "#files",
                {"name": "trylabs.json", "mimeType": "application/json", "buffer": file.read_bytes()},
            )
            p.click("#run")
            expect(p.locator(".report")).to_have_count(len(group), timeout=25000)
            for i, key in enumerate(group):
                expect(p.locator(".report").nth(i)).to_contain_text(models[key].name)
            print("Browser replay", group, flush=True)
            p.click("#workspace")
        assert not errors, errors
        print("Browser smoke passed", browser.version)
        browser.close()


if __name__ == "__main__":
    smoke()
