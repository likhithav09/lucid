import os
from typing import Dict, List, Optional

import pytest  # type: ignore
import requests

# Service endpoints
BASE_URL = os.getenv("CART_OFFER_BASE_URL", "http://localhost:9001")
MOCKSERVER_URL = os.getenv("MOCKSERVER_URL", "http://localhost:1080")

OFFERS_ENDPOINT = f"{BASE_URL}/api/v1/offer"
APPLY_ENDPOINT = f"{BASE_URL}/api/v1/cart/apply_offer"
MOCK_EXPECTATION_ENDPOINT = f"{MOCKSERVER_URL}/mockserver/expectation"
MOCK_RESET_ENDPOINT = f"{MOCKSERVER_URL}/mockserver/reset"


def _ensure_endpoint_reachable(url: str) -> None:
    """Fail with pytest.skip when a dependent service is not reachable."""
    try:
        requests.get(url, timeout=2)
    except requests.RequestException as exc:
        pytest.skip(f"Service not reachable at {url}: {exc}")


@pytest.fixture(scope="session", autouse=True)
def ensure_services_available():
    """Skip the suite early when either MockServer or the cart app is down."""
    _ensure_endpoint_reachable(MOCKSERVER_URL)
    _ensure_endpoint_reachable(BASE_URL)
    return True


@pytest.fixture(autouse=True)
def reset_mockserver():
    """Reset MockServer between tests to avoid leaked expectations."""
    requests.put(MOCK_RESET_ENDPOINT, timeout=2)
    yield
    requests.put(MOCK_RESET_ENDPOINT, timeout=2)


def _set_user_segment_expectation(
    user_id: int, body: str, status: int = 200, delay_ms: int = 0
) -> None:
    """Helper to set MockServer expectations for user segment endpoint."""
    expectation = {
        "httpRequest": {
            "method": "GET",
            "path": "/api/v1/user_segment",
            "queryStringParameters": {"user_id": [str(user_id)]},
        },
        "httpResponse": {
            "statusCode": status,
            "body": body,
        },
    }
    if delay_ms > 0:
        expectation["httpResponse"]["delay"] = {"timeUnit": "MILLISECONDS", "value": delay_ms}

    resp = requests.put(MOCK_EXPECTATION_ENDPOINT, json=expectation, timeout=2)
    resp.raise_for_status()


def set_user_segment(user_id: int, segment: str) -> None:
    """Set a valid segment for a user."""
    _set_user_segment_expectation(user_id, f'{{"segment": "{segment.strip().lower()}"}}')


def set_user_segment_error(user_id: int, status_code: int = 500) -> None:
    """Configure MockServer to return an error for the segment lookup."""
    _set_user_segment_expectation(user_id, "{}", status=status_code)


def set_user_segment_null(user_id: int) -> None:
    """Configure MockServer to return a null segment field."""
    _set_user_segment_expectation(user_id, '{"segment": null}')


def set_user_segment_timeout(user_id: int, delay_ms: int = 1500) -> None:
    """Configure MockServer to delay the response to emulate a timeout."""
    # Ensure delay < requests timeout to avoid test failures
    _set_user_segment_expectation(user_id, '{"segment": "timeout"}', delay_ms=delay_ms)


def add_offer(
    restaurant_id: int, offer_type: str, offer_value: int, segments: List[str]
) -> None:
    payload = {
        "restaurant_id": restaurant_id,
        "offer_type": offer_type,
        "offer_value": offer_value,
        "customer_segment": [s.strip().lower() for s in segments],
    }
    resp = requests.post(OFFERS_ENDPOINT, json=payload, timeout=2)
    resp.raise_for_status()


def add_offer_raw(payload: Dict, expected_status: int = 200) -> requests.Response:
    """Send an offer payload without raising, asserting the expected status."""
    if "customer_segment" in payload:
        payload["customer_segment"] = [
            s.strip().lower() for s in payload["customer_segment"]
        ]
    resp = requests.post(OFFERS_ENDPOINT, json=payload, timeout=2)
    assert (
        resp.status_code == expected_status
    ), f"add_offer_raw expected {expected_status}, got {resp.status_code}: {resp.text}"
    return resp


def apply_offer(cart_value: int, user_id: int, restaurant_id: int) -> int:
    payload = {
        "cart_value": cart_value,
        "user_id": user_id,
        "restaurant_id": restaurant_id,
    }
    resp = requests.post(APPLY_ENDPOINT, json=payload, timeout=2)
    resp.raise_for_status()
    return resp.json()["cart_value"]


def apply_offer_raw(payload: Dict, expected_status: int = 200) -> requests.Response:
    """Call apply_offer without raising, asserting the status for validation tests."""
    resp = requests.post(APPLY_ENDPOINT, json=payload, timeout=2)
    assert (
        resp.status_code == expected_status
    ), f"apply_offer_raw expected {expected_status}, got {resp.status_code}: {resp.text}"
    return resp
