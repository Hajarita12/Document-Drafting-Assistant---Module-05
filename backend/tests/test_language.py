"""The local model is used only to insert a prose passage into an existing Word file."""

import hashlib
import json
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile

from fastapi.testclient import TestClient

from app.catalogue import TEMPLATES_DIR
from app.generation import generate_document
from app.language import LanguageModelUnavailable
from app.main import app

client = TestClient(app)
W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"

LMD_VALUES = {
    "DATE_EDITION": "2026-03-01",
    "RS": "Atelier Nord & Fils",
    "ADRESSE": "12 rue des Lilas, 75010 Paris",
    "REF_SUFFIX": "0042",
    "NUMERO_ADHERENT": "A-100",
    "DATE_RELANCE_LMD1": "2026-02-01",
    "DTR": "2025-11-30",
    "CCR": "1500",
}


def _digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _document_text(path: Path) -> str:
    with ZipFile(path) as archive:
        root = ET.fromstring(archive.read("word/document.xml"))
    return "".join(node.text or "" for node in root.iter(f"{W}t"))


def _table_count(path: Path) -> int:
    with ZipFile(path) as archive:
        root = ET.fromstring(archive.read("word/document.xml"))
    return len(list(root.iter(f"{W}tbl")))


def test_word_generation_does_not_call_the_language_model(monkeypatch, tmp_path: Path):
    def refused(_prompt: str) -> str:
        raise AssertionError("the language model was called during Word generation")

    monkeypatch.setattr("app.language.complete", refused)
    generate_document("03-recovery-letters", "LMD-CP", LMD_VALUES, output_dir=tmp_path)


def test_empty_prose_leaves_the_word_file_unchanged(monkeypatch, tmp_path: Path):
    monkeypatch.setattr("app.generation.GENERATED_DIR", tmp_path)
    monkeypatch.setattr("app.language.insert_generated_prose", _unexpected_insert)
    generated = generate_document("03-recovery-letters", "LMD-CP", LMD_VALUES, output_dir=tmp_path)
    docx = tmp_path / generated.id / "document.docx"
    before = _digest(docx)

    response = client.post(
        f"/api/generations/{generated.id}/prose",
        json={"task": "minutes", "source": "   "},
    )

    assert response.status_code == 422
    assert "vide" in response.json()["detail"]
    assert _digest(docx) == before


def test_a_down_model_is_reported_and_the_word_file_stays(monkeypatch, tmp_path: Path):
    monkeypatch.setattr("app.generation.GENERATED_DIR", tmp_path)
    generated = generate_document("03-recovery-letters", "LMD-CP", LMD_VALUES, output_dir=tmp_path)
    docx = tmp_path / generated.id / "document.docx"
    before = _digest(docx)

    def down(_prompt: str) -> str:
        raise LanguageModelUnavailable(
            "Le modèle local Qwen 3.5 4B est indisponible. "
            "Le document Word déjà généré reste disponible."
        )

    monkeypatch.setattr("app.language.complete", down)
    response = client.post(
        f"/api/generations/{generated.id}/prose",
        json={"task": "translation", "source": "Bonjour", "target_language": "en"},
    )

    assert response.status_code == 503
    assert "Qwen 3.5 4B" in response.json()["detail"]
    assert "reste disponible" in response.json()["detail"]
    assert _digest(docx) == before


def test_generated_prose_is_inserted_without_a_new_table(monkeypatch, tmp_path: Path):
    monkeypatch.setattr("app.generation.GENERATED_DIR", tmp_path)
    source = TEMPLATES_DIR / "03-recovery-letters" / "lmd2_cp.docx"
    source_digest = hashlib.sha256(source.read_bytes()).hexdigest()
    generated = generate_document("03-recovery-letters", "LMD-CP", LMD_VALUES, output_dir=tmp_path)
    docx = tmp_path / generated.id / "document.docx"
    tables_before = _table_count(docx)
    (tmp_path / generated.id / "document.pdf").write_bytes(b"%PDF-old")

    monkeypatch.setattr(
        "app.language.complete",
        lambda _prompt: "La séance a retenu une régularisation sous quinze jours.",
    )
    response = client.post(
        f"/api/generations/{generated.id}/prose",
        json={"task": "minutes", "source": "Relance sous quinze jours."},
    )

    assert response.status_code == 200
    payload = response.json()
    text = _document_text(docx)
    prose, origin = text.split("Origine du document", maxsplit=1)
    assert payload["label"] in prose
    assert "régularisation sous quinze jours" in prose
    assert "Messieurs," in prose
    assert "DATE_EDITION" in origin
    assert _table_count(docx) == tables_before
    assert hashlib.sha256(source.read_bytes()).hexdigest() == source_digest
    assert not (tmp_path / generated.id / "document.pdf").exists()


def test_prose_requires_a_word_file(tmp_path: Path, monkeypatch):
    monkeypatch.setattr("app.generation.GENERATED_DIR", tmp_path)
    missing = client.post(
        "/api/generations/not-a-valid-id/prose",
        json={"task": "marketing", "source": "Une caisse régionale."},
    )
    assert missing.status_code == 404

    generation_id = "cd" * 16
    folder = tmp_path / generation_id
    folder.mkdir()
    (folder / "meta.json").write_text(
        json.dumps({"id": generation_id, "document_generated": False}),
        encoding="utf-8",
    )
    refused = client.post(
        f"/api/generations/{generation_id}/prose",
        json={"task": "marketing", "source": "Une caisse régionale."},
    )
    assert refused.status_code == 409


def _unexpected_insert(*_args, **_kwargs):
    raise AssertionError("the Word file was modified")
