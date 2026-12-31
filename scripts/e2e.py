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
            for w, h in [(390, 844), (768, 1024), (1920, 1080), (1440, 900)]:
                p.set_viewport_size({"width": w, "height": h})
                p.screenshot(path=dest / f"{name}-{w}.png", full_page=True)
                assert p.evaluate("document.documentElement.scrollWidth<=innerWidth"), (name, w)

        def brand():
            assert p.title().endswith(" · TRY labs"), p.title()
            assert p.locator("#brand").inner_text().strip() == "TRY labs"

        p.goto(url)
        p.wait_for_selector("#example0")
        brand()
        views("home")
        p.click("#theme")
        p.reload()
        p.wait_for_selector("#example0")
        assert p.locator("html").get_attribute("data-theme") == "light"
        views("light")
        p.click("#theme")
        p.keyboard.press("Tab")
        assert p.evaluate("document.activeElement!==document.body")
        p.click("#settings")
        p.wait_for_selector("#opaque")
        brand()
        p.click("#opaque")
        p.click("#home")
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
        assert p.locator(".item").count() == 2
        p.once("dialog", lambda d: d.accept("Long name " + "x" * 70))
        p.click("#rename0")
        p.wait_for_selector("#open0:has-text('Long name')")
        p.set_viewport_size({"width": 390, "height": 844})
        assert p.evaluate("document.documentElement.scrollWidth<=innerWidth")
        p.set_viewport_size({"width": 1440, "height": 900})
        p.click("#home")
        p.set_input_files(
            "#files",
            {"name": "experiment.json", "mimeType": "application/json", "buffer": saved.read_bytes()},
        )
        p.click("#run")
        p.wait_for_selector("#tick")
        p.click("#home")
        p.set_input_files("#files", [str(f) for f in sorted(Path("fixtures").glob("*.png"))])
        p.wait_for_selector("#chips details:nth-child(4)", timeout=45000)
        if (dest / "speech.wav").exists():
            p.set_input_files("#files", dest / "speech.wav")
            expect(p.locator("#question")).to_have_value(re.compile(".*forty.*"), timeout=20000)
        else:
            p.fill("#question", "What if I put 40 GB in each laptop?")
        p.click("#compile")
        p.wait_for_selector("#target_gb")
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
        p.click("#home")
        p.click("#example2")
        p.click("#run")
        p.wait_for_selector("#view table")
        assert p.locator("#view tbody tr").count() == 9
        p.screenshot(path=dest / "cloud.png", full_page=True)
        for i in (3, 4):
            p.click("#home")
            p.click("#example" + str(i))
            p.click("#run")
            p.wait_for_selector("#view table")
            assert p.locator("#view tbody tr").count() == 3
            p.screenshot(path=dest / f"routes-{i}.png", full_page=True)
        p.click("#settings")
        p.click("#clear")
        p.wait_for_selector("#example0")
        assert not p.locator("#resume").count()
        assert not errors, errors
        print("Browser smoke passed", browser.version)
        browser.close()


if __name__ == "__main__":
    smoke()
