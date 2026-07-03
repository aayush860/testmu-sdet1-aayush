"""Booking CRUD tests — executable subset of the generated plan, including
the documented status-code quirks (201 on delete, 405 on missing id, 403 on
missing auth).
"""

import pytest

pytestmark = [pytest.mark.api]


@pytest.mark.p1
@pytest.mark.quirk
def test_01_ping_returns_201(api):
    """Known quirk: health check returns 201 Created, not 200."""
    assert api.ping().status_code == 201


@pytest.mark.p1
def test_02_create_booking_echoes_payload(api, sample_booking, token):
    response = api.create_booking(sample_booking)

    assert response.status_code == 200
    body = response.json()
    assert isinstance(body.get("bookingid"), int)
    assert body["booking"] == sample_booking

    api.delete_booking(body["bookingid"], token)


@pytest.mark.p1
def test_03_get_existing_booking_returns_full_object(api, created_booking):
    booking_id, payload = created_booking

    response = api.get_booking(booking_id)

    assert response.status_code == 200
    assert response.json() == payload


@pytest.mark.p1
def test_04_get_nonexistent_booking_returns_404(api):
    assert api.get_booking(99999999).status_code == 404


@pytest.mark.p1
def test_05_get_all_booking_ids(api):
    response = api.get_booking_ids()

    assert response.status_code == 200
    ids = response.json()
    assert isinstance(ids, list)
    assert all("bookingid" in item for item in ids)


@pytest.mark.p1
def test_06_filter_by_nonexistent_firstname_returns_empty(api):
    response = api.get_booking_ids(firstname="NoSuchPersonEver12345")

    assert response.status_code == 200
    assert response.json() == []


@pytest.mark.p1
def test_07_update_booking_with_token(api, created_booking, token):
    booking_id, payload = created_booking
    updated = {**payload, "firstname": "Updated", "totalprice": 999}

    response = api.update_booking(booking_id, updated, token)

    assert response.status_code == 200
    assert response.json() == updated


@pytest.mark.p1
def test_08_update_without_auth_returns_403(api, created_booking):
    booking_id, payload = created_booking

    response = api.update_booking(booking_id, payload, token=None)

    assert response.status_code == 403


@pytest.mark.p1
def test_09_patch_single_field(api, created_booking, token):
    booking_id, payload = created_booking

    response = api.partial_update_booking(
        booking_id, {"firstname": "Patched"}, token
    )

    assert response.status_code == 200
    assert response.json() == {**payload, "firstname": "Patched"}


@pytest.mark.p1
@pytest.mark.quirk
def test_10_delete_returns_201_then_405_on_repeat(api, sample_booking, token):
    """Known quirks: successful DELETE answers 201 Created; deleting the same
    (now missing) id answers 405 Method Not Allowed, not 404."""
    booking_id = api.create_booking(sample_booking).json()["bookingid"]

    first_delete = api.delete_booking(booking_id, token)
    assert first_delete.status_code == 201

    second_delete = api.delete_booking(booking_id, token)
    assert second_delete.status_code == 405


@pytest.mark.p1
def test_11_delete_without_auth_returns_403(api, created_booking):
    booking_id, _ = created_booking

    response = api.delete_booking(booking_id, token=None)

    assert response.status_code == 403
