"""Mock tools for the support agent: look up an account and open a ticket.

They use local files with synthetic data. Nothing here calls the Claude API.
"""

import json
import re
import secrets
import unicodedata
from datetime import UTC, datetime
from pathlib import Path

from app.knowledge_base import LANGUAGES, Language

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
ACCOUNTS_PATH = DATA_DIR / "accounts.json"
TICKETS_PATH = DATA_DIR / "tickets.jsonl"

# What a customer may see after basic (level 1) verification. Anything else in an
# account record, such as the postal code, stays out of the result.
VISIBLE_FIELDS = (
    "policy_number", "type", "plan", "status", "coverage_ends_on", "next_payment", "claims",
)

CATEGORIES = (
    "add_driver_or_vehicle",
    "banking_change",
    "billing",
    "cancellation",
    "claim_dispute",
    "complaint",
    "coverage_change",
    "failed_verification",
    "human_requested",
    "legal_or_media",
    "refund",
    "safety_or_vulnerable",
    "third_party_access",
    "other",
)
PRIORITIES = ("urgent", "high", "normal")

MAX_NAME_LENGTH = 100
MAX_SUMMARY_LENGTH = 1000

# Letters that Canada Post uses: D, F, I, O, Q and U never appear, and W and Z are
# never first.
POSTAL_CODE = re.compile(r"[ABCEGHJ-NPRSTVXY][0-9][ABCEGHJ-NPRSTV-Z][0-9][ABCEGHJ-NPRSTV-Z][0-9]")

ERRORS: dict[str, dict[Language, str]] = {
    "invalid_policy_number": {
        "en": "The policy number must be QL- followed by 7 digits, for example QL-1234567.",
        "fr": (
            "Le numéro de police doit être composé de QL- suivi de 7 chiffres, "
            "par exemple QL-1234567."
        ),
    },
    "invalid_full_name": {
        "en": f"Enter the full name as it appears on the policy (up to {MAX_NAME_LENGTH} characters).",
        "fr": (
            "Indiquez le nom complet tel qu'il figure à la police "
            f"(maximum de {MAX_NAME_LENGTH} caractères)."
        ),
    },
    "invalid_postal_code": {
        "en": "The postal code must be in the format A1A 1A1.",
        "fr": "Le code postal doit être au format A1A 1A1.",
    },
    # The same message whichever detail was wrong, and when the policy doesn't exist.
    "verification_failed": {
        "en": "We couldn't verify your identity with the information provided.",
        "fr": "Nous n'avons pas pu vérifier votre identité avec les renseignements fournis.",
    },
    "invalid_category": {
        "en": f"The category must be one of: {', '.join(CATEGORIES)}.",
        "fr": f"La catégorie doit être l'une des suivantes : {', '.join(CATEGORIES)}.",
    },
    "invalid_priority": {
        "en": f"The priority must be one of: {', '.join(PRIORITIES)}.",
        "fr": f"La priorité doit être l'une des suivantes : {', '.join(PRIORITIES)}.",
    },
    "invalid_language": {
        "en": f"The language must be one of: {', '.join(LANGUAGES)}.",
        "fr": f"La langue doit être l'une des suivantes : {', '.join(LANGUAGES)}.",
    },
    "invalid_summary": {
        "en": f"The summary must contain between 1 and {MAX_SUMMARY_LENGTH} characters.",
        "fr": f"Le résumé doit contenir entre 1 et {MAX_SUMMARY_LENGTH} caractères.",
    },
    "ticket_not_saved": {
        "en": "The ticket could not be saved, so no ticket was opened.",
        "fr": "La demande n'a pas pu être enregistrée; aucune demande n'a été ouverte.",
    },
}


class ToolError(Exception):
    """A tool could not do its job. `code` is for programs, `message` for people."""

    def __init__(self, code: str) -> None:
        super().__init__(ERRORS[code]["en"])
        self.code = code

    def message(self, language: Language) -> str:
        return ERRORS[self.code][language]


def lookup_account(
    policy_number: str, full_name: str, postal_code: str, *, path: Path = ACCOUNTS_PATH
) -> dict:
    """Return the account if all three details match (level 1 verification)."""
    policy_number = _clean_policy_number(policy_number)
    full_name = _clean_text(full_name, MAX_NAME_LENGTH, "invalid_full_name")
    postal_code = _clean_postal_code(postal_code)

    for account in json.loads(path.read_text(encoding="utf-8")):
        if (
            account["policy_number"] == policy_number
            and _name_key(full_name) in map(_name_key, account["insured"])
            and _clean_postal_code(account["postal_code"]) == postal_code
        ):
            return {field: account[field] for field in VISIBLE_FIELDS}
    raise ToolError("verification_failed")


def open_ticket(
    category: str, priority: str, language: str, summary: str, *, path: Path = TICKETS_PATH
) -> dict:
    """Save a ticket for a human agent and return it with its ID."""
    if category not in CATEGORIES:
        raise ToolError("invalid_category")
    if priority not in PRIORITIES:
        raise ToolError("invalid_priority")
    if language not in LANGUAGES:
        raise ToolError("invalid_language")

    ticket = {
        "ticket_id": f"TKT-{secrets.token_hex(4).upper()}",
        "created_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "category": category,
        "priority": priority,
        "language": language,
        "summary": _clean_text(summary, MAX_SUMMARY_LENGTH, "invalid_summary"),
    }
    try:
        with path.open("a", encoding="utf-8") as file:
            file.write(json.dumps(ticket, ensure_ascii=False) + "\n")
    except OSError as error:
        raise ToolError("ticket_not_saved") from error
    return ticket


def _clean_text(value: str, max_length: int, error_code: str) -> str:
    # The model fills in these values, so don't assume they are strings.
    if not isinstance(value, str) or not 1 <= len(value.strip()) <= max_length:
        raise ToolError(error_code)
    return value.strip()


def _clean_policy_number(value: str) -> str:
    """Accept small typing differences, e.g. "ql 1234567"."""
    match = isinstance(value, str) and re.fullmatch(
        r"QL[- ]?([0-9]{7})", value.strip().upper()
    )
    if not match:
        raise ToolError("invalid_policy_number")
    return f"QL-{match[1]}"


def _clean_postal_code(value: str) -> str:
    compact = re.sub(r"[ -]", "", value).upper() if isinstance(value, str) else ""
    if not POSTAL_CODE.fullmatch(compact):
        raise ToolError("invalid_postal_code")
    return compact


def _name_key(name: str) -> str:
    """Ignore case, accents, spaces and punctuation when comparing names."""
    decomposed = unicodedata.normalize("NFKD", name.casefold())
    return "".join(c for c in decomposed if c.isalnum())
