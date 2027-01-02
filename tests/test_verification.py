import json
from datetime import UTC, datetime, timedelta

import pytest

from app.tools import ToolError
from app.verification import VerificationSession

RIGHT = ("QL-4820193", "Amélie Tremblay-Roy", "H0H 0H0")
WRONG = ("QL-4820193", "Amélie Tremblay-Roy", "K0K 0K0")
MALFORMED = ("4820193", "Amélie Tremblay-Roy", "H0H 0H0")


class Chat:
    """A session with a clock and a ticket file that the test controls."""

    def __init__(self, language, store):
        self.language, self.store = language, store
        self.now = datetime(2027, 1, 10, 12, 0, tzinfo=UTC)
        self.session = VerificationSession(clock=lambda: self.now, tickets_path=store)

    def try_details(self, details):
        """Return the error code, or "ok"."""
        try:
            self.session.lookup_account(*details, self.language)
        except ToolError as error:
            self.message = error.message(self.language)
            return error.code
        return "ok"

    def tickets(self):
        if not self.store.exists():
            return []
        return [json.loads(x) for x in self.store.read_text(encoding="utf-8").splitlines()]


@pytest.fixture(params=["en", "fr"])
def chat(request, tmp_path):
    return Chat(request.param, tmp_path / "tickets.jsonl")


def fail(chat, times):
    return [chat.try_details(WRONG) for _ in range(times)]


def test_third_failure_locks_the_session(chat):
    assert fail(chat, 3) == ["verification_failed", "verification_failed", "session_locked"]
    expected = {"en": "locked for 30 minutes", "fr": "verrouillé pendant 30 minutes"}
    assert expected[chat.language] in chat.message
    assert chat.try_details(RIGHT) == "session_locked"  # even with the right details


def test_lock_ends_after_30_minutes_and_the_count_starts_again(chat):
    fail(chat, 3)
    chat.now += timedelta(minutes=29, seconds=59)
    assert chat.try_details(RIGHT) == "session_locked"  # and trying doesn't extend the lock
    chat.now += timedelta(seconds=1)
    assert chat.try_details(RIGHT) == "ok"
    assert fail(chat, 3)[-1] == "session_locked"


def test_lock_opens_one_high_priority_ticket_without_customer_details(chat):
    fail(chat, 2)
    assert chat.tickets() == []
    fail(chat, 4)
    [ticket] = chat.tickets()
    assert (ticket["category"], ticket["priority"]) == ("failed_verification", "high")
    assert ticket["language"] == chat.language
    assert {"en": "locked", "fr": "verrouillée"}[chat.language] in ticket["summary"]
    assert not any(detail in json.dumps(ticket, ensure_ascii=False) for detail in WRONG)


def test_success_does_not_reset_the_count(chat):
    fail(chat, 2)
    assert chat.try_details(RIGHT) == "ok"
    assert fail(chat, 1) == ["session_locked"]


def test_typing_mistakes_do_not_count(chat):
    assert {chat.try_details(MALFORMED) for _ in range(5)} == {"invalid_policy_number"}
    assert chat.try_details(RIGHT) == "ok"


def test_sessions_are_independent(chat, tmp_path):
    fail(chat, 3)
    assert Chat(chat.language, tmp_path / "other.jsonl").try_details(RIGHT) == "ok"


def test_session_locks_even_if_the_ticket_cannot_be_saved(chat, tmp_path):
    chat.session = VerificationSession(
        clock=lambda: chat.now, tickets_path=tmp_path / "missing" / "tickets.jsonl"
    )
    assert fail(chat, 3)[-1] == "session_locked"
    assert chat.try_details(RIGHT) == "session_locked"
