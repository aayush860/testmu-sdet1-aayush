"""Deliberately failing tests — demo input for the Task 3 Failure Explainer.

Each test fails for a DIFFERENT root cause so the LLM analysis has distinct
material to work with. Excluded from normal runs (pytest.ini: -m "not demo").

Run the demo:  pytest -m demo --html=report.html
"""

import pytest

pytestmark = [pytest.mark.api, pytest.mark.demo]


def test_demo_01_delete_booking_expects_200(api, sample_booking, token):
    """Failure cause: WRONG TEST EXPECTATION (quirk misunderstanding).
    This API answers 201 Created on a successful DELETE, not 200 — a test
    author unaware of the documented quirk would write exactly this assert."""
    booking_id = api.create_booking(sample_booking).json()["bookingid"]

    response = api.delete_booking(booking_id, token)

    assert response.status_code == 200


def test_demo_02_update_with_stale_token(api, created_booking):
    """Failure cause: AUTH / ENVIRONMENT problem.
    Simulates an expired or corrupted token — the API rejects the update
    with 403, while the test (unaware its auth is broken) expects success."""
    booking_id, payload = created_booking

    response = api.update_booking(booking_id, payload, token="deadbeefcafe1234")

    assert response.status_code == 200
