"""Find the knowledge base sections that best match a customer's question.

Ranking is BM25 over the sections of each document, in plain Python. It costs
nothing to run and needs no embedding service, but it matches words, not meaning.
"""

import math
import re
import unicodedata
from collections import Counter
from collections.abc import Iterable
from dataclasses import dataclass

from app.knowledge_base import LANGUAGES, Document, Language

# Standard BM25 constants: term-frequency saturation and length normalization.
K1 = 1.5
B = 0.75
# A word in a title or heading says more about a section than one in its body.
HEADING_WEIGHT = 3
# Share of the question's (rarity-weighted) words a section must contain.
MIN_MATCH = 0.3
STEM_LENGTH = 5

STOPWORDS: dict[Language, frozenset[str]] = {
    "en": frozenset(
        "a about am an and any are as at back be been but by can could did do does for from get "
        "had has have hello hi how i if in is it its just like me my need no not of on or our "
        "please should so some thank thanks that the their them there they this to want was we "
        "what when where which who why will with would you your trevorshield".split()
    ),
    "fr": frozenset(
        "a ai aimerais as au aux avec avez avoir bonjour c ca ce ces cette combien comment d "
        "dans de des dois du elle en es est et etre fait faire faut il ils j je l la le les leur "
        "lorsque m ma mais me merci mes moi mon n ne nous on ou par pas peut peux plus pour "
        "pouvez puis qu quand que quel quelle quelles quels qui quoi s sa salut se ses si "
        "son sont suis sur t un une veux vos votre vous y trevorshield".split()
    ),
}

# Everyday words customers use, and the words the documents use instead.
SYNONYMS: dict[Language, dict[str, str]] = {
    "en": {
        "car": "vehicle auto",
        "truck": "vehicle auto",
        "house": "home",
        "money": "refund",
        "person": "human agent",
        "someone": "human agent",
        "wife": "spouse",
        "husband": "spouse",
        "son": "child driver",
        "daughter": "child driver",
        "stolen": "theft",
        "keys": "lockout",
        "locked": "lockout",
        "bought": "new adding",
        "price": "premium",
        "phone": "line",
    },
    "fr": {
        "voiture": "vehicule auto",
        "auto": "vehicule",
        "camion": "vehicule auto",
        "maison": "habitation residence",
        "argent": "remboursement",
        "annuler": "resilier",
        "personne": "agent",
        "conjoint": "tiers",
        "conjointe": "tiers",
        "fils": "enfant conducteur",
        "fille": "enfant conducteur",
        "crevaison": "pneu creve",
        "cles": "deverrouillage",
        "acheter": "nouveau ajouter",
        "prix": "prime",
        "telephone": "ligne",
    },
}


@dataclass(frozen=True)
class Passage:
    """One section of a document."""

    document_id: str
    language: Language
    title: str
    section: str
    text: str


@dataclass(frozen=True)
class _Entry:
    passage: Passage
    counts: Counter[str]
    length: int


class Retriever:
    def __init__(self, documents: Iterable[Document]) -> None:
        self._entries: dict[Language, list[_Entry]] = {lang: [] for lang in LANGUAGES}
        for document in documents:
            for passage in split_document(document):
                terms = _terms(f"{passage.title} {passage.section}", passage.language)
                terms = terms * HEADING_WEIGHT + _terms(passage.text, passage.language)
                self._entries[passage.language].append(
                    _Entry(passage, Counter(terms), len(terms))
                )
        self._frequency = {
            lang: Counter(term for entry in entries for term in entry.counts)
            for lang, entries in self._entries.items()
        }
        self._synonyms = {
            lang: {
                _stem(word, lang): frozenset(_terms(others, lang))
                for word, others in SYNONYMS[lang].items()
            }
            for lang in LANGUAGES
        }

    def detect_language(self, text: str) -> Language:
        """Guess the language from common words, then from knowledge base words."""
        words = _words(text)
        scores = {lang: sum(w in STOPWORDS[lang] for w in words) for lang in LANGUAGES}
        if scores["en"] == scores["fr"]:
            scores = {
                lang: sum(t in self._frequency[lang] for t in _terms(text, lang))
                for lang in LANGUAGES
            }
        return "fr" if scores["fr"] > scores["en"] else "en"

    def search(self, question: str, language: Language, limit: int = 3) -> list[Passage]:
        """Return the best matches first, or nothing if no section is close enough."""
        entries = self._entries[language]
        # Each word becomes a group of interchangeable terms: itself and its synonyms.
        synonyms = self._synonyms[language]
        groups = {
            frozenset({term}) | synonyms.get(term, frozenset())
            for term in _terms(question, language)
        }
        if not entries or not groups:
            return []

        # A group is as common as its most common term.
        weights = {
            group: min(self._rarity(term, language) for term in group) for group in groups
        }
        needed = MIN_MATCH * sum(weights.values())
        average_length = sum(entry.length for entry in entries) / len(entries)

        scored = []
        for entry in entries:
            counts = {g: sum(entry.counts[term] for term in g) for g in groups}
            if sum(weights[g] for g in groups if counts[g]) < needed:
                continue
            norm = K1 * (1 - B + B * entry.length / average_length)
            score = sum(
                weights[g] * count * (K1 + 1) / (count + norm) for g, count in counts.items()
            )
            scored.append((score, entry.passage))
        scored.sort(key=lambda pair: pair[0], reverse=True)
        return [passage for _, passage in scored[:limit]]

    def _rarity(self, term: str, language: Language) -> float:
        total, found = len(self._entries[language]), self._frequency[language][term]
        return math.log(1 + (total - found + 0.5) / (found + 0.5))


def split_document(document: Document) -> list[Passage]:
    """Split on `##` headings. Text before the first one becomes its own passage."""
    body = document.text.split(f"# {document.title}", 1)[1]
    intro, *sections = re.split(r"^## ", body, flags=re.MULTILINE)
    parts = [(document.title, intro)]
    parts += [tuple(section.split("\n", 1)) for section in sections if "\n" in section]
    return [
        Passage(document.id, document.language, document.title, heading.strip(), text.strip())
        for heading, text in parts
        if text.strip()
    ]


def _words(text: str) -> list[str]:
    decomposed = unicodedata.normalize("NFKD", text.casefold().replace("œ", "oe"))
    plain = "".join(c for c in decomposed if not unicodedata.combining(c))
    return re.findall(r"[a-z0-9]+", plain)


def _terms(text: str, language: Language) -> list[str]:
    return [_stem(w, language) for w in _words(text) if w not in STOPWORDS[language]]


def _stem(word: str, language: Language) -> str:
    """Crudely group word forms, e.g. cancel/cancelling, résilier/résiliation."""
    if word.isdigit():
        return word
    if len(word) > 3:
        word = word.rstrip("sx")
    if language == "en" and len(word) > 5:
        word = re.sub(r"(ing|ed)$", "", word)
    return word[:STEM_LENGTH]
