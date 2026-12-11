"""A loaded template keeps the source file, its phrases, and its placeholders."""

import hashlib
import re
from pathlib import Path

from fastapi.testclient import TestClient

from app.catalogue import TEMPLATES_DIR, build_catalogue
from app.main import app
from app.template_binding import (
    ParagraphBlock,
    TableBlock,
    TemplateNotFound,
    load_template,
)

client = TestClient(app)

NUMBERED_SLOT = re.compile(r"\[\s*\d+\s*\]")


def _digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _locked_text(loaded) -> str:
    chunks: list[str] = []

    def walk(blocks):
        for block in blocks:
            if isinstance(block, ParagraphBlock):
                chunks.extend(segment.text for segment in block.segments if segment.kind == "locked")
            else:
                for row in block.rows:
                    for cell in row:
                        walk(cell.blocks)

    for region in loaded.regions:
        walk(region.blocks)
    return "".join(chunks)


def _paragraphs(loaded, role: str | None = None):
    found: list[ParagraphBlock] = []

    def walk(blocks):
        for block in blocks:
            if isinstance(block, ParagraphBlock):
                found.append(block)
            elif isinstance(block, TableBlock):
                for row in block.rows:
                    for cell in row:
                        walk(cell.blocks)

    for region in loaded.regions:
        if role is None or region.role == role:
            walk(region.blocks)
    return found


def test_recovery_letter_keeps_locked_phrases_and_exact_placeholders():
    path = TEMPLATES_DIR / "03-recovery-letters" / "lmd2_cp.docx"
    before = _digest(path)
    loaded = load_template("03-recovery-letters", "LMD-CP")

    assert _digest(path) == before
    assert loaded.template_file == "03-recovery-letters/lmd2_cp.docx"
    opening = _paragraphs(loaded, "body")[0]
    assert [(segment.kind, segment.text, segment.name) for segment in opening.segments] == [
        ("locked", "Paris, le ", None),
        ("placeholder", "{{ DATE_EDITION }}", "DATE_EDITION"),
    ]
    assert any(
        segment.kind == "locked" and "Messieurs," in segment.text
        for paragraph in _paragraphs(loaded, "body")
        for segment in paragraph.segments
    )
    tokens = {item.token for item in loaded.placeholders}
    assert "{{ RS }}" in tokens
    assert "{{ NUMERO_ADHERENT }}" in tokens


def test_settlement_protocol_keeps_numbered_slots_inside_the_sentence():
    loaded = load_template("02-settlement-agreements", "1-a")
    title = _paragraphs(loaded, "body")[0]
    assert title.segments[0].kind == "locked"
    assert "PROTOCOLE" in title.segments[0].text

    dated = _paragraphs(loaded, "body")[1]
    assert dated.segments[0].text == "LE "
    assert dated.segments[1].kind == "placeholder"
    assert dated.segments[1].name == "1"
    assert NUMBERED_SLOT.fullmatch(dated.segments[1].text)


def test_committee_template_keeps_the_table_and_header_placeholders():
    loaded = load_template("01-committee-records", "CR-COMITE")
    body = next(region for region in loaded.regions if region.role == "body")
    table = body.blocks[0]
    assert isinstance(table, TableBlock)
    assert table.rows[0][0].blocks[0].segments[0].text == "Date"
    slot = table.rows[0][1].blocks[0].segments[0]
    assert slot.kind == "placeholder"
    assert slot.text == "{{DATE}}"
    assert slot.name == "DATE"

    header_tokens = {
        segment.text
        for paragraph in _paragraphs(loaded, "header")
        for segment in paragraph.segments
        if segment.kind == "placeholder"
    }
    assert "{{TITLE}}" in header_tokens
    assert "{{DATE}}" in header_tokens


def test_litigation_letter_is_loaded_without_invented_placeholders():
    loaded = load_template("04-litigation-letters", "MED")
    assert loaded.placeholders == []
    assert "février 2026" in _locked_text(loaded)


def test_signature_fixture_stays_a_locked_phrase():
    loaded = load_template("05-quality-tools", "MODOP")
    assert "Signature / stamp area" in _locked_text(loaded)
    assert all("Signature" not in item.name for item in loaded.placeholders)


def test_every_template_loads_and_leaves_no_token_inside_locked_text():
    catalogue = build_catalogue()
    for category in catalogue.categories:
        for sub in category.sub_categories:
            path = TEMPLATES_DIR / sub.template_file
            before = _digest(path)
            loaded = load_template(category.id, sub.code)
            assert _digest(path) == before
            assert loaded.regions
            locked = _locked_text(loaded)
            assert "{{" not in locked
            assert "[DATE]" not in locked
            assert "[●]" not in locked
            assert NUMBERED_SLOT.search(locked) is None


def test_missing_template_file_is_reported():
    try:
        load_template("03-recovery-letters", "LMD-CP", templates_dir=Path("does-not-exist"))
    except TemplateNotFound as exc:
        assert "Aucun modèle" in str(exc)
    else:
        raise AssertionError("expected TemplateNotFound")


def test_template_route_preserves_a_placeholder_and_rejects_unknown_codes():
    response = client.get("/api/catalogue/03-recovery-letters/sub-categories/LMD-CP/template")
    assert response.status_code == 200
    payload = response.json()
    assert payload["code"] == "LMD-CP"
    assert any(item["token"] == "{{ DATE_EDITION }}" for item in payload["placeholders"])

    missing = client.get("/api/catalogue/01-committee-records/sub-categories/NOPE/template")
    assert missing.status_code == 404
    assert missing.json()["detail"] == "Sous-catégorie inconnue."
