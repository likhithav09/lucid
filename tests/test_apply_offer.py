import pytest  # type: ignore

from helpers import (
    add_offer,
    add_offer_raw,
    apply_offer_raw,
    reset_mockserver,  # noqa: F401 - used as fixture
    set_user_segment,
    set_user_segment_error,
    set_user_segment_null,
    set_user_segment_timeout,
    ensure_services_available,  # noqa: F401 - used as fixture
)


APPLY_CASES = [
    {
        "id": "TC01",
        "user_id": 1,
        "segment": "p1",
        "offers": [
            {"restaurant_id": 101, "offer_type": "FLATX", "offer_value": 10, "segments": ["p1"]}
        ],
        "apply_payload": {"cart_value": 200, "user_id": 1, "restaurant_id": 101},
        "expected_cart_value": 190,
    },
    {
        "id": "TC02",
        "user_id": 2,
        "segment": "p2",
        "offers": [
            {
                "restaurant_id": 102,
                "offer_type": "FLATX_PERCENT",
                "offer_value": 10,
                "segments": ["p2"],
            }
        ],
        "apply_payload": {"cart_value": 200, "user_id": 2, "restaurant_id": 102},
        "expected_cart_value": 180,
    },
    {
        "id": "TC03",
        "user_id": 3,
        "segment": "p3",
        "offers": [],
        "apply_payload": {"cart_value": 250, "user_id": 3, "restaurant_id": 9999},
        "expected_cart_value": 250,
    },
    {
        "id": "TC04",
        "user_id": 4,
        "segment": "p1",
        "offers": [
            {"restaurant_id": 103, "offer_type": "FLATX", "offer_value": 20, "segments": ["p2"]}
        ],
        "apply_payload": {"cart_value": 200, "user_id": 4, "restaurant_id": 103},
        "expected_cart_value": 200,
    },
    {
        "id": "TC05",
        "user_id": 5,
        "segment": "p2",
        "offers": [
            {"restaurant_id": 104, "offer_type": "FLATX", "offer_value": 15, "segments": ["p1", "p2"]}
        ],
        "apply_payload": {"cart_value": 200, "user_id": 5, "restaurant_id": 104},
        "expected_cart_value": 185,
    },
    {
        "id": "TC06",
        "user_id": 6,
        "segment": "p1",
        "offers": [
            {"restaurant_id": 105, "offer_type": "FLATX", "offer_value": 10, "segments": ["p1"]},
            {
                "restaurant_id": 105,
                "offer_type": "FLATX_PERCENT",
                "offer_value": 20,
                "segments": ["p1"],
            },
        ],
        "apply_payload": {"cart_value": 200, "user_id": 6, "restaurant_id": 105},
        "expected_cart_value": 190,
    },
    {
        "id": "TC07",
        "user_id": 8,
        "segment_error": 504,
        "offers": [
            {"restaurant_id": 107, "offer_type": "FLATX", "offer_value": 10, "segments": ["p3"]}
        ],
        "apply_payload": {"cart_value": 200, "user_id": 8, "restaurant_id": 107},
        "expected_cart_value": 200,
    },
    {
        "id": "TC08",
        "user_id": 9,
        "segment": "p2",
        "offers": [
            {"restaurant_id": 108, "offer_type": "FLATX_PERCENT", "offer_value": 50, "segments": ["p2"]}
        ],
        "apply_payload": {"cart_value": 5000, "user_id": 9, "restaurant_id": 108},
        "expected_cart_value": 2500,
    },
    {
        "id": "TC09",
        "user_id": 11,
        "segment": "p1",
        "offers": [
            {"restaurant_id": 110, "offer_type": "FLATX", "offer_value": 50, "segments": ["p1"]}
        ],
        "apply_payload": {"cart_value": 50, "user_id": 11, "restaurant_id": 110},
        "expected_cart_value": 0,
    },
    {
        "id": "TC10",
        "user_id": 14,
        "segment": "p2",
        "offers": [
            {"restaurant_id": 113, "offer_type": "FLATX_PERCENT", "offer_value": 100, "segments": ["p2"]}
        ],
        "apply_payload": {"cart_value": 120, "user_id": 14, "restaurant_id": 113},
        "expected_cart_value": 0,
    },
    {
        "id": "TC11",
        "user_id": 15,
        "segment": "p1",
        "offers": [
            {"restaurant_id": 114, "offer_type": "FLATX_PERCENT", "offer_value": 0, "segments": ["p1"]}
        ],
        "apply_payload": {"cart_value": 200, "user_id": 15, "restaurant_id": 114},
        "expected_cart_value": 200,
    },
    {
        "id": "TC12",
        "user_id": 18,
        "segment": "p2",
        "offers": [
            {"restaurant_id": 117, "offer_type": "FLATX", "offer_value": 20, "segments": ["p2"]},
            {"restaurant_id": 118, "offer_type": "FLATX", "offer_value": 50, "segments": ["p2"]},
        ],
        "apply_payload": {"cart_value": 180, "user_id": 18, "restaurant_id": 117},
        "expected_cart_value": 160,
    },
    {
        "id": "TC13",
        "user_id": 21,
        "segment": "P1",
        "offers": [
            {"restaurant_id": 120, "offer_type": "FLATX", "offer_value": 15, "segments": ["p1"]}
        ],
        "apply_payload": {"cart_value": 200, "user_id": 21, "restaurant_id": 120},
        "expected_cart_value": 185,
    },
    {
        "id": "TC14",
        "user_id": 24,
        "segment": "p3",
        "offers": [
            {"restaurant_id": 123, "offer_type": "FLATX", "offer_value": 20, "segments": ["p3"]}
        ],
        "apply_payload": {"cart_value": 220, "user_id": 24, "restaurant_id": 123},
        "expected_cart_value": 200,
        "repeat": 2,
    },
    {
        "id": "TC15",
        "user_id": 25,
        "segment_null": True,
        "offers": [
            {"restaurant_id": 124, "offer_type": "FLATX", "offer_value": 10, "segments": ["p3"]}
        ],
        "apply_payload": {"cart_value": 200, "user_id": 25, "restaurant_id": 124},
        "expected_cart_value": 200,
    },
    {
        "id": "TC16",
        "user_id": 26,
        "segment_error": 500,
        "offers": [
            {"restaurant_id": 125, "offer_type": "FLATX", "offer_value": 10, "segments": ["p3"]}
        ],
        "apply_payload": {"cart_value": 200, "user_id": 26, "restaurant_id": 125},
        "expected_cart_value": 200,
    },
    {
        "id": "TC17",
        "user_id": 29,
        "segment": "p1",
        "offers": [
            {"restaurant_id": 128, "offer_type": "FLATX_PERCENT", "offer_value": 33, "segments": ["p1"]}
        ],
        "apply_payload": {"cart_value": 200, "user_id": 29, "restaurant_id": 128},
        "expected_cart_value": 134,
    },
    {
        "id": "TC18",
        "user_id": 30,
        "segment": "p3",
        "offers": [
            {"restaurant_id": 129, "offer_type": "FLATX", "offer_value": 30, "segments": ["p2", "p3"]}
        ],
        "apply_payload": {"cart_value": 200, "user_id": 30, "restaurant_id": 129},
        "expected_cart_value": 170,
    },
    {
        "id": "TC19",
        "user_id": 35,
        "segment": "p2",
        "offers": [
            {"restaurant_id": 134, "offer_type": "FLATX_PERCENT", "offer_value": 50, "segments": ["p2"]}
        ],
        "apply_payload": {"cart_value": 0, "user_id": 35, "restaurant_id": 134},
        "expected_cart_value": 0,
    },
    {
        "id": "TC20",
        "user_id": 36,
        "segment": "p3",
        "offers": [
            {"restaurant_id": 135, "offer_type": "FLATX_PERCENT", "offer_value": 17, "segments": ["p3"]}
        ],
        "apply_payload": {"cart_value": 375, "user_id": 36, "restaurant_id": 135},
        "expected_cart_value": 311,
    },
    {
        "id": "TC21",
        "user_id": 38,
        "segment": "p2",
        "offers": [
            {"restaurant_id": 137, "offer_type": "FLATX_PERCENT", "offer_value": 20, "segments": ["p1"]},
            {"restaurant_id": 137, "offer_type": "FLATX_PERCENT", "offer_value": 10, "segments": ["p2"]},
        ],
        "apply_payload": {"cart_value": 300, "user_id": 38, "restaurant_id": 137},
        "expected_cart_value": 270,
    },
    {
        "id": "TC23",
        "user_id": 40,
        "segment": "p1",
        "offers": [
            {"restaurant_id": 140, "offer_type": "FLATX", "offer_value": 250, "segments": ["p1"]}
        ],
        "apply_payload": {"cart_value": 200, "user_id": 40, "restaurant_id": 140},
        "expected_cart_value": -50,
    },
    {
        "id": "TC24",
        "user_id": 41,
        "segment": "p2",
        "offers": [
            {"restaurant_id": 141, "offer_type": "FLATX_PERCENT", "offer_value": 99, "segments": ["p2"]}
        ],
        "apply_payload": {"cart_value": 1000, "user_id": 41, "restaurant_id": 141},
        "expected_cart_value": 10,
    },
    {
        "id": "TC25",
        "user_id": 42,
        "segment": "p3",
        "offers": [
            {"restaurant_id": 142, "offer_type": "FLATX_PERCENT", "offer_value": 1, "segments": ["p3"]}
        ],
        "apply_payload": {"cart_value": 1000, "user_id": 42, "restaurant_id": 142},
        "expected_cart_value": 990,
    },
    {
        "id": "TC26",
        "user_id": 43,
        "segment": "p1",
        "offers": [
            {"restaurant_id": 143, "offer_type": "FLATX", "offer_value": 5, "segments": ["p1"]}
        ],
        "apply_payload": {"cart_value": 1, "user_id": 43, "restaurant_id": 143},
        "expected_cart_value": -4,
    },
    {
        "id": "TC27",
        "user_id": 44,
        "segment": "p2",
        "offers": [
            {"restaurant_id": 144, "offer_type": "FLATX", "offer_value": 100, "segments": ["p2"]}
        ],
        "apply_payload": {"cart_value": 1000000, "user_id": 44, "restaurant_id": 144},
        "expected_cart_value": 999900,
    },
    {
        "id": "TC28",
        "user_id": 45,
        "segment": "p3",
        "offers": [
            {"restaurant_id": 145, "offer_type": "FLATX_PERCENT", "offer_value": 25, "segments": ["p3"]}
        ],
        "apply_payload": {"cart_value": 1000000, "user_id": 45, "restaurant_id": 145},
        "expected_cart_value": 750000,
    },
    {
        "id": "TC29",
        "user_id": 46,
        "segment": "p1",
        "offers": [
            {"restaurant_id": 146, "offer_type": "FLATX", "offer_value": 10, "segments": ["p1", "p2", "p3"]}
        ],
        "apply_payload": {"cart_value": 200, "user_id": 46, "restaurant_id": 146},
        "expected_cart_value": 190,
    },
    {
        "id": "TC30",
        "user_id": 47,
        "segment": "p2",
        "offers": [
            {"restaurant_id": 147, "offer_type": "FLATX_PERCENT", "offer_value": 15, "segments": ["p1", "p2", "p3"]}
        ],
        "apply_payload": {"cart_value": 200, "user_id": 47, "restaurant_id": 147},
        "expected_cart_value": 170,
    },
    {
        "id": "TC31",
        "user_id": 48,
        "segment_timeout": True,
        "offers": [
            {"restaurant_id": 148, "offer_type": "FLATX", "offer_value": 10, "segments": ["p1"]}
        ],
        "apply_payload": {"cart_value": 200, "user_id": 48, "restaurant_id": 148},
        "expected_cart_value": 200,
    },
    {
        "id": "TC32",
        "user_id": 49,
        "segment_error": 404,
        "offers": [
            {"restaurant_id": 149, "offer_type": "FLATX", "offer_value": 10, "segments": ["p2"]}
        ],
        "apply_payload": {"cart_value": 200, "user_id": 49, "restaurant_id": 149},
        "expected_cart_value": 200,
    },
    {
        "id": "TC33",
        "user_id": 50,
        "segment_error": 403,
        "offers": [
            {"restaurant_id": 150, "offer_type": "FLATX", "offer_value": 10, "segments": ["p3"]}
        ],
        "apply_payload": {"cart_value": 200, "user_id": 50, "restaurant_id": 150},
        "expected_cart_value": 200,
    },
    {
        "id": "TC34",
        "user_id": 51,
        "segment": "P2",
        "offers": [
            {"restaurant_id": 151, "offer_type": "FLATX", "offer_value": 25, "segments": ["p2"]}
        ],
        "apply_payload": {"cart_value": 200, "user_id": 51, "restaurant_id": 151},
        "expected_cart_value": 175,
    },
    {
        "id": "TC35",
        "user_id": 52,
        "segment": "P3",
        "offers": [
            {"restaurant_id": 152, "offer_type": "FLATX_PERCENT", "offer_value": 30, "segments": ["P3"]}
        ],
        "apply_payload": {"cart_value": 200, "user_id": 52, "restaurant_id": 152},
        "expected_cart_value": 140,
    },
    {
        "id": "TC36",
        "user_id": 53,
        "segment": "p1",
        "offers": [
            {"restaurant_id": 153, "offer_type": "FLATX", "offer_value": 1, "segments": ["p1"]}
        ],
        "apply_payload": {"cart_value": 200, "user_id": 53, "restaurant_id": 153},
        "expected_cart_value": 199,
    },
    {
        "id": "TC37",
        "user_id": 54,
        "segment": "p2",
        "offers": [
            {"restaurant_id": 154, "offer_type": "FLATX_PERCENT", "offer_value": 5, "segments": ["p2"]}
        ],
        "apply_payload": {"cart_value": 199, "user_id": 54, "restaurant_id": 154},
        "expected_cart_value": 189,
    },
    {
        "id": "TC38",
        "user_id": 55,
        "segment": "p3",
        "offers": [
            {"restaurant_id": 155, "offer_type": "FLATX", "offer_value": 50, "segments": ["p3"]},
            {"restaurant_id": 156, "offer_type": "FLATX", "offer_value": 30, "segments": ["p3"]},
        ],
        "apply_payload": {"cart_value": 200, "user_id": 55, "restaurant_id": 155},
        "expected_cart_value": 150,
    },
    {
        "id": "TC39",
        "user_id": 56,
        "segment": "p1",
        "offers": [
            {"restaurant_id": 157, "offer_type": "FLATX_PERCENT", "offer_value": 75, "segments": ["p1"]}
        ],
        "apply_payload": {"cart_value": 100, "user_id": 56, "restaurant_id": 157},
        "expected_cart_value": 25,
    },
    {
        "id": "TC40",
        "user_id": 57,
        "segment": "p2",
        "offers": [
            {"restaurant_id": 158, "offer_type": "FLATX", "offer_value": 199, "segments": ["p2"]}
        ],
        "apply_payload": {"cart_value": 200, "user_id": 57, "restaurant_id": 158},
        "expected_cart_value": 1,
    },
    {
        "id": "TC41",
        "user_id": 58,
        "segment": "p3",
        "offers": [
            {"restaurant_id": 159, "offer_type": "FLATX_PERCENT", "offer_value": 50, "segments": ["p3"]}
        ],
        "apply_payload": {"cart_value": 1, "user_id": 58, "restaurant_id": 159},
        "expected_cart_value": 0,
    },
    {
        "id": "TC42",
        "user_id": 59,
        "segment": "p1",
        "offers": [
            {"restaurant_id": 160, "offer_type": "FLATX", "offer_value": 10, "segments": ["p1"]}
        ],
        "apply_payload": {"cart_value": 200, "user_id": 59, "restaurant_id": 160},
        "expected_cart_value": 190,
        "repeat": 3,
    },
    {
        "id": "TC43",
        "user_id": 60,
        "segment": "p2",
        "offers": [
            {"restaurant_id": 161, "offer_type": "FLATX_PERCENT", "offer_value": 12, "segments": ["p2"]}
        ],
        "apply_payload": {"cart_value": 333, "user_id": 60, "restaurant_id": 161},
        "expected_cart_value": 293,
    },
    {
        "id": "TC44",
        "user_id": 61,
        "segment": "p3",
        "offers": [
            {"restaurant_id": 162, "offer_type": "FLATX", "offer_value": 25, "segments": ["p1", "p2", "p3"]},
            {"restaurant_id": 163, "offer_type": "FLATX", "offer_value": 15, "segments": ["p3"]},
        ],
        "apply_payload": {"cart_value": 200, "user_id": 61, "restaurant_id": 162},
        "expected_cart_value": 175,
    },
    {
        "id": "TC45",
        "user_id": 62,
        "segment": "p1",
        "offers": [
            {"restaurant_id": 164, "offer_type": "FLATX_PERCENT", "offer_value": 45, "segments": ["p1"]}
        ],
        "apply_payload": {"cart_value": 1000, "user_id": 62, "restaurant_id": 164},
        "expected_cart_value": 550,
    },
]


