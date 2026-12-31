import os
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request
from contextlib import contextmanager
from pathlib import Path

from playwright.sync_api import sync_playwright


@contextmanager
def service(db):
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    url = f"http://127.0.0.1:{port}"
    env = dict(os.environ, CHRONOS_DB=str(db))
    ps = [
        subprocess.Popen([sys.executable, "-m", *args], env=env)
        for args in [
            ["chronos.worker"],
            ["uvicorn", "chronos.api:app", "--port", str(port), "--no-access-log"],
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
        p.on("pageerror", lambda e: errors.append(str(e)))
        p.on("console", lambda e: errors.append(e.text) if e.type in ["error", "warning"] else None)

        def views(name):
            for w, h in [(390, 844), (768, 1024), (1920, 1080), (1440, 900)]:
                p.set_viewport_size({"width": w, "height": h})
                p.screenshot(path=dest / f"{name}-{w}.png", full_page=True)
                assert p.evaluate("document.documentElement.scrollWidth<=innerWidth"), (name, w)

        p.goto(url)
        p.wait_for_selector("#example0")
        views("home")
        p.click("#theme")
        p.reload()
        p.wait_for_selector("#example0")
        assert p.locator("html").get_attribute("data-theme") == "light"
        views("light")
        p.click("#theme")
        p.keyboard.press("Tab")
        p.fill("#question", "Three blocks on a ramp. Halve gravity.")
        p.click("#compile")
        assert float(p.input_value("#gravity_m_s2")) == 4.905
        p.click("#run")
        p.wait_for_url("**/studio/*")
        p.reload()
        p.click("#rewind")
        p.click("#smooth")
        p.click("#fork")
        p.wait_for_selector("#delta p")
        views("fork")
        p.click("#play")
        p.wait_for_timeout(200)
        p.click("#play")
        p.click("#metric0")
        p.click("#again")
        p.wait_for_selector("#tick")
        with p.expect_download() as download:
            p.click("#json")
        saved = download.value.path()
        p.reload()
        p.click("#library")
        p.wait_for_selector("#open1")
        assert p.locator(".item").count() == 2
        p.click("#home")
        p.set_input_files(
            "#files",
            {"name": "experiment.json", "mimeType": "application/json", "buffer": saved.read_bytes()},
        )
        p.click("#run")
        p.wait_for_selector("#tick")
        assert not errors, errors
        print("Browser smoke passed", browser.version)
        browser.close()


if __name__ == "__main__":
    smoke()
