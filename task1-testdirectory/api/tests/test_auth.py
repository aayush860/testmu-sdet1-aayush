"""Auth endpoint tests — from the generated plan's Authentication section,
including the documented quirk: bad credentials return 200, not 401.
"""

import pytest

pytestmark = [pytest.mark.api]


@pytest.mark.p1
def test_01_valid_credentials_return_token(api):
    response = api.create_token("admin", "password123")

    assert response.status_code == 200
    token = response.json().get("token")
    assert token, "expected a non-empty token"


@pytest.mark.p1
@pytest.mark.quirk
@pytest.mark.parametrize(
    ("username", "password"),
    [
        ("wronguser", "password123"),
        ("admin", "wrongpass"),
        ("", "password123"),
        ("admin", ""),
    ],
    ids=["wrong_username", "wrong_password", "empty_username", "empty_password"],
)
def test_02_bad_credentials_return_200_with_reason(api, username, password):
    """Known quirk: /auth never returns 401 — bad creds give 200 + reason."""
    response = api.create_token(username, password)

    assert response.status_code == 200
    assert response.json() == {"reason": "Bad credentials"}