@pytest.mark.parametrize("case", APPLY_CASES, ids=lambda c: c["id"])
def test_apply_offer_matrix(case):
    """Covers business expectations from test_cases.csv for apply_offer."""
    user_id = case["apply_payload"]["user_id"]

    if case.get("segment"):
        set_user_segment(user_id, case["segment"])
    if case.get("segment_override"):
        set_user_segment(user_id, case["segment_override"])
    if case.get("segment_error"):
        set_user_segment_error(user_id, case["segment_error"])
    if case.get("segment_null"):
        set_user_segment_null(user_id)
    if case.get("segment_timeout"):
        set_user_segment_timeout(user_id)

    for offer in case.get("offers", []):
        add_offer(
            restaurant_id=offer["restaurant_id"],
            offer_type=offer["offer_type"],
            offer_value=offer["offer_value"],
            segments=offer["segments"],
        )

    repeat = case.get("repeat", 1)
    expected_status = case.get("expected_status", 200)
    for _ in range(repeat):
        response = apply_offer_raw(case["apply_payload"], expected_status=expected_status)
        if expected_status == 200:
            assert (
                response.json()["cart_value"] == case["expected_cart_value"]
            ), f"{case['id']} cart_value mismatch"


ADD_VALIDATION_CASES = [
    ("TC56", {"restaurant_id": 172, "offer_type": "FLATX", "offer_value": 10, "customer_segment": ["p1"]}, 200),
    ("TC57", {"restaurant_id": "invalid", "offer_type": "FLATX", "offer_value": 10, "customer_segment": ["p1"]}, 400),
]


@pytest.mark.parametrize("case_id,payload,expected_status", ADD_VALIDATION_CASES, ids=lambda c: c)
def test_add_offer_validation(case_id, payload, expected_status):
    """Validation scenarios for add_offer endpoint."""
    add_offer_raw(payload, expected_status=expected_status)


APPLY_VALIDATION_CASES = [
    ("TC22", {"cart_value": "abc", "user_id": 40, "restaurant_id": 139}, 400),
    ("TC47", {"cart_value": 200, "user_id": "invalid", "restaurant_id": 166}, 400),
    ("TC48", {"cart_value": 200, "user_id": 64, "restaurant_id": "invalid"}, 400),
]


@pytest.mark.parametrize("case_id,payload,expected_status", APPLY_VALIDATION_CASES, ids=lambda c: c)
def test_apply_offer_validation(case_id, payload, expected_status):
    """Validation scenarios for apply_offer endpoint."""
    apply_offer_raw(payload, expected_status=expected_status)

