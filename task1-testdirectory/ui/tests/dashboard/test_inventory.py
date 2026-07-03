"""Inventory ("dashboard") tests — executable subset of the generated plan.

Product list lives in ui/data/products.json.
"""

import pytest

from data_loader import load_data

ALL_PRODUCTS = load_data("products.json")


@pytest.mark.ui
@pytest.mark.p1
def test_01_all_six_products_displayed(inventory_page):
    assert sorted(inventory_page.product_names()) == sorted(ALL_PRODUCTS)


@pytest.mark.ui
@pytest.mark.p1
def test_02_sort_name_a_to_z(inventory_page):
    inventory_page.sort_by("az")
    names = inventory_page.product_names()
    assert names == sorted(names)


@pytest.mark.ui
@pytest.mark.p1
def test_03_sort_name_z_to_a(inventory_page):
    inventory_page.sort_by("za")
    names = inventory_page.product_names()
    assert names == sorted(names, reverse=True)


@pytest.mark.ui
@pytest.mark.p1
def test_04_sort_price_low_to_high(inventory_page):
    inventory_page.sort_by("lohi")
    prices = inventory_page.product_prices()
    assert prices == sorted(prices)


@pytest.mark.ui
@pytest.mark.p1
def test_05_sort_price_high_to_low(inventory_page):
    inventory_page.sort_by("hilo")
    prices = inventory_page.product_prices()
    assert prices == sorted(prices, reverse=True)


@pytest.mark.ui
@pytest.mark.p1
def test_06_add_and_remove_updates_cart_badge(inventory_page):
    inventory_page.add_to_cart("sauce-labs-backpack")
    assert inventory_page.cart_count() == "1"

    inventory_page.add_to_cart("sauce-labs-bike-light")
    assert inventory_page.cart_count() == "2"

    inventory_page.remove_from_cart("sauce-labs-backpack")
    assert inventory_page.cart_count() == "1"


@pytest.mark.ui
@pytest.mark.p1
def test_07_reset_app_state_empties_cart(inventory_page):
    inventory_page.add_to_cart("sauce-labs-backpack")
    assert inventory_page.cart_count() == "1"

    inventory_page.reset_app_state()
    assert inventory_page.cart_count() == ""
