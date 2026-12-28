"""Load the bilingual knowledge base from markdown files."""

from dataclasses import dataclass
from pathlib import Path
from typing import Literal, get_args

Language = Literal["en", "fr"]
LANGUAGES: tuple[Language, ...] = get_args(Language)

KB_DIR = Path(__file__).resolve().parent.parent / "kb"


@dataclass(frozen=True)
class Document:
    id: str  # file name without extension; the same in both languages
    language: Language
    title: str
    text: str


def load_knowledge_base(root: Path = KB_DIR) -> list[Document]:
    """Read every document, failing if a language is empty or the two don't match."""
    documents = [
        _load_document(path, language)
        for language in LANGUAGES
        for path in sorted((root / language).glob("*.md"))
    ]

    ids = {lang: {d.id for d in documents if d.language == lang} for lang in LANGUAGES}
    if not ids["en"] or not ids["fr"]:
        raise ValueError(f"Knowledge base in {root} is missing documents: {ids}")
    if unmatched := ids["en"] ^ ids["fr"]:
        raise ValueError(f"Documents without a translation: {sorted(unmatched)}")
    return documents


def _load_document(path: Path, language: Language) -> Document:
    text = path.read_text(encoding="utf-8")
    for line in text.splitlines():
        if line.startswith("# "):
            return Document(path.stem, language, line[2:].strip(), text)
    raise ValueError(f"{path} has no top-level heading")
