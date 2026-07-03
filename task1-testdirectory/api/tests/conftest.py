"""API fixtures: client, session token, booking factory with cleanup."""

import pytest

from api_client import ApiClient

VALID_USERNAME = "admin"
VALID_PASSWORD = "password123"


@pytest.fixture(scope="session")
def api() -> ApiClient:
    return ApiClient()


@pytest.fixture(scope="session")
def token(api) -> str:
    response = api.create_token(VALID_USERNAME, VALID_PASSWORD)
    assert response.status_code == 200, "token setup failed"
    return response.json()["token"]


@pytest.fixture
def sample_booking() -> dict:
    return {
        "firstname": "Aayush",
        "lastname": "Tester",
        "totalprice": 250,
        "depositpaid": True,
        "bookingdates": {"checkin": "2026-08-01", "checkout": "2026-08-05"},
        "additionalneeds": "Breakfast",
    }


@pytest.fixture
def created_booking(api, sample_booking, token):
    """Creates a booking, yields (id, payload), deletes it afterwards."""
    response = api.create_booking(sample_booking)
    assert response.status_code == 200, "booking setup failed"
    booking_id = response.json()["bookingid"]

    yield booking_id, sample_booking

    api.delete_booking(booking_id, token)
