"""Mandatory fields are collected before generation, and a blank one blocks it."""

import hashlib
from pathlib import Path

from fastapi.testclient import TestClient

from app.catalogue import TEMPLATES_DIR
from app.intake import IncompleteIntake, collect_intake
from app.main import app
from app.template_binding import load_template

client = TestClient(app)

LMD_VALUES = {
    "DATE_EDITION": "2026-03-01",
    "RS": "Atelier Nord",
    "ADRESSE": "12 rue des Lilas, 75010 Paris",
    "REF_SUFFIX": "0042",
    "NUMERO_ADHERENT": "A-100",
    "DATE_RELANCE_LMD1": "2026-02-01",
    "DTR": "2025-11-30",
    "CCR": "1500",
}


def _digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_required_fields_follow_placeholder_names_once():
    loaded = load_template("03-recovery-letters", "LMD-CP")
    names = [field.name for field in loaded.required_fields]
    assert names == [
        "DATE_EDITION",
        "RS",
        "ADRESSE",
        "REF_SUFFIX",
        "NUMERO_ADHERENT",
        "DATE_RELANCE_LMD1",
        "DTR",
        "CCR",
    ]
    assert len(names) == len(set(names))
    date_fields = [field for field in loaded.required_fields if field.input_type == "date"]
    assert {field.name for field in date_fields} == {"DATE_EDITION", "DATE_RELANCE_LMD1"}


def test_numbered_protocol_slots_are_mandatory_text_fields():
    loaded = load_template("02-settlement-agreements", "1-a")
    by_name = {field.name: field for field in loaded.required_fields}
    assert "1" in by_name
    assert by_name["1"].input_type == "text"
    assert any(token.startswith("[") for token in by_name["1"].tokens)


def test_blank_mandatory_field_blocks_generation_and_leaves_the_file_untouched():
    path = TEMPLATES_DIR / "03-recovery-letters" / "lmd2_cp.docx"
    before = _digest(path)
    values = dict(LMD_VALUES)
    values["RS"] = "   "
    try:
        collect_intake("03-recovery-letters", "LMD-CP", values)
    except IncompleteIntake as exc:
        assert exc.missing == ["RS"]
    else:
        raise AssertionError("expected IncompleteIntake")
    assert _digest(path) == before


def test_complete_intake_is_accepted_without_writing_a_document():
    path = TEMPLATES_DIR / "03-recovery-letters" / "lmd2_cp.docx"
    before = _digest(path)
    accepted = collect_intake("03-recovery-letters", "LMD-CP", {**LMD_VALUES, "IGNORED": "no"})
    assert accepted.document_generated is False
    assert accepted.values == LMD_VALUES
    assert "RS" in accepted.values
    assert _digest(path) == before


def test_template_without_placeholders_has_nothing_to_collect():
    accepted = collect_intake("04-litigation-letters", "MED", {})
    assert accepted.values == {}
    assert accepted.document_generated is False


def test_intake_route_refuses_an_empty_form_and_accepts_a_complete_one():
    refused = client.post(
        "/api/catalogue/03-recovery-letters/sub-categories/LMD-CP/intake",
        json={"values": {}},
    )
    assert refused.status_code == 422
    detail = refused.json()["detail"]
    assert detail["missing"][0] == "DATE_EDITION"
    assert "RS" in detail["missing"]
    assert "généré" in detail["message"]

    accepted = client.post(
        "/api/catalogue/03-recovery-letters/sub-categories/LMD-CP/intake",
        json={"values": LMD_VALUES},
    )
    assert accepted.status_code == 200
    body = accepted.json()
    assert body["document_generated"] is False
    assert body["values"]["ADRESSE"] == LMD_VALUES["ADRESSE"]

    unknown = client.post(
        "/api/catalogue/03-recovery-letters/sub-categories/NOPE/intake",
        json={"values": {}},
    )
    assert unknown.status_code == 404
