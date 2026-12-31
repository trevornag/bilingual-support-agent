import pytest

from app.knowledge_base import load_knowledge_base


def write(root, language, name, text="# Title\n\nBody\n"):
    (root / language).mkdir(exist_ok=True)
    (root / language / name).write_text(text, encoding="utf-8")


def test_loads_all_documents_in_both_languages():
    documents = load_knowledge_base()
    assert [d.language for d in documents] == ["en"] * 10 + ["fr"] * 10

    french = next(d for d in documents if (d.id, d.language) == ("01-auto-coverage", "fr"))
    assert french.title == "Protection automobile et franchises"
    assert "Responsabilité civile" in french.text


def test_rejects_document_without_translation(tmp_path):
    write(tmp_path, "en", "a.md")
    write(tmp_path, "fr", "a.md")
    write(tmp_path, "en", "b.md")
    with pytest.raises(ValueError, match="without a translation.*b"):
        load_knowledge_base(tmp_path)


def test_rejects_empty_knowledge_base(tmp_path):
    with pytest.raises(ValueError, match="missing documents"):
        load_knowledge_base(tmp_path)


def test_rejects_document_without_heading(tmp_path):
    write(tmp_path, "en", "a.md", "no heading")
    write(tmp_path, "fr", "a.md")
    with pytest.raises(ValueError, match="no top-level heading"):
        load_knowledge_base(tmp_path)
