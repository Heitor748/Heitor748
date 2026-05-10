import logging
import threading
import time
from typing import Optional

logger = logging.getLogger(__name__)

try:
    from playwright.sync_api import sync_playwright
    PLAYWRIGHT_AVAILABLE = True
except ImportError:
    PLAYWRIGHT_AVAILABLE = False


class BrowserController:
    def __init__(self):
        self._browser = None
        self._page = None
        self._running = False
        self._thread: Optional[threading.Thread] = None
        self._pending_url: Optional[str] = None
        self._lock = threading.Lock()

    def _run(self, initial_url: str, headless: bool):
        try:
            with sync_playwright() as p:
                self._browser = p.chromium.launch(
                    headless=headless,
                    channel="chrome",
                    args=["--no-sandbox", "--disable-dev-shm-usage"],
                )
                context = self._browser.new_context()
                self._page = context.new_page()
                self._page.goto(initial_url)
                self._running = True

                while self._running:
                    with self._lock:
                        url = self._pending_url
                        self._pending_url = None
                    if url:
                        try:
                            self._page.goto(url)
                        except Exception as e:
                            logger.error(f"Navigation error: {e}")
                    time.sleep(0.5)
        except Exception as e:
            logger.error(f"Browser controller error: {e}")
        finally:
            self._running = False
            self._page = None
            self._browser = None

    def open_monitor(self, url: str, headless: bool = False):
        if not PLAYWRIGHT_AVAILABLE:
            logger.warning("Playwright not available — install with: playwright install chromium")
            return
        self.close()
        self._thread = threading.Thread(target=self._run, args=(url, headless), daemon=True)
        self._thread.start()

    def navigate(self, url: str):
        if not self._running:
            self.open_monitor(url)
            return
        with self._lock:
            self._pending_url = url

    def close(self):
        self._running = False
        if self._browser:
            try:
                self._browser.close()
            except Exception:
                pass
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=3)
        self._browser = None
        self._page = None
