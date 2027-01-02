import pytest

from app.masking import mask_personal_info
from app.tools import open_ticket


@pytest.mark.parametrize(
    ("language", "text", "expected"),
    [
        # Cards: 13 to 19 digits, however they are typed
        ("en", "Card 4111 1111 1111 1111 declined", "Card [card number masked] declined"),
        ("fr", "Carte 3782 822463 10005 refusée", "Carte [numéro de carte masqué] refusée"),
        ("en", "4111-1111-1111-1111.", "[card number masked]."),
        ("en", "4111/1111/1111/1111", "[card number masked]"),
        ("en", "4111_1111_1111_1111", "[card number masked]"),
        ("fr", "carte4222222222222", "carte[numéro de carte masqué]"),
        ("en", "６０１１００００００００００００００４", "[card number masked]"),  # full-width digits
        # Bank accounts
        ("en", "account number is 12345", "account number is [account number masked]"),
        ("fr", "compte : 7654321", "compte : [numéro de compte masqué]"),
        ("fr", "00123-456-7891234", "[numéro de compte masqué]"),
        # Social insurance numbers
        ("en", "SIN 123-456-789", "SIN [SIN masked]"),
        ("fr", "Mon NAS est 123 456 789", "Mon NAS est [NAS masqué]"),
        # Driver's licences
        ("en", "licence number D1234-56789-01234", "licence number [licence number masked]"),
        ("fr", "Permis T1234-567890-12", "Permis [numéro de permis masqué]"),
        ("fr", "T123456789012", "[numéro de permis masqué]"),
        # One-time codes
        ("en", "My code is 482913", "My code is [code masked]"),
        ("fr", "le code 482 913", "le code [code masqué]"),
        ("en", "482913", "[code masked]"),
        # Several at once
        (
            "fr",
            "Carte 4111 1111 1111 1111, NAS 123-456-789, code 482913",
            "Carte [numéro de carte masqué], NAS [NAS masqué], code [code masqué]",
        ),
    ],
)
def test_masks_personal_numbers(language, text, expected):
    assert mask_personal_info(text, language) == expected


@pytest.mark.parametrize(
    "text",
    [
        "Policy QL-4820193, claim CLM-2026-004517, file PLT-00123",
        "account QL-4820193 owes $128.40",
        "Rappeler au 514-555-0142 ou au 1-800-555-0110",
        "call about the account at (514) 555-0142",
        "Permis obtenu le 2026-12-20",
        "2026-12-01 2027-01-15",
        "Odometer 125000 km, VIN 1HGCM82633A004352",
        "125 000 km, 1 500 000 $",
        "bought for $125000 in 2024",
        "Code postal H0H 0H0",
    ],
)
def test_keeps_what_an_agent_needs(text):
    assert mask_personal_info(text, "en") == text
    assert mask_personal_info(text, "fr") == text


@pytest.mark.parametrize(
    ("language", "summary", "expected"),
    [
        ("en", "New card 4111 1111 1111 1111", "New card [card number masked]"),
        ("fr", "Nouvelle carte 4111 1111 1111 1111", "Nouvelle carte [numéro de carte masqué]"),
    ],
)
def test_ticket_is_masked_in_the_result_and_in_the_file(tmp_path, language, summary, expected):
    store = tmp_path / "tickets.jsonl"
    ticket = open_ticket("banking_change", language, summary, path=store)
    assert ticket["summary"] == expected
    assert expected in store.read_text(encoding="utf-8")
    assert "4111" not in store.read_text(encoding="utf-8")
