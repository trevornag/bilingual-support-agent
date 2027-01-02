"""Mask personal numbers in text before it is stored.

The list of what to mask comes from kb/*/09-privacy-and-identity-verification.md.
When a number is ambiguous it is masked: an agent can ask for it again, but a stored
card number can't be taken back.
"""

import re

from app.knowledge_base import Language

LABELS: dict[str, dict[Language, str]] = {
    "card": {"en": "[card number masked]", "fr": "[numéro de carte masqué]"},
    "account": {"en": "[account number masked]", "fr": "[numéro de compte masqué]"},
    "sin": {"en": "[SIN masked]", "fr": "[NAS masqué]"},
    "licence": {"en": "[licence number masked]", "fr": "[numéro de permis masqué]"},
    "code": {"en": "[code masked]", "fr": "[code masqué]"},
}

SEP = r"[\s./_\-\u2010-\u2015]{0,3}"  # what people type between groups of digits
END = r"(?![\-\u2010-\u2015]?\d)"

# Numbers an agent needs, which must survive: our own references, vehicle
# identification numbers, phone numbers and dates.
KEEP = rf"""(?:
    \bQL[- ]?\d{{7}}{END}
  | \bCLM-\d{{4}}-\d{{6}}{END}
  | \bPLT-\d{{5}}{END}
  | \bTKT-[0-9A-F]{{8}}\b
  | \b(?=(?:\d*[A-Z]){{3}})[A-HJ-NPR-Z0-9]{{17}}\b
  | (?<!\d)(?:\+?1[\s.\-]?)?(?:\(\d{{3}}\)\s?|\d{{3}}[\s.\-])\d{{3}}[\s.\-]\d{{4}}{END}
  | (?<!\d)\d{{4}}-\d{{2}}-\d{{2}}{END}
)"""
# Money and distances, such as an odometer reading, are not codes or accounts.
NOT_AN_AMOUNT = r"(?!\s?(?:\$|CAD\b|dollars?\b|km\b|kilom))"
NOT_A_PRICE = r"(?<!\$)(?<!\$\s)"
# Up to 25 characters between a word such as "account" and its number.
GAP = rf"(?:(?!{KEEP})[^\d]){{0,25}}?(?!{KEEP})"

PATTERN = re.compile(
    rf"""
    (?P<keep>{KEEP})
  | (?P<account_word>\b(?:accounts?|acct|transit|comptes?|folio)\b{GAP}{NOT_A_PRICE})
      \d(?:{SEP}\d){{4,16}}(?!{SEP}\d){NOT_AN_AMOUNT}
  | (?P<licence_word>\b(?:licen[cs]e|permis)\b{GAP})
      (?<![^\W\d_])(?:[A-Z]-?)?\d(?:{SEP}\d){{4,14}}(?!{SEP}\d){NOT_AN_AMOUNT}
  | (?P<code_word>\b(?:codes?|OTP)\b{GAP}{NOT_A_PRICE})\d{{3}}{SEP}\d{{3}}(?!\d){NOT_AN_AMOUNT}
  | (?P<account>(?<!\d)(?:\d{{5}}[\s\-]\d{{3}}[\s\-]\d{{7,12}})(?!\d))
  | (?P<licence>(?<![^\W_])[A-Z]-?\d(?:{SEP}\d){{11,13}}(?!{SEP}\d))
  | (?P<card>(?<!\d)\d(?:{SEP}\d){{12,}})
  | (?P<sin>(?<!\d)\d{{3}}{SEP}\d{{3}}{SEP}\d{{3}}(?!\d))
  | (?P<account_digits>{NOT_A_PRICE}(?<!\d)\d{{7,12}}(?!\d){NOT_AN_AMOUNT})
  | (?P<code>{NOT_A_PRICE}(?<![^\W_])\d{{6}}(?![^\W_]){NOT_AN_AMOUNT})
    """,
    re.IGNORECASE | re.VERBOSE,
)


def mask_personal_info(text: str, language: Language) -> str:
    """Replace personal numbers with a label in the given language."""

    def replace(match: re.Match[str]) -> str:
        kind = match.lastgroup
        if kind == "keep":
            return match[0]
        label = LABELS[kind.split("_")[0]][language]
        # Keep the word that introduced the number: "account: [account number masked]".
        return match[kind] + label if kind.endswith("_word") else label

    return PATTERN.sub(replace, text)
