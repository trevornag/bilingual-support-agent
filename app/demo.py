"""Replies for demo mode, used when no API key is set. No AI model is involved."""

from app.knowledge_base import Language
from app.retrieval import Passage

INTRO: dict[Language, str] = {
    "en": "[Demo mode: closest policy section, not an AI-written answer]",
    "fr": "[Mode démo : section la plus pertinente, et non une réponse rédigée par l'IA]",
}
NOT_FOUND: dict[Language, str] = {
    "en": (
        "[Demo mode] I couldn't find a policy section that matches your question. "
        "Try asking about coverage, claims, payments or roadside assistance."
    ),
    "fr": (
        "[Mode démo] Je n'ai trouvé aucune section qui correspond à votre question. "
        "Essayez une question sur les protections, les réclamations, les paiements "
        "ou l'assistance routière."
    ),
}


def demo_reply(passages: list[Passage], language: Language) -> str:
    if not passages:
        return NOT_FOUND[language]
    best = passages[0]
    return f"{INTRO[language]}\n\n{best.title} – {best.section}\n\n{best.text}"
