from playwright.sync_api import Page

from pages.base_page import BasePage


class InventoryPage(BasePage):
    URL = "https://www.saucedemo.com/inventory.html"

    def __init__(self, page: Page):
        super().__init__(page)
        self.title = page.locator("[data-test='title']")
        self.sort_select = page.locator("[data-test='product-sort-container']")
        self.item_names = page.locator(".inventory_item_name")
        self.item_prices = page.locator(".inventory_item_price")
        self.cart_badge = page.locator("[data-test='shopping-cart-badge']")
        self.cart_link = page.locator("[data-test='shopping-cart-link']")
        self.menu_button = page.locator("#react-burger-menu-btn")
        self.reset_link = page.locator("#reset_sidebar_link")
        self.logout_link = page.locator("#logout_sidebar_link")

    def sort_by(self, option_value: str):
        """option_value: az | za | lohi | hilo"""
        self.sort_select.select_option(option_value)

    def product_names(self) -> list[str]:
        return self.item_names.all_inner_texts()

    def product_prices(self) -> list[float]:
        return [float(p.removeprefix("$")) for p in self.item_prices.all_inner_texts()]

    def add_to_cart(self, product_slug: str):
        self.page.locator(f"[data-test='add-to-cart-{product_slug}']").click()

    def remove_from_cart(self, product_slug: str):
        self.page.locator(f"[data-test='remove-{product_slug}']").click()

    def cart_count(self) -> str:
        """Badge text, or '' when the badge is absent (empty cart)."""
        if self.cart_badge.count() == 0:
            return ""
        return self.cart_badge.inner_text()

    def open_menu(self):
        self.menu_button.click()

    def reset_app_state(self):
        self.open_menu()
        self.reset_link.click()
