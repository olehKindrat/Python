import os
import pytest
import allure
from playwright.sync_api import sync_playwright
from pages.base_page import BasePage

# Typed stash key — avoids implicit attribute injection on request.node
PAGE_KEY = pytest.StashKey()


@pytest.fixture
def browser_context():
    """Fixture: launches Chromium and records video for each test."""
    os.makedirs("videos", exist_ok=True)

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(record_video_dir="videos/")
        yield context
        # context.close() is intentionally omitted here —
        # it is called inside the hook (on failure) or below (on pass).
        # We use a flag to avoid double-close.
        if not getattr(context, "_already_closed", False):
            context.close()
        browser.close()


@pytest.fixture
def page(browser_context, request):
    """Fixture: creates a page, wires network-failure logging, resets BasePage session."""
    BasePage.reset_session()

    page = browser_context.new_page()

    # Store page via typed stash — no implicit attribute injection
    request.node.stash[PAGE_KEY] = page

    # Log network request failures directly into Allure
    def handle_request_failed(req):
        allure.attach(
            f"Failed URL: {req.url}\nMethod: {req.method}\nReason: {req.failure}",
            name=f"Network Error: {req.method} {req.url}",
            attachment_type=allure.attachment_type.TEXT,
        )

    page.on("requestfailed", handle_request_failed)

    yield page
    page.close()


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    """Hook: attaches screenshot + video to Allure on test failure."""
    outcome = yield
    rep = outcome.get_result()

    if rep.when != "call":
        return

    page = item.stash.get(PAGE_KEY, None)
    if page is None:
        return

    if rep.failed:
        # 1. Attach current URL
        try:
            allure.attach(
                page.url,
                name="URL при падінні",
                attachment_type=allure.attachment_type.TEXT,
            )
        except Exception as e:
            print(f"Не вдалося отримати URL: {e}")

        # 2. Attach failure screenshot
        try:
            screenshot_bytes = page.screenshot(full_page=True)
            allure.attach(
                screenshot_bytes,
                name="❌ FAILED SCREENSHOT (Full Page)",
                attachment_type=allure.attachment_type.PNG,
            )
        except Exception as e:
            print(f"Не вдалося зробити скріншот: {e}")

        # 3. Attach failure video
        try:
            video_path = page.video.path()
            # Close context once so Playwright flushes the video to disk
            page.context._already_closed = True
            page.context.close()

            if os.path.exists(video_path):
                with open(video_path, "rb") as vf:
                    allure.attach(
                        vf.read(),
                        name="🎥 FAILED VIDEO",
                        attachment_type=allure.attachment_type.WEBM,
                    )
        except Exception as e:
            print(f"Не вдалося прикріпити відео: {e}")

        # 4. Save BasePage screenshot log
        BasePage.save_screenshots_log()

    elif rep.passed:
        # Clean up videos for passing tests so the folder doesn't grow indefinitely
        try:
            video_path = page.video.path()
            page.context._already_closed = True
            page.context.close()

            if os.path.exists(video_path):
                os.remove(video_path)
        except Exception as e:
            print(f"Не вдалося видалити відео успішного тесту: {e}")

            