import os
import json
import logging
from datetime import datetime
import allure

logger = logging.getLogger(__name__)


class BasePage:
    # --- Class-level shared state across all page instances in one test session ---
    _screenshot_counter = 0
    _screenshots_log = []
    _session_dir = None

    def __init__(self, page):
        self.page = page
        BasePage._ensure_session_dir()

    # ------------------------------------------------------------------
    # Session directory — created once, shared by all BasePage instances
    # ------------------------------------------------------------------
    @classmethod
    def _ensure_session_dir(cls):
        if cls._session_dir is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            cls._session_dir = f"screenshots/session_{timestamp}"
            os.makedirs(cls._session_dir, exist_ok=True)

    @classmethod
    def reset_session(cls):
        """Call this between tests (e.g. in a fixture teardown) to start a fresh session."""
        cls._screenshot_counter = 0
        cls._screenshots_log = []
        cls._session_dir = None

    # ------------------------------------------------------------------
    # Navigation
    # ------------------------------------------------------------------
    def open(self, url):
        self.page.goto(url)
        self.after_page_load(f"Page loaded: {url}")

    # ------------------------------------------------------------------
    # Screenshot helpers
    # ------------------------------------------------------------------
    def _save_screenshot(self, action_name, element_info=None, value=None):
        BasePage._screenshot_counter += 1
        count = BasePage._screenshot_counter

        timestamp = datetime.now().strftime("%H%M%S_") + \
                    f"{datetime.now().microsecond // 1000:03d}"

        filename = f"{BasePage._session_dir}/{count:02d}_{timestamp}_{action_name}.png"

        try:
            # Capture bytes first, then write to disk separately
            screenshot_bytes = self.page.screenshot()
            with open(filename, "wb") as f:
                f.write(screenshot_bytes)

            allure.attach(
                screenshot_bytes,
                name=f"[{count:02d}] {action_name.upper()}",
                attachment_type=allure.attachment_type.PNG
            )

            BasePage._screenshots_log.append({
                "number": count,
                "timestamp": timestamp,
                "action": action_name,
                "file": filename,
                "element": element_info,
                "value": value,
                "url": self.page.url,
            })

            logger.debug(f"[Screenshot {count}] {action_name}: {filename}")

        except Exception as e:
            logger.warning(f"[Screenshot FAILED] {action_name}: {e}")
            return None

        return filename

    # ------------------------------------------------------------------
    # Named screenshot hooks
    # ------------------------------------------------------------------
    def after_page_load(self, page_name):
        self._save_screenshot("page_load", element_info=page_name)

    def before_click(self, element_selector):
        self._save_screenshot("before_click", element_info=element_selector)

    def after_fill(self, input_selector, value):
        self._save_screenshot("after_fill", element_info=input_selector, value=value)

    def after_type(self, input_selector, value):
        self._save_screenshot("after_type", element_info=input_selector, value=value)

    def after_select(self, dropdown_selector, value):
        self._save_screenshot("after_select", element_info=dropdown_selector, value=value)

    # ------------------------------------------------------------------
    # Log persistence
    # ------------------------------------------------------------------
    @classmethod
    def save_screenshots_log(cls):
        if cls._session_dir is None:
            logger.warning("No active session dir — nothing to save.")
            return

        log_file = f"{cls._session_dir}/screenshots_log.json"
        try:
            with open(log_file, "w") as f:
                json.dump(cls._screenshots_log, f, indent=2)
            logger.info(f"Screenshots log saved: {log_file}")
        except OSError as e:
            logger.warning(f"Could not save screenshots log: {e}")

    # ------------------------------------------------------------------
    # Misc
    # ------------------------------------------------------------------
    def wait_for(self, selector, state="visible", timeout=15000):
        self.page.wait_for_selector(selector, state=state, timeout=timeout)