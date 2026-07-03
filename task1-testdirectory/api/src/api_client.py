"""Single API client for the restful-booker suite.

api_contract.json is the registry of every endpoint (method + path) — one place
to see what APIs exist. Each public method below is an explicit, debuggable
one-liner that fetches its endpoint from the contract via _request(); no
dynamic dispatch magic.

Methods return raw requests.Response and never assert — status codes ARE the
behavior under test (quirks: 403 not 401, 405 not 404, 201 on delete).
"""

import json
from pathlib import Path

import requests

CONTRACT_PATH = Path(__file__).parent / "api_contract.json"


class ApiClient:
    def __init__(self, contract_path: Path = CONTRACT_PATH):
        contract = json.loads(Path(contract_path).read_text(encoding="utf-8"))
        self.base_url = contract["base_url"]
        self.endpoints = contract["endpoints"]
        self.session = requests.Session()
        self.session.headers.update(
            {"Content-Type": "application/json", "Accept": "application/json"}
        )
        # Last exchange, captured for the Task 3 failure explainer.
        self.last_request: dict = {}
        self.last_response: dict = {}

    def _request(self, endpoint_name: str, *, path_params: dict | None = None,
                 token: str | None = None, **kwargs) -> requests.Response:
        """Look up the endpoint in the contract and fire the request.
        token=None sends no auth header at all (for the 403 test paths)."""
        spec = self.endpoints[endpoint_name]
        url = self.base_url + spec["path"].format(**(path_params or {}))
        headers = {"Cookie": f"token={token}"} if token else {}
        response = self.session.request(spec["method"], url, headers=headers, **kwargs)

        # Stash the exchange so the Task 3 failure explainer can read it on failure.
        self.last_request = {
            "method": spec["method"],
            "url": url,
            "auth": "token attached" if token else "no auth header",
            "body": kwargs.get("json"),
            "params": kwargs.get("params"),
        }
        self.last_response = {
            "status_code": response.status_code,
            "body": response.text[:2000],
        }
        return response

    # -- auth ---------------------------------------------------------------

    def create_token(self, username: str, password: str) -> requests.Response:
        return self._request("create_token", json={"username": username, "password": password})

    # -- booking ------------------------------------------------------------

    def ping(self) -> requests.Response:
        return self._request("ping")

    def get_booking_ids(self, **filters) -> requests.Response:
        return self._request("get_booking_ids", params=filters or None)

    def get_booking(self, booking_id) -> requests.Response:
        return self._request("get_booking", path_params={"booking_id": booking_id})

    def create_booking(self, payload: dict) -> requests.Response:
        return self._request("create_booking", json=payload)

    def update_booking(self, booking_id, payload: dict, token: str | None = None) -> requests.Response:
        return self._request("update_booking", path_params={"booking_id": booking_id}, json=payload, token=token)

    def partial_update_booking(self, booking_id, payload: dict, token: str | None = None) -> requests.Response:
        return self._request("partial_update_booking", path_params={"booking_id": booking_id}, json=payload, token=token)

    def delete_booking(self, booking_id, token: str | None = None) -> requests.Response:
        return self._request("delete_booking", path_params={"booking_id": booking_id}, token=token)
