import json

import pytest

from app.tools import (
    CATEGORIES,
    ERRORS,
    MAX_SUMMARY_LENGTH,
    PRIORITIES,
    ToolError,
    lookup_account,
    open_ticket,
)

ENGLISH = ("QL-1057342", "Daniel O'Connor", "K0K 0K0")
FRENCH = ("QL-7390426", "Jean-François Côté", "G0G 0G0")


# --- lookup_account ---


def test_lookup_english_customer():
    account = lookup_account(*ENGLISH)
    assert account["status"] == "active"
    assert account["next_payment"] == {"date": "2027-02-01", "amount_cad": "96.25"}


def test_lookup_french_customer():
    account = lookup_account(*FRENCH)
    assert account["plan"] == "essential"
    assert account["status"] == "cancellation_notice_sent"


@pytest.mark.parametrize(
    ("policy_number", "full_name", "postal_code"),
    [
        (" ql 1057342 ", "daniel oconnor", "k0k0k0"),
        ("QL1057342", "DANIEL O’CONNOR", "K0K-0K0"),  # curly apostrophe
        ("QL-1057342", "Grace O'Connor", "K0K 0K0"),  # co-insured
        ("ql-7390426", "jean francois cote", "g0g 0g0"),
        ("QL-7390426", "Jean-Franc\u0327ois Co\u0302te\u0301", "G0G 0G0"),  # split accents
    ],
)
def test_lookup_accepts_small_typing_differences(policy_number, full_name, postal_code):
    assert lookup_account(policy_number, full_name, postal_code)["status"]


def test_lookup_returns_only_what_level_1_allows():
    assert set(lookup_account(*FRENCH)) == {
        "policy_number", "type", "plan", "status", "coverage_ends_on", "next_payment", "claims",
    }


@pytest.mark.parametrize(
    ("policy_number", "full_name", "postal_code"),
    [
        ("QL-0000000", "Daniel O'Connor", "K0K 0K0"),  # no such policy
        ("QL-1057342", "Daniel Connor", "K0K 0K0"),
        ("QL-1057342", "Daniel", "K0K 0K0"),
        ("QL-1057342", "--", "K0K 0K0"),
        ("QL-1057342", "Daniel O'Connor", "H0H 0H0"),
        ("QL-7390426", "Daniel O'Connor", "K0K 0K0"),  # details of another customer
    ],
)
def test_lookup_never_reveals_which_detail_was_wrong(policy_number, full_name, postal_code):
    with pytest.raises(ToolError) as error:
        lookup_account(policy_number, full_name, postal_code)
    assert error.value.code == "verification_failed"


@pytest.mark.parametrize(
    ("arguments", "code", "english", "french"),
    [
        (("4820193", "A B", "H0H 0H0"), "invalid_policy_number", "7 digits", "7 chiffres"),
        (("QL-48201934", "A B", "H0H 0H0"), "invalid_policy_number", "7 digits", "7 chiffres"),
        (("QL-٤٨٢٠١٩٣", "A B", "H0H 0H0"), "invalid_policy_number", "7 digits", "7 chiffres"),
        ((None, "A B", "H0H 0H0"), "invalid_policy_number", "7 digits", "7 chiffres"),
        (("QL-4820193", "  ", "H0H 0H0"), "invalid_full_name", "full name", "nom complet"),
        (("QL-4820193", "x" * 101, "H0H 0H0"), "invalid_full_name", "full name", "nom complet"),
        (("QL-4820193", "A B", "90210"), "invalid_postal_code", "postal code", "code postal"),
        (("QL-4820193", "A B", "D0H 0H0"), "invalid_postal_code", "postal code", "code postal"),
        (("QL-4820193", "A B", 123), "invalid_postal_code", "postal code", "code postal"),
    ],
)
def test_lookup_explains_invalid_input(arguments, code, english, french):
    with pytest.raises(ToolError) as error:
        lookup_account(*arguments)
    assert error.value.code == code
    assert english in error.value.message("en")
    assert french in error.value.message("fr")


# --- open_ticket ---


@pytest.fixture
def store(tmp_path):
    return tmp_path / "tickets.jsonl"


def saved(store):
    return [json.loads(line) for line in store.read_text(encoding="utf-8").splitlines()]


def test_open_ticket_in_english_and_french(store):
    english = open_ticket("billing", "normal", "en", "  Charged twice in May.\nWants a call. ", path=store)
    french = open_ticket("cancellation", "high", "fr", "Souhaite résilier à l'été.", path=store)

    assert saved(store) == [english, french]
    assert english["summary"] == "Charged twice in May.\nWants a call."
    assert (french["language"], french["summary"]) == ("fr", "Souhaite résilier à l'été.")
    assert english["ticket_id"].startswith("TKT-")
    assert english["ticket_id"] != french["ticket_id"]


@pytest.mark.parametrize("category", CATEGORIES)
@pytest.mark.parametrize("priority", PRIORITIES)
def test_open_ticket_accepts_every_category_and_priority(store, category, priority):
    ticket = open_ticket(category, priority, "fr", "Résumé", path=store)
    assert (ticket["category"], ticket["priority"]) == (category, priority)


@pytest.mark.parametrize(
    ("arguments", "code", "english", "french"),
    [
        (("pizza", "high", "en", "Hi"), "invalid_category", "category", "catégorie"),
        ((None, "high", "en", "Hi"), "invalid_category", "category", "catégorie"),
        (("billing", "HIGH!", "en", "Hi"), "invalid_priority", "priority", "priorité"),
        (("billing", "high", "es", "Hola"), "invalid_language", "language", "langue"),
        (("billing", "high", "fr", " \n "), "invalid_summary", "summary", "résumé"),
        (("billing", "high", "fr", None), "invalid_summary", "summary", "résumé"),
        (
            ("billing", "high", "en", "x" * (MAX_SUMMARY_LENGTH + 1)),
            "invalid_summary", "summary", "résumé",
        ),
    ],
)
def test_open_ticket_explains_invalid_input_and_saves_nothing(
    store, arguments, code, english, french
):
    with pytest.raises(ToolError) as error:
        open_ticket(*arguments, path=store)
    assert error.value.code == code
    assert english in error.value.message("en")
    assert french in error.value.message("fr")
    assert not store.exists()


def test_open_ticket_reports_a_failed_save(tmp_path):
    with pytest.raises(ToolError) as error:
        open_ticket("billing", "normal", "en", "Hi", path=tmp_path / "missing" / "t.jsonl")
    assert error.value.code == "ticket_not_saved"
    assert "no ticket was opened" in error.value.message("en")
    assert "aucune demande n'a été ouverte" in error.value.message("fr")


def test_every_error_exists_in_both_languages():
    for messages in ERRORS.values():
        assert messages["en"] and messages["fr"]
        assert messages["en"] != messages["fr"]
