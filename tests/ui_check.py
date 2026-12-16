"""Run from project root with python -m tests.ui_check."""

import os, tempfile, threading, time
import uvicorn
from playwright.sync_api import sync_playwright
from studio import launch


def check():
    with tempfile.TemporaryDirectory() as folder:
        os.environ["OBSERVE_DATA"] = folder
        server = uvicorn.Server(
            uvicorn.Config("app:app", host="127.0.0.1", port=0, log_level="error")
        )
        worker = threading.Thread(target=server.run, daemon=True)
        worker.start()
        try:
            for _ in range(100):
                if server.started:
                    break
                time.sleep(0.1)
            port = server.servers[0].sockets[0].getsockname()[1]
            with sync_playwright() as p:
                b = launch(p)
                page = b.new_page()
                page.on("pageerror", lambda e: print("JS ERROR", e))
                page.set_default_timeout(12000)
                page.goto(f"http://127.0.0.1:{port}")
                page.fill("#email", "ui@example.org")
                page.fill("#password", os.urandom(12).hex())
                page.click("#register")
                page.click("#start")
                demo = page.frame_locator("#demo")
                demo.locator("#employee").select_option(label="Ravi")
                page.click("#pause")
                assert page.locator("#demo").evaluate("e=>e.inert")
                page.click("#pause")
                page.click("#discard")
                assert page.locator("#events li").count() == 0
                page.click("#start")
                demo.locator("#team").select_option(label="Support")
                demo.locator("#assign").click()
                page.click("#stop")
                assert page.locator("#events li").count() == 2
                page.click("#save")
                page.get_by_text("Assign Asha → Support", exact=True).first.wait_for()
                page.locator("#workflows button").last.click()
                page.click("#approve")
                page.locator("#history strong").wait_for()
                assert "Completed" in page.inner_text("#history"), page.inner_text(
                    "#history"
                )
                page.set_viewport_size({"width": 375, "height": 800})
                assert page.evaluate("document.documentElement.scrollWidth<=375")
                b.close()
                print("UI passed")
        finally:
            server.should_exit = True
            worker.join(5)


if __name__ == "__main__":
    check()
