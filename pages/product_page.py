import logging
import allure
from playwright.sync_api import expect
from pages.base_page import BasePage

logger = logging.getLogger(__name__)

PRODUCT_FAMILY_NAVIGATION: dict[str, dict[str, str]] = {
    "Codes & Standards": {
        "top_nav": "Codes & Standards",
        "sub_link": "Find Codes & Standards",
    },
    "Courses": {
        "top_nav": "Learning & Development",
        "sub_link": "Find Courses",
    },
    "Book": {
        "top_nav": "Publications & Submissions",
        "sub_link": "Find Book",
    },
    "Journals": {
        "top_nav": "Publications & Submissions",
        "sub_link": "Find Journal",
    },
}


class ProductPage(BasePage):
    SEARCH_PAGE = "https://qa12.asme.org/codes-standards/find-codes-standards"
    URL = "https://qa12.asme.org/codes-standards/find-codes-standards/b161-b16-1-autotest-new-parent-book-codes-standards-pdf-final/2025/pdf"

    PRODUCT_CARD_SELECTOR = "a.certificationCard, a.listing-card"
    ADD_TO_CART_BUTTON = "button:has-text('Add to Cart')"
    VIEW_CART_BUTTON = "text=View cart"
    PRODUCT_NAME_SELECTOR = "h1.hero-title"
    PRODUCT_NAME_FALLBACK_TEXT = "AutoTest_Final_Child_Book_Codes & Standards_PDF"

    @allure.step("Очікування завантаження сторінки продукту")
    def wait_for_product_page(self):
        """
        Confirm that the product detail page has loaded by checking stable product page elements.

        This method does not depend on Add to Cart availability because some products may
        be backordered or otherwise unavailable.
        """
        title_locator = self.page.locator(self.PRODUCT_NAME_SELECTOR)
        fallback_title = self.page.locator("h1").first
        price_locator = self.page.locator(".price, .product-price, .price-block, text=Price")

        try:
            expect(title_locator).to_be_visible(timeout=15000)
            logger.info("Product title visible on product page")
        except Exception:
            try:
                expect(fallback_title).to_be_visible(timeout=15000)
                logger.info("Product page loaded via fallback h1")
            except Exception:
                expect(price_locator).to_be_visible(timeout=15000)
                logger.info("Product page loaded via price information")

        self.after_page_load("Product Page")

    @allure.step("Перевірка доступності Add to Cart")
    def is_add_to_cart_available(self) -> bool:
        """
        Check whether the Add to Cart button is present, visible, and enabled.

        This method is intentionally fast and returns False when the button is absent
        or unavailable rather than raising an exception.
        """
        try:
            button = self.page.locator(self.ADD_TO_CART_BUTTON).first
            if button.count() == 0:
                return False
            return button.is_visible() and button.is_enabled()
        except Exception as e:
            logger.debug(f"Add to Cart availability check failed: {e}")
            return False

    @allure.step("Відкриття продукту за фільтрами: {product_family} / {format}")
    def open_product_page(self, product_family: str, format: str) -> None:
        """Open a product catalog, apply a Format filter, and open the first available product."""
        self._navigate_to_catalog(product_family)
        self._apply_format_filter(format)

        self.page.wait_for_selector(self.PRODUCT_CARD_SELECTOR, timeout=20000)
        product_count = self.page.locator(self.PRODUCT_CARD_SELECTOR).count()

        if product_count == 0:
            raise AssertionError(
                f"No available product found for family='{product_family}', format='{format}'"
            )

        with allure.step("Пошук доступного товару"):
            for index in range(product_count):
                card = self.page.locator(self.PRODUCT_CARD_SELECTOR).nth(index)
                product_name = card.locator("h1, h2, h5, .product-title, .card-title").first
                product_label = product_name.inner_text().strip() if product_name.count() else f"product #{index + 1}"
                allure.attach(product_label, name="Selected product", attachment_type=allure.attachment_type.TEXT)

                self.before_click(f"Open product card {product_label}")
                card.click()

                try:
                    self.wait_for_product_page()
                except Exception as e:
                    logger.warning(f"Product detail page failed to load for '{product_label}': {e}")
                    self.page.go_back()
                    self.page.wait_for_selector(self.PRODUCT_CARD_SELECTOR, timeout=20000)
                    continue

                add_to_cart = self.page.locator(self.ADD_TO_CART_BUTTON)
                if add_to_cart.count() > 0 and add_to_cart.is_enabled():
                    logger.info(f"Selected product with active Add to Cart button: {product_label}")
                    return

                logger.info(f"Product '{product_label}' does not have an active Add to Cart button, returning to list.")
                self.page.go_back()
                self.page.wait_for_selector(self.PRODUCT_CARD_SELECTOR, timeout=20000)

        raise AssertionError(
            f"No available product found for family='{product_family}', format='{format}'"
        )

    @allure.step("Переход до розділу каталогу: {product_family}")
    def _navigate_to_catalog(self, product_family: str) -> None:
        navigation = PRODUCT_FAMILY_NAVIGATION.get(product_family)
        if navigation is None:
            raise ValueError(
                f"Unknown product_family='{product_family}'. "
                f"Allowed values: {', '.join(PRODUCT_FAMILY_NAVIGATION.keys())}"
            )

        top_nav = navigation["top_nav"]
        sub_link = navigation["sub_link"]

        self.before_click(f"Top navigation {top_nav}")
        top_nav_locator = self.page.get_by_role("link", name=top_nav, exact=True).first
        if top_nav_locator.count() == 0:
            top_nav_locator = self.page.get_by_role("button", name=top_nav, exact=True).first

        top_nav_locator.click()

        sub_link_locator = self.page.get_by_role("link", name=sub_link, exact=True).first
        expect(sub_link_locator).to_be_visible(timeout=10000)

        self.before_click(f"Sub-link {sub_link}")
        sub_link_locator.click()
        self.page.wait_for_selector(self.PRODUCT_CARD_SELECTOR, timeout=20000)
        self.after_page_load(f"Catalog page {sub_link}")

    def _open_format_section(self) -> None:
        toggle_selector = "li[data-target='format'] span.arrow"
        parent_selector = "li[data-target='format']"
        format_selector = "#format"

        toggle = self.page.locator(toggle_selector).first
        parent = self.page.locator(parent_selector).first
        format_section = self.page.locator(format_selector).first

        expect(toggle).to_be_visible(timeout=15000)
        toggle.scroll_into_view_if_needed()
        expect(toggle).to_be_enabled(timeout=15000)

        def section_is_open() -> bool:
            if format_section.count() == 0:
                return False
            class_attr = format_section.get_attribute("class") or ""
            return "d-none" not in class_attr and format_section.is_visible()

        for label, action in [
            ("span.arrow click", lambda: toggle.click()),
            ("parent li click", lambda: parent.click()),
            ("dispatch_event click", lambda: toggle.dispatch_event("click")),
        ]:
            self.before_click(f"Format filter toggle using {label}")
            try:
                action()
            except Exception as exc:
                logger.warning(f"Format toggle action '{label}' threw: {exc}")

            self.page.wait_for_timeout(1200)
            if section_is_open():
                logger.info(f"Format section opened with action '{label}'")
                return
            current_class = format_section.get_attribute("class") or ""
            logger.info(f"Format section still closed after '{label}', class='{current_class}'")

        parent_html = parent.evaluate("el => el.outerHTML") if parent.count() else "<missing parent>"
        raise AssertionError(
            "Format section did not open after toggle clicks. "
            f"Current classes: {format_section.get_attribute('class')!r}. "
            f"Parent HTML: {parent_html}"
        )

    @allure.step("Застосування фільтра Format: {format}")
    def _apply_format_filter(self, format: str) -> None:
        self.page.wait_for_selector("li[data-target='format'] span.arrow", timeout=20000)
        self._open_format_section()

        format_section = self.page.locator("#format").first
        option_label = format_section.locator(f"label[for='{format}']")
        if option_label.count() == 0:
            raise AssertionError(f"Format option '{format}' not found")

        expect(option_label).to_be_visible(timeout=10000)
        self.before_click(f"Format option {format}")
        option_label.click()

        apply_button = format_section.locator("a.apply-button, button.apply-button").first
        expect(apply_button).to_be_visible(timeout=10000)
        self.before_click("Apply Format filter")
        apply_button.click()

        self.page.wait_for_selector(self.PRODUCT_CARD_SELECTOR, timeout=20000)

    @allure.step("Отримання назви продукту")
    def get_product_name(self):
        self.page.wait_for_selector(self.PRODUCT_NAME_SELECTOR)
        return self.page.inner_text(self.PRODUCT_NAME_SELECTOR)

    @allure.step("Додавання продукту в кошик")
    def add_product_to_cart(self):
        self.wait_for_product_page()

        button = self.page.locator(self.ADD_TO_CART_BUTTON)
        button.wait_for(state="visible", timeout=30000)
        self.before_click("Add to Cart button")
        button.click()

        # Wait for the View Cart button to appear — confirms cart state updated
        self.page.locator(self.VIEW_CART_BUTTON).wait_for(state="visible", timeout=15000)
        logger.info("Product added to cart successfully")

        self.after_page_load("Add to Cart clicked")

    @allure.step("Перехід у кошик")
    def view_cart(self):
        locator = self.page.locator(self.VIEW_CART_BUTTON)

        locator.wait_for(state="visible", timeout=15000)
        self.before_click("View cart")
        locator.click()

        self.after_page_load("Cart Page")
    

    

    