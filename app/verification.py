"""Lock a chat session after repeated failed identity checks.

The rule comes from kb/*/09-privacy-and-identity-verification.md: after 3 failed
attempts, lock the session for 30 minutes and open a ticket for the fraud team.
"""

import logging
from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from pathlib import Path

from app.knowledge_base import Language
from app.tools import ACCOUNTS_PATH, TICKETS_PATH, ToolError, lookup_account, open_ticket

logger = logging.getLogger(__name__)

MAX_FAILURES = 3
LOCK_DURATION = timedelta(minutes=30)

# No customer details: the identity given is exactly what could not be trusted.
TICKET_SUMMARY: dict[Language, str] = {
    "en": "Chat session locked after 3 failed identity verifications.",
    "fr": "Session de clavardage verrouillée après 3 vérifications d'identité infructueuses.",
}


def _now() -> datetime:
    return datetime.now(UTC)


class VerificationSession:
    """Account lookups for one chat session. Use this, not `lookup_account` directly."""

    def __init__(
        self,
        *,
        clock: Callable[[], datetime] = _now,
        accounts_path: Path = ACCOUNTS_PATH,
        tickets_path: Path = TICKETS_PATH,
    ) -> None:
        self._clock = clock
        self._accounts_path = accounts_path
        self._tickets_path = tickets_path
        self._failures = 0
        self._locked_until: datetime | None = None

    def lookup_account(
        self, policy_number: str, full_name: str, postal_code: str, language: Language
    ) -> dict:
        if self._locked_until:
            if self._clock() < self._locked_until:
                # Refuse before checking anything, even if the details are right.
                raise ToolError("session_locked")
            self._locked_until = None
            self._failures = 0

        try:
            # A success doesn't reset the count. Otherwise someone could look up their
            # own policy between guesses and never be locked out.
            return lookup_account(
                policy_number, full_name, postal_code, path=self._accounts_path
            )
        except ToolError as error:
            # A badly formatted value is a typing mistake, not a guess.
            if error.code != "verification_failed":
                raise
            self._failures += 1
            if self._failures < MAX_FAILURES:
                raise
            self._lock(language)
            raise ToolError("session_locked") from error

    def _lock(self, language: Language) -> None:
        self._locked_until = self._clock() + LOCK_DURATION
        try:
            open_ticket(
                "failed_verification", language, TICKET_SUMMARY[language],
                path=self._tickets_path,
            )
        except ToolError as error:
            # The session stays locked even if the fraud team's ticket can't be saved.
            logger.error("Session locked, but the fraud ticket failed: %s", error)
