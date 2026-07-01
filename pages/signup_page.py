import logging
import allure
from dataclasses import dataclass
from pages.base_page import BasePage
from playwright.sync_api import expect

logger = logging.getLogger(__name__)


@dataclass
class UserData:
    first_name: str
    last_name: str
    email: str
    phone: str
    password: str
    address_line_1: str
    city: str
    state: str
    zip_code: str
    address_line_2: str = ""
    state_name: str = ""


class SignUpPage(BasePage):

    FORM_SELECTOR = "form"
    FIRST_NAME_FIELD = "input[name='firstName']"
    LAST_NAME_FIELD = "input[name='lastName']"
    EMAIL_FIELD = "input[name='username']"
    PHONE_FIELD = "input[name='phone']"
    PASSWORD_FIELD = "input[name='password']"
    CONFIRM_PASSWORD_FIELD = "input[name='passwordConfirm']"
    ADDRESS_LINE1_FIELD = "input[name='addressLine1']"
    ADDRESS_LINE2_FIELD = "input[name='addressLine2']"
    CITY_FIELD = "input[name='city']"
    POSTAL_CODE_FIELD = "input[name='postalCode']"
    ADDRESS_TYPE_RADIO = "input[name='addressType']"
    SUBMIT_BUTTON = "input[name='submit']"
    USE_SUBMITTED_BUTTON = "button:has-text('Use as submitted')"

    # ------------------------------------------------------------------
    # Page readiness
    # ------------------------------------------------------------------

    def wait_for_page(self):
        self.page.wait_for_url("**/signin-qa.asme.org/**", timeout=30000)
        self.after_page_load("Sign-in page loaded")

    def wait_for_registration_form(self):
        self.page.wait_for_selector(self.FORM_SELECTOR)
        self.after_page_load("Registration form loaded")

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _fill_field(self, selector: str, value: str):
        self.page.locator(selector).first.fill(value)
        self.after_fill(selector, value)

    def _select_state(self, state_code: str, state_label: str):
        """
        Salesforce Lightning Base Combobox for state selection.

        Key insight from logs: div[role='listbox'] is ALWAYS in the DOM but hidden.
        Lightning toggles class 'slds-is-open' on the parent div.slds-combobox to
        show/hide it — so we must wait for that class, not for visibility of listbox.
        """
        try:
            # 1. Click the trigger button
            trigger = self.page.locator("button[name='state'][aria-haspopup='listbox']")
            trigger.wait_for(state="visible", timeout=15000)
            trigger.click()
            self.page.wait_for_timeout(2000)
            logger.debug("Clicked state Lightning combobox trigger")

            # 2. Wait for Lightning to add 'slds-is-open' to the combobox wrapper
            open_combobox = self.page.locator(
                "div.slds-combobox.slds-is-open, div.slds-dropdown-trigger.slds-is-open"
            ).first
            open_combobox.wait_for(state="visible", timeout=10000)
            logger.debug("State combobox is open (slds-is-open detected)")

            # 3. Find and click the option by state code first, then fallback to visible label
            state_code = state_code.upper().strip()
            option = open_combobox.locator(
                f"lightning-base-combobox-item[data-value='{state_code}']"
            ).first

            if not option.count():
                option = open_combobox.locator(
                    f"lightning-base-combobox-item:has-text('{state_label}')"
                ).first

            option.wait_for(state="visible", timeout=10000)
            option.click()

            logger.info(f"Selected state: {state_label} ({state_code})")
            self.after_select("state combobox", state_label)

        except Exception as e:
            logger.error(f"Could not select state '{state_label}' ({state_code}): {e}")
            self._save_screenshot("state_dropdown_debug")
            raise

    # ------------------------------------------------------------------
    # Public actions
    # ------------------------------------------------------------------

    def click_sign_up_button(self):
        self.page.wait_for_load_state("domcontentloaded")
        self.before_click("Sign Up link")

        try:
            self.page.locator('a:has-text("Sign Up")').click()
        except Exception:
            self.page.get_by_text("Sign Up", exact=False).click()

        self.after_page_load("Navigated to sign-up form")

    def fill_address(self, user: UserData):
        self._fill_field(self.ADDRESS_LINE1_FIELD, user.address_line_1)
        if user.address_line_2:
            self._fill_field(self.ADDRESS_LINE2_FIELD, user.address_line_2)

        self._fill_field(self.CITY_FIELD, user.city)
        self._select_state(user.state, user.state_name)
        self._fill_field(self.POSTAL_CODE_FIELD, user.zip_code)

    def fill_form(self, user: dict):
        """
        Fill the registration form from a plain dict (as returned by generate_user()).
        Converts the dict to UserData internally so both callers are supported.
        """
        user_data = UserData(
            first_name=user["first_name"],
            last_name=user["last_name"],
            email=user["email"],
            phone=user["phone"],
            password=user["password"],
            address_line_1=user["address_line_1"],
            city=user["city"],
            state=user.get("state", ""),
            zip_code=user["zip_code"],
            address_line_2=user.get("address_line_2", ""),
            state_name=user.get("state_name", user.get("state", "")),
        )

        self._fill_field(self.FIRST_NAME_FIELD, user_data.first_name)
        self._fill_field(self.LAST_NAME_FIELD, user_data.last_name)
        self._fill_field(self.EMAIL_FIELD, user_data.email)
        self._fill_field(self.PHONE_FIELD, user_data.phone)
        self._fill_field(self.PASSWORD_FIELD, user_data.password)
        self._fill_field(self.CONFIRM_PASSWORD_FIELD, user_data.password)
        self.fill_address(user_data)

    def click_login_button(self):
        self.before_click("Log In button")
        self.page.locator(self.SUBMIT_BUTTON).first.click()
        self.after_page_load("Login clicked")

    @allure.step("Обробка адресного попапу")
    def handle_address_popup(self):
        """
        Handle the address suggestion popup after signup submission.

        Waits for the popup to appear before interacting with it. If the popup does
        not appear within 10 seconds, the method logs and continues without failing.
        After clicking the suggestion button, it waits for the popup to disappear.
        """
        popup_selector = (
            "button:has-text('Use as submitted'), "
            "button:has-text('Use Submitted'), "
            "button:has-text('Use Suggested')"
        )

        try:
            self.page.wait_for_selector(popup_selector, state="visible", timeout=10000)
        except Exception:
            logger.info("Address suggestion popup did not appear within 10 seconds; continuing without popup handling.")
            return

        popup_buttons = self.page.locator(popup_selector)
        visible_button = None

        for index in range(popup_buttons.count()):
            candidate = popup_buttons.nth(index)
            if candidate.is_visible():
                visible_button = candidate
                break

        if visible_button is None:
            logger.info("Address popup locator found but no visible button was available; continuing.")
            return

        self.before_click("Address suggestion popup button")
        visible_button.click()

        try:
            expect(visible_button).to_be_hidden(timeout=10000)
            self.after_page_load("Address popup closed")
        except Exception as e:
            logger.warning(f"Address popup did not disappear after click: {e}")
            raise

    @allure.step("Очікування завершення реєстрації")
    def wait_for_signup_completion(self) -> bool:
        """
        Wait for signup completion by verifying the authenticated user menu is visible.

        If the registration form is still visible, captures a screenshot and logs the
        current URL for diagnostics before returning False.
        """
        form_header = self.page.locator("h1:has-text('Create New ASME Account')")

        try:
            if form_header.count() and form_header.is_visible():
                logger.warning("Registration form is still visible before signup completion check.")
        except Exception:
            pass

        try:
            username = self.page.locator("a#username")
            expect(username).to_be_visible(timeout=60000)
            self.after_page_load("Signup completed")
            return True
        except Exception as e:
            screenshot = self.page.screenshot()
            allure.attach(
                screenshot,
                name="Signup completion failure",
                attachment_type=allure.attachment_type.PNG,
            )

            if form_header.count() and form_header.is_visible():
                logger.error("Signup form is still visible after submit; signup likely failed.")
            else:
                logger.error(f"Signup completion failed: {e}")

            logger.error(f"Current URL after signup attempt: {self.page.url}")
            return False