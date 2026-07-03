"""Deliberately failing tests — demo input for the Task 3 Failure Explainer.

Each test fails for a DIFFERENT root cause so the LLM analysis has distinct
material to work with. Excluded from normal runs (pytest.ini: -m "not demo").

Run the demo:  pytest -m demo --html=report.html
"""

import pytest
from playwright.sync_api import expect

pytestmark = [pytest.mark.ui, pytest.mark.demo]


def test_demo_01_products_title_broken_locator(login_page, page):
    """Failure cause: BROKEN LOCATOR (test bug).
    '#products-title' does not exist on the inventory page — the real element
    is [data-test='title']. Classic stale/guessed selector."""
    login_page.login("standard_user", "secret_sauce")

    expect(page.locator("#products-title")).to_be_visible()


def test_demo_02_locked_out_user_expected_to_login(login_page, page):
    """Failure cause: WRONG ASSUMPTION ABOUT APP BEHAVIOR.
    locked_out_user can never log in — the app shows a lockout error banner,
    but the test expects a successful landing on the inventory page."""
    login_page.login("locked_out_user", "secret_sauce")

    expect(page).to_have_url("https://www.saucedemo.com/inventory.html")
