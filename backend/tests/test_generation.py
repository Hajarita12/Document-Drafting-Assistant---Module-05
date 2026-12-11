"""Word generation keeps the template, and PDF export waits for that file."""

import hashlib
import json
import re
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile

from fastapi.testclient import TestClient

from app.catalogue import TEMPLATES_DIR
from app.generation import GENERATED_DIR, export_pdf, generate_document
from app.generation import PdfNotAvailable
from app.main import app
from app.template_binding import load_template

client = TestClient(app)
W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
TOKEN = re.compile(r"\{\{[^{}]*\}\}|\[DATE\]|\[●\]|\[\s*\d+\s*\]")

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
        xml = archive.read("word/document.xml")
    assert b"<w:document" in xml
    root = ET.fromstring(xml)
    return "".join(node.text or "" for node in root.iter(f"{W}t"))


def _table_count(path: Path) -> int:
    with ZipFile(path) as archive:
        root = ET.fromstring(archive.read("word/document.xml"))
    return len(list(root.iter(f"{W}tbl")))


def test_empty_intake_does_not_write_a_document(tmp_path: Path):
    before = list(tmp_path.iterdir())
    response = client.post(
        "/api/catalogue/03-recovery-letters/sub-categories/LMD-CP/generate",
        json={"values": {}},
    )
    assert response.status_code == 422
    assert response.json()["detail"]["missing"]
    assert list(tmp_path.iterdir()) == before


def test_recovery_letter_keeps_layout_and_locked_phrases(tmp_path: Path):
    source = TEMPLATES_DIR / "03-recovery-letters" / "lmd2_cp.docx"
    before = _digest(source)
    original_tables = _table_count(source)
    generated = generate_document("03-recovery-letters", "LMD-CP", LMD_VALUES, output_dir=tmp_path)
    assert generated.document_generated is True
    assert generated.pdf_url.endswith("/pdf")
    text = _document_text(tmp_path / generated.id / "document.docx")
    assert _digest(source) == before
    assert "Paris, le 2026-03-01" in text
    assert "Atelier Nord & Fils" in text
    assert "Messieurs," in text
    assert "Lettres de recouvrement" in text
    assert "DATE_EDITION" in text
    assert "Mise en demeure — cessation de paiement (LMD-CP)" in text
    assert "{{" not in text
    assert _table_count(tmp_path / generated.id / "document.docx") == original_tables + 1


def test_settlement_protocol_keeps_the_parties_and_fills_split_slots(tmp_path: Path):
    loaded = load_template("02-settlement-agreements", "1-a")
    values = {field.name: f"VAL-{field.name}" for field in loaded.required_fields}
    source = TEMPLATES_DIR / loaded.template_file
    before = _digest(source)
    generated = generate_document("02-settlement-agreements", "1-a", values, output_dir=tmp_path)
    text = _document_text(tmp_path / generated.id / "document.docx")
    body, _origin = text.split("Origine du document", maxsplit=1)
    assert _digest(source) == before
    assert "PROTOCOLE" in body
    assert "les Parties" in body
    assert "VAL-2" in body
    assert "VAL-1" in body
    assert TOKEN.search(body) is None
    assert "Protocoles d'accord" in text
    assert "Sans caution — radié (1-a)" in text


def test_pdf_export_is_refused_without_a_word_file(tmp_path: Path, monkeypatch):
    monkeypatch.setattr("app.generation.GENERATED_DIR", tmp_path)
    missing = client.get("/api/generations/not-a-valid-id/pdf")
    assert missing.status_code == 404

    generation_id = "ab" * 16
    folder = tmp_path / generation_id
    folder.mkdir()
    (folder / "meta.json").write_text(
        json.dumps({"id": generation_id, "code": "LMD-CP", "document_generated": False}),
        encoding="utf-8",
    )
    refused = client.get(f"/api/generations/{generation_id}/pdf")
    assert refused.status_code == 409
    assert "génération Word" in refused.json()["detail"]
    try:
        export_pdf(generation_id, output_dir=tmp_path)
    except PdfNotAvailable:
        pass
    else:
        raise AssertionError("expected PdfNotAvailable")
