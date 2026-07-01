import logging
import allure
from playwright.sync_api import expect
from pages.base_page import BasePage
from pages.product_page import ProductPage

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


class CatalogPage(BasePage):
    PRODUCT_CARD_SELECTOR = "a.certificationCard, a.listing-card"
    FORMAT_BUTTON_NAME = "Format"
    APPLY_BUTTON_NAME = "Apply"
    ADD_TO_CART_BUTTON = "Add to Cart"

    @allure.step("Відкриття продукту за фільтрами: {product_family} / {format}")
    def open_product_by_filters(self, product_family: str, format: str) -> ProductPage:
        self._navigate_to_catalog(product_family)
        self._apply_format_filter(format)
        self._open_first_available_product(format)
        return ProductPage(self.page)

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

    def _apply_format_filter(self, format: str) -> None:
        filter_toggle = self.page.locator("li[data-target='format'] span.arrow").first
        expect(filter_toggle).to_be_visible(timeout=10000)
        self.before_click("Format filter toggle")
        filter_toggle.click()

        format_section = self.page.locator("#format")
        expect(format_section).to_be_visible(timeout=10000)

        option_label = format_section.locator(f"label[for='{format}']")
        if option_label.count() == 0:
            raise AssertionError(f"Format option '{format}' not found")

        expect(option_label).to_be_visible(timeout=5000)
        self.before_click(f"Format option {format}")
        option_label.click()

        apply_button = format_section.locator("a.apply-button, button.apply-button").first
        expect(apply_button).to_be_visible(timeout=10000)
        self.before_click("Apply Format filter")
        apply_button.click()

        self.page.wait_for_selector(self.PRODUCT_CARD_SELECTOR, timeout=20000)

    def _open_first_available_product(self, format: str) -> None:
        self.page.wait_for_selector(self.PRODUCT_CARD_SELECTOR, timeout=20000)
        product_count = self.page.locator(self.PRODUCT_CARD_SELECTOR).count()

        if product_count == 0:
            raise AssertionError(
                f"No available product found for the selected family and format '{format}'"
            )

        with allure.step("Пошук доступного товару"):
            for index in range(product_count):
                card = self.page.locator(self.PRODUCT_CARD_SELECTOR).nth(index)
                product_name = card.locator("h1, h2, h5, .product-title, .card-title").first
                product_label = product_name.inner_text().strip() if product_name.count() else f"product #{index + 1}"
                allure.attach(product_label, name="Selected product", attachment_type=allure.attachment_type.TEXT)

                self.before_click(f"Open product card {product_label}")
                card.click()

                detail_page = ProductPage(self.page)
                try:
                    detail_page.wait_for_product_page()
                except Exception as e:
                    logger.warning(f"Product detail page failed to load for '{product_label}': {e}")
                    self.page.go_back()
                    self.page.wait_for_selector(self.PRODUCT_CARD_SELECTOR, timeout=20000)
                    continue

                if detail_page.is_add_to_cart_available():
                    logger.info(f"Selected product with active Add to Cart button: {product_label}")
                    return

                logger.info(f"Add to Cart unavailable for '{product_label}', trying next product.")
                self.page.go_back()
                self.page.wait_for_selector(self.PRODUCT_CARD_SELECTOR, timeout=20000)

        raise AssertionError(
            f"No available product found for family while checking format='{format}'"
        )
