"""Response schema consistency tests — from the generated plan's
'Response schema consistency checks across all endpoints' cases.

Each test is one jsonschema.validate() call: field names, types, and nesting
checked in one shot. Raises ValidationError (fails the test) on any drift.
"""

import pytest
from jsonschema import validate

from response_schemas import (
    BOOKING_IDS_SCHEMA,
    BOOKING_SCHEMA,
    CREATE_BOOKING_RESPONSE_SCHEMA,
)

pytestmark = [pytest.mark.api]


@pytest.mark.p1
def test_01_create_booking_response_matches_schema(api, sample_booking, token):
    response = api.create_booking(sample_booking)
    assert response.status_code == 200

    body = response.json()
    validate(instance=body, schema=CREATE_BOOKING_RESPONSE_SCHEMA)

    api.delete_booking(body["bookingid"], token)


@pytest.mark.p1
def test_02_get_booking_response_matches_schema(api, created_booking):
    booking_id, _ = created_booking

    response = api.get_booking(booking_id)
    assert response.status_code == 200

    validate(instance=response.json(), schema=BOOKING_SCHEMA)


@pytest.mark.p1
def test_03_booking_ids_list_matches_schema(api):
    response = api.get_booking_ids()
    assert response.status_code == 200

    validate(instance=response.json(), schema=BOOKING_IDS_SCHEMA)


@pytest.mark.p1
def test_04_update_response_schema_consistent_with_get(api, created_booking, token):
    """PUT's echoed body must have the same shape GET returns."""
    booking_id, payload = created_booking

    response = api.update_booking(booking_id, payload, token)
    assert response.status_code == 200

    validate(instance=response.json(), schema=BOOKING_SCHEMA)
