"""The catalogue stays in product order and accounts for every template."""

from pathlib import Path

from fastapi.testclient import TestClient

from app.catalogue import TEMPLATES_DIR, build_catalogue
from app.main import app

client = TestClient(app)

EXPECTED_CATEGORY_IDS = [
    "01-committee-records",
    "02-settlement-agreements",
    "03-recovery-letters",
    "04-litigation-letters",
    "05-quality-tools",
    "06-procurement",
    "07-notes",
]

EXPECTED_RECOVERY_CODES = [
    "LMD-CP",
    "LMD-CPD",
    "LMD-PS-CD",
    "LMD-PS-CP-SD",
    "LMD-PS-CPD-SD",
    "LMD-PS-CPD-SNC",
    "RAD-SD",
    "RAD-SNC",
]


def test_categories_follow_the_numbered_folders():
    catalogue = build_catalogue()
    assert [category.id for category in catalogue.categories] == EXPECTED_CATEGORY_IDS
    assert [category.order for category in catalogue.categories] == list(range(1, 8))


def test_sub_categories_are_numbered_inside_each_category():
    catalogue = build_catalogue()
    for category in catalogue.categories:
        orders = [sub.order for sub in category.sub_categories]
        assert orders == list(range(1, len(category.sub_categories) + 1))
        assert len({sub.id for sub in category.sub_categories}) == len(category.sub_categories)


def test_settlement_protocols_run_from_1a_to_7d():
    catalogue = build_catalogue()
    protocols = catalogue.categories[1]
    codes = [sub.code for sub in protocols.sub_categories]
    assert codes[0] == "1-a"
    assert codes[-1] == "7-d"
    assert len(codes) == 28
    assert codes == sorted(codes, key=lambda code: (int(code[0]), code[2]))


def test_recovery_letters_follow_the_drafting_sequence():
    catalogue = build_catalogue()
    letters = catalogue.categories[2]
    assert [sub.code for sub in letters.sub_categories] == EXPECTED_RECOVERY_CODES


def test_every_shipped_template_is_listed_once_and_flagged():
    catalogue = build_catalogue()
    listed = [
        sub.template_file.replace("\\", "/")
        for category in catalogue.categories
        for sub in category.sub_categories
    ]
    on_disk = sorted(
        path.relative_to(TEMPLATES_DIR).as_posix()
        for path in Path(TEMPLATES_DIR).rglob("*.docx")
    )
    assert sorted(listed) == on_disk
    assert len(listed) == len(set(listed)) == 50
    assert all(
        sub.has_template
        for category in catalogue.categories
        for sub in category.sub_categories
    )


def test_missing_template_is_reported():
    catalogue = build_catalogue(templates_dir=Path("does-not-exist"))
    assert all(
        sub.has_template is False
        for category in catalogue.categories
        for sub in category.sub_categories
    )


def test_catalogue_route_preserves_product_order():
    response = client.get("/api/catalogue")
    assert response.status_code == 200
    payload = response.json()
    assert [category["id"] for category in payload["categories"]] == EXPECTED_CATEGORY_IDS
    protocols = payload["categories"][1]["sub_categories"]
    assert protocols[0]["code"] == "1-a"
    assert protocols[0]["has_template"] is True
    assert protocols[-1]["code"] == "7-d"
