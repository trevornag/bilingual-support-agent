import pytest

from app.knowledge_base import Document, load_knowledge_base
from app.retrieval import Retriever, split_document


@pytest.fixture(scope="module")
def retriever():
    return Retriever(load_knowledge_base())


@pytest.mark.parametrize(
    ("question", "language", "document"),
    [
        ("What is the collision deductible?", "en", "01-auto-coverage"),
        ("Is my jewellery covered at home?", "en", "02-home-coverage"),
        ("How long do I have to report a stolen car?", "en", "03-filing-a-claim"),
        ("My car broke down, can you tow me?", "en", "04-roadside-assistance"),
        ("Is there a late fee?", "en", "05-billing-and-payments"),
        ("I want to cancel my policy, do I get money back?", "en", "06-cancellation-and-refunds"),
        ("How do I make a complaint?", "en", "10-escalation-and-complaints"),
        ("Mes bijoux sont-ils couverts?", "fr", "02-home-coverage"),
        ("Combien de temps ai-je pour déclarer un vol?", "fr", "03-filing-a-claim"),
        ("J'ai une crevaison", "fr", "04-roadside-assistance"),
        ("Je veux résilier ma police", "fr", "06-cancellation-and-refunds"),
        ("Mon fils vient d'avoir son permis", "fr", "07-adding-driver-or-vehicle"),
        ("La rivière a inondé ma maison", "fr", "08-water-damage"),
        ("Comment vérifiez-vous mon identité?", "fr", "09-privacy-and-identity-verification"),
    ],
)
def test_finds_the_right_document(retriever, question, language, document):
    assert retriever.detect_language(question) == language
    passages = retriever.search(question, language)
    assert passages[0].document_id == document
    assert {p.language for p in passages} == {language}


@pytest.mark.parametrize(
    ("question", "language"),
    [
        ("Hello!", "en"),
        ("What's the weather in Paris tomorrow?", "en"),
        ("Bonjour!", "fr"),
        ("Quelle est la capitale de l'Australie?", "fr"),
        ("???", "en"),
    ],
)
def test_returns_nothing_for_unrelated_messages(retriever, question, language):
    assert retriever.detect_language(question) == language
    assert retriever.search(question, language) == []


def test_accents_and_case_do_not_matter(retriever):
    assert retriever.search("DEGATS D'EAU", "fr") == retriever.search("dégâts d'eau", "fr")


def test_splits_document_into_sections():
    text = "_Note_\n\n# Title\n\nIntro\n\n## One\n\nFirst\n\n## Empty\n\n## Two\n\nSecond\n"
    passages = split_document(Document("doc", "en", "Title", text))
    assert [(p.section, p.text) for p in passages] == [
        ("Title", "Intro"), ("One", "First"), ("Two", "Second"),
    ]
