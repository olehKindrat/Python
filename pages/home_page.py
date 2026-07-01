import allure
from pages.base_page import BasePage


class HomePage(BasePage):
    URL = "https://qa12.asme.org"

    @allure.step("Клік на кнопку реєстрації/входу")
    def click_sign_up(self, button_text="Sign In/Create Account"):
        self.before_click(f"{button_text} link")
        self.page.get_by_role("link", name=button_text).click()

    @allure.step("Пошук та відкриття продукту")
    def find_and_open_product(self, product_family: str, format: str):
        from pages.product_page import ProductPage  # avoid circular import
        product_page = ProductPage(self.page)
        product_page.open_product_page(
            product_family=product_family,
            format=format,
        )