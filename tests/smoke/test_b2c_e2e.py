from pages.checkout_page import CheckoutPage
from pages.home_page import HomePage
from pages.signup_page import SignUpPage
from pages.product_page import ProductPage
from utils.helpers import generate_user


def test_signup(page):
    home = HomePage(page)
    signup = SignUpPage(page)
    product_page = ProductPage(page)
    checkout = CheckoutPage(page)

    home.open(home.URL)
    home.click_sign_up("Sign In/Create Account")
    signup.wait_for_page()
    signup.click_sign_up_button()

    signup.wait_for_registration_form()

    user = generate_user("US")
    signup.fill_form(user)

    signup.click_login_button()

    signup.handle_address_popup()

    completed = signup.wait_for_signup_completion()
    assert completed, "Signup did not complete — user element not visible after 60s"

    home.find_and_open_product(
        product_family="Codes & Standards",
        format="PDF",
    )

    product_page.add_product_to_cart()
    product_page.view_cart()

    checkout.proceed_to_checkout()

    print("\n" + "=" * 60)
    print("SIGNUP COMPLETED - USER CREDENTIALS")
    print("=" * 60)
    print(f"Email:      {user['email']}")
    print(f"Password:   {user['password']}")
    print(f"First Name: {user['first_name']}")
    print(f"Last Name:  {user['last_name']}")
    print(f"Phone:      {user['phone']}")
    print(f"Address:    {user['address_line_1']}")
    print(f"City:       {user['city']}")
    print(f"State:      {user['state']}")
    print(f"ZIP Code:   {user['zip_code']}")
    print("=" * 60 + "\n")