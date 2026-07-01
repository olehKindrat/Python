import logging
from playwright.sync_api import expect
from pages.base_page import BasePage

logger = logging.getLogger(__name__)


class CheckoutPage(BasePage):

    CONTINUE_TO_CHECKOUT_BUTTON = "a.checkout-btn, a:has-text('Continue to checkout')"
    CHECKOUT_PAGE_INDICATOR = "h1.page-title:has-text('Shipping options'), h1.page-title"

    def proceed_to_checkout(self):
        button = self.page.locator(self.CONTINUE_TO_CHECKOUT_BUTTON).first
        expect(button).to_be_visible(timeout=30000)
        expect(button).to_be_enabled(timeout=30000)
        button.scroll_into_view_if_needed()

        self.before_click("Continue to checkout")
        try:
            button.click(timeout=30000)
        except Exception as exc:
            logger.warning(f"Continue to checkout click failed, retrying with force: {exc}")
            button.click(force=True, timeout=30000)

        self.page.wait_for_url("**/Checkout-Begin*", timeout=30000)
        self.page.wait_for_load_state("load", timeout=30000)

        if self.page.locator(self.CHECKOUT_PAGE_INDICATOR).count() == 0:
            raise AssertionError(
                f"Checkout page indicator not found after navigation. Current URL: {self.page.url}"
            )

        logger.info("Navigated to checkout page")
        self.after_page_load("Checkout Page")