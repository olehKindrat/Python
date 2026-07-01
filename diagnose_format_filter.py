from playwright.sync_api import Playwright, sync_playwright


def print_locator_info(page, name: str, selector: str) -> None:
    locator = page.locator(selector).first
    count = locator.count()
    visible = locator.is_visible() if count else False
    bbox = locator.bounding_box() if count else None
    print(f"{name}: selector='{selector}', count={count}, visible={visible}, bbox={bbox}")


def print_format_state(page, phase: str) -> None:
    format_locator = page.locator("#format").first
    class_attr = format_locator.get_attribute("class")
    visible = format_locator.is_visible()
    print(f"[{phase}] #format class='{class_attr}', visible={visible}")


def print_container_outer_html(page) -> None:
    parent_selectors = [
        "li[data-target='format']",
        "li.filters-toggle",
        "ul.filters",
        "div.filters",
        "div.filter-panel",
        "div.filter-section-container",
    ]
    for sel in parent_selectors:
        locator = page.locator(sel).first
        if locator.count() > 0:
            outer_html = locator.evaluate("el => el.outerHTML")
            print(f"outerHTML for '{sel}':\n{outer_html}\n")


def main(playwright: Playwright) -> None:
    browser = playwright.chromium.launch(headless=False, slow_mo=300)
    context = browser.new_context()
    page = context.new_page()

    url = "https://qa12.asme.org/codes-standards/find-codes-standards"
    print(f"Navigating to {url}")
    page.goto(url)

    try:
        page.wait_for_load_state("networkidle", timeout=30000)
        print("Page loaded: networkidle reached")
    except Exception as exc:
        print(f"Page did not reach networkidle before timeout: {exc}")
        print(f"Current URL: {page.url}")

    print("\nChecking known overlay candidates before clicking filter toggle:")
    overlay_selectors = [
        "#onetrust-banner-sdk",
        "#onetrust-consent-ui",
        ".cookie-consent",
        ".cookie-banner",
        ".cc-window",
        "header.sticky, header.fixed-top, .sticky, .fixed-top",
        "#accessibility, .accessibility-widget, .a11y, .a11y-widget",
        ".modal-backdrop, .modal, .overlay, .popup, .dialog, [role='dialog']",
    ]
    for selector in overlay_selectors:
        print_locator_info(page, "overlay candidate", selector)

    print("\nChecking filter toggle visibility and bounding box:")
    toggle_selector = "li[data-target='format'] span.arrow"
    print_locator_info(page, "filter_toggle", toggle_selector)
    filter_toggle = page.locator(toggle_selector).first
    if filter_toggle.count() > 0:
        bbox = filter_toggle.bounding_box()
        print(f"filter_toggle bounding_box={bbox}")
    else:
        print("filter_toggle not found on page")

    print("\nInitial format section state:")
    print_format_state(page, "before click")

    for variant_name, click_fn in [
        ("span.arrow click", lambda loc: loc.click()),
        ("li[data-target='format'] click", lambda loc: page.locator("li[data-target='format']").first.click()),
        ("dispatch_event click", lambda loc: loc.dispatch_event("click")),
    ]:
        print(f"\n=== Trying click variant: {variant_name} ===")
        if variant_name == "li[data-target='format'] click":
            selector = "li[data-target='format']"
            locator = page.locator(selector).first
            if locator.count() == 0:
                print(f"Locator {selector} not found")
                continue
        else:
            locator = filter_toggle
            if locator.count() == 0:
                print(f"Locator {toggle_selector} not found")
                continue

        try:
            click_fn(locator)
        except Exception as exc:
            print(f"Click variant '{variant_name}' raised: {exc}")

        page.wait_for_timeout(1200)
        print_format_state(page, f"after {variant_name}")

        current_class = page.locator("#format").first.get_attribute("class")
        if current_class and "d-none" not in current_class:
            print(f"SUCCESS: #format class no longer contains d-none after {variant_name}")
            break
        else:
            print(f"still hidden after {variant_name}")

    format_class = page.locator("#format").first.get_attribute("class")
    if format_class and "d-none" in format_class:
        print("\nNo variant opened the Format section. Dumping parent container outerHTML for diagnosis:")
        print_container_outer_html(page)

    print("\nFinished diagnostic script.")
    context.close()
    browser.close()


if __name__ == "__main__":
    with sync_playwright() as playwright:
        main(playwright)
