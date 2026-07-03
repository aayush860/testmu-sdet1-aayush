"""Login page tests — implements the executable subset of the generated plan
(results/revisedtestplan_ui-*.txt). Non-executable gap cases (forgot password,
session expiry, brute-force) are documented there, not faked here.

Parametrize data lives in ui/data/*.json.
"""

import pytest
from playwright.sync_api import expect

from data_loader import load_data

INVALID_LOGINS = [
    pytest.param(row["username"], row["password"], row["expected_error"], id=row["id"])
    for row in load_data("invalid_logins.json")
]

WHITESPACE_CREDENTIALS = [
    pytest.param(row["username"], row["password"], row["expected_error"], id=row["id"])
    for row in load_data("whitespace_credentials.json")
]


@pytest.mark.ui
@pytest.mark.p1
def test_01_standard_user_login_lands_on_inventory(login_page, page):
    login_page.login("standard_user", "secret_sauce")

    expect(page).to_have_url("https://www.saucedemo.com/inventory.html")
    expect(page.locator("[data-test='title']")).to_have_text("Products")


@pytest.mark.ui
@pytest.mark.p1
@pytest.mark.parametrize(("username", "password", "expected_error"), INVALID_LOGINS)
def test_02_invalid_login_shows_exact_error(login_page, username, password, expected_error):
    login_page.login(username, password)

    expect(login_page.error_banner).to_have_text(expected_error)


@pytest.mark.ui
@pytest.mark.p2
@pytest.mark.parametrize(("username", "password", "expected_error"), WHITESPACE_CREDENTIALS)
def test_03_whitespace_padded_credentials_rejected(login_page, username, password, expected_error):
    login_page.login(username, password)

    expect(login_page.error_banner).to_have_text(expected_error)


@pytest.mark.ui
@pytest.mark.p1
def test_04_problem_user_logs_in_but_images_broken(login_page, page):
    login_page.login("problem_user", "secret_sauce")

    expect(page).to_have_url("https://www.saucedemo.com/inventory.html")
    first_image = page.locator(".inventory_item_img img").first
    assert "sl-404" in first_image.get_attribute("src"), (
        "problem_user should see the broken-image placeholder"
    )
