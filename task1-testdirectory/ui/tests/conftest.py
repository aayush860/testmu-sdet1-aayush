"""UI fixtures. The `page` fixture comes from the pytest-playwright plugin."""

import pytest

from pages.inventory_page import InventoryPage
from pages.login_page import LoginPage


@pytest.fixture
def login_page(page) -> LoginPage:
    return LoginPage(page).open()


@pytest.fixture
def inventory_page(page) -> InventoryPage:
    """Logged-in entry point for dashboard tests."""
    LoginPage(page).open().login("standard_user", "secret_sauce")
    return InventoryPage(page)
