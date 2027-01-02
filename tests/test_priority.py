"""The expected priorities are written out from kb/*/10-escalation-and-complaints.md."""

from datetime import date

import pytest

from app.tools import CATEGORIES, ToolError, open_ticket

TODAY = date(2027, 1, 10)
EXPECTED = {
    "safety_or_vulnerable": "urgent",
    "legal_or_media": "urgent",
    "cancellation": "high",
    "banking_change": "high",
    "failed_verification": "high",
    "claim_dispute": "high",
    "complaint": "high",
    "refund": "high",
    "add_driver_or_vehicle": "normal",
    "billing": "normal",
    "coverage_change": "normal",
    "human_requested": "normal",
    "third_party_access": "normal",
    "other": "normal",
}
SUMMARIES = {"en": "Customer needs help", "fr": "Le client a besoin d'aide"}


@pytest.fixture(params=["en", "fr"])
def priority(request, tmp_path):
    def open_and_get_priority(category, **dates):
        return open_ticket(
            category, request.param, SUMMARIES[request.param],
            today=TODAY, path=tmp_path / "tickets.jsonl", **dates,
        )["priority"]

    return open_and_get_priority


def test_every_category_has_the_expected_priority(priority):
    assert {category: priority(category) for category in CATEGORIES} == EXPECTED


@pytest.mark.parametrize(
    ("ends_on", "expected"),
    [
        ("2027-01-09", "normal"),  # already ended
        ("2027-01-10", "urgent"),
        ("2027-01-12", "urgent"),
        ("2027-01-13", "normal"),
    ],
)
def test_coverage_ending_within_48_hours_is_urgent(priority, ends_on, expected):
    assert priority("billing", coverage_ends_on=ends_on) == expected


@pytest.mark.parametrize(
    ("purchased_on", "expected"),
    [
        ("2026-12-26", "normal"),  # the 14 days ended yesterday
        ("2026-12-27", "high"),  # last day
        ("2026-12-29", "high"),  # 2 days left
        ("2026-12-30", "normal"),  # 3 days left
    ],
)
def test_new_vehicle_period_ending_within_2_days_is_high(priority, purchased_on, expected):
    assert priority("add_driver_or_vehicle", vehicle_purchased_on=purchased_on) == expected


def test_deadlines_never_lower_a_priority(priority):
    assert priority("legal_or_media", vehicle_purchased_on="2026-12-29") == "urgent"
    assert priority("cancellation", coverage_ends_on="2027-06-01") == "high"


def test_caller_cannot_choose_the_priority():
    with pytest.raises(TypeError):
        open_ticket("cancellation", "en", "Cancel", priority="normal")


@pytest.mark.parametrize("value", ["15/01/2027", "2027-02-30", "", 20270115])
def test_rejects_an_invalid_date(tmp_path, value):
    store = tmp_path / "tickets.jsonl"
    with pytest.raises(ToolError) as error:
        open_ticket("billing", "en", "Hi", coverage_ends_on=value, path=store)
    assert error.value.code == "invalid_date"
    assert "YYYY-MM-DD" in error.value.message("en")
    assert "AAAA-MM-JJ" in error.value.message("fr")
    assert not store.exists()
