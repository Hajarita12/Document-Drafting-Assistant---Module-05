"""Product catalogue.

Category order is the numbered template folders, 01 to 07.
Inside a category, sub-category order is the product sequence:
settlement protocols follow their 1-a … 7-d codes; the other
families follow the drafting sequence, not the alphabetical
order of the filenames.
"""

from dataclasses import dataclass
from pathlib import Path

from pydantic import BaseModel, Field

TEMPLATES_DIR = Path(__file__).resolve().parents[2] / "templates"


@dataclass(frozen=True)
class SubCategorySpec:
    code: str
    name: str
    template_file: str


@dataclass(frozen=True)
class CategorySpec:
    folder: str
    name: str
    summary: str
    sub_categories: tuple[SubCategorySpec, ...]


def _settlement(code: str, name: str, template_file: str) -> SubCategorySpec:
    return SubCategorySpec(code=code, name=name, template_file=template_file)


CATALOGUE: tuple[CategorySpec, ...] = (
    CategorySpec(
        folder="01-committee-records",
        name="Comptes rendus",
        summary="Comité, puis réunion.",
        sub_categories=(
            SubCategorySpec(
                "CR-COMITE",
                "Compte rendu de comité",
                "CR_Comité_structured.docx",
            ),
            SubCategorySpec(
                "CR-REUNION",
                "Compte rendu de réunion",
                "CR_Réunion_structured.docx",
            ),
        ),
    ),
    CategorySpec(
        folder="02-settlement-agreements",
        name="Protocoles d'accord",
        summary="Du code 1-a au code 7-d : garantie, puis statut de l'affilié, puis variante.",
        sub_categories=(
            _settlement(
                "1-a",
                "Sans caution — radié",
                "1-a Protocole d'accord - Normal  - sans caution radié.docx",
            ),
            _settlement(
                "1-b",
                "Sans caution — radié",
                "1-b Protocole d'accord - Normal  - sans caution radié.docx",
            ),
            _settlement(
                "1-c",
                "Sans caution — actif, pro int",
                "1-c Protocole d'accord - Normal  - sans caution actif Pro int.docx",
            ),
            _settlement(
                "1-d",
                "Sans caution — actif, pro sep",
                "1-d Protocole d'accord - Normal  - sans caution  actif Pro sep.docx",
            ),
            _settlement(
                "2-a",
                "Caution personne physique — radié, pro int",
                "2-a  Protocole d'accord - Normal  - Caution -Personne Physique  radié Pro int.docx",
            ),
            _settlement(
                "2-b",
                "Caution personne physique — radié, pro sep",
                "2-b  Protocole d'accord - Normal  - Caution - Personne Physique radié Pro sep.docx",
            ),
            _settlement(
                "2-c",
                "Caution personne physique — actif, pro int",
                "2-c Protocole d'accord - Normal  - Caution - Physique actif Pro int.docx",
            ),
            _settlement(
                "2-d",
                "Caution personne physique — actif, pro sep",
                "2-d Protocole d'accord - Normal  - Caution - Physique actif Pro sep.docx",
            ),
            _settlement(
                "3-a",
                "Caution personne morale — radié, pro int",
                "3-a  Protocole d'accord - Normal  - Caution - personne Morale radié Pro int.docx",
            ),
            _settlement(
                "3-b",
                "Caution personne morale — radié, pro sep",
                "3-b Protocole d'accord - Normal  - Caution - personne Morale Radié Pro sep.docx",
            ),
            _settlement(
                "3-c",
                "Caution personne morale — actif, pro int",
                "3-c  Protocole d'accord - Normal  - Caution - personne Morale actif Pro int.docx",
            ),
            _settlement(
                "3-d",
                "Caution personne morale — actif, pro sep",
                "3-d Protocole d'accord - Normal  - Caution - personne Morale actif Pro sep.docx",
            ),
            _settlement(
                "4-a",
                "Nantissement du fonds de commerce — radié, pro int",
                "4-a  - Protocole d'accord - Normal  - nantissement FDC radié Pro int.docx",
            ),
            _settlement(
                "4-b",
                "Nantissement du fonds de commerce — radié, pro sep",
                "4-b  - Protocole d'accord - Normal  - nantissement FDC radié Pro sep.docx",
            ),
            _settlement(
                "4-c",
                "Nantissement du fonds de commerce — actif, pro int",
                "4-c - Protocole d'accord - Normal  - nantissement FDC actif Pro int.docx",
            ),
            _settlement(
                "4-d",
                "Nantissement du fonds de commerce — actif, pro sep",
                "4-d - Protocole d'accord - Normal  - nantissement FDC actif Pro sep.docx",
            ),
            _settlement(
                "5-a",
                "Nantissement d'actions — radié, pro int",
                "5-a  - Protocole d'accord - Normal  - nantissement Action  radié Pro int.docx",
            ),
            _settlement(
                "5-b",
                "Nantissement d'actions — radié, pro sep",
                "5-b  - Protocole d'accord - Normal  - nantissement Action  radié Pro sep.docx",
            ),
            _settlement(
                "5-c",
                "Nantissement d'actions — actif, pro int",
                "5-c- Protocole d'accord - Normal  - nantissement Action  actif Pro int.docx",
            ),
            _settlement(
                "5-d",
                "Nantissement d'actions — actif, pro sep",
                "5-d- Protocole d'accord - Normal  - nantissement Action  actif Pro sep.docx",
            ),
            _settlement(
                "6-a",
                "Nantissement hypothécaire — radié, pro int",
                "6-a  - Protocole d'accord - Normal  - nantissement HYpothèque  radié Pro int.docx",
            ),
            _settlement(
                "6-b",
                "Nantissement hypothécaire — radié, pro sep",
                "6-b  - Protocole d'accord - Normal  - nantissement HYpothèque  radié Pro sep.docx",
            ),
            _settlement(
                "6-c",
                "Nantissement hypothécaire — actif, pro int",
                "6-c- Protocole d'accord - Normal  - nantissement Hypothèque actif Pro int.docx",
            ),
            _settlement(
                "6-d",
                "Nantissement hypothécaire — actif, pro sep",
                "6-d- Protocole d'accord - Normal  - nantissement Hypothèque actif Pro sep.docx",
            ),
            _settlement(
                "7-a",
                "Nantissement de compte bancaire — radié, pro int",
                "7-a  - Protocole d'accord - Normal  - nantissement compte bancaire   radié Pro int.docx",
            ),
            _settlement(
                "7-b",
                "Nantissement de compte bancaire — radié, pro sep",
                "7-b  - Protocole d'accord - Normal  - nantissement compte bancaire   radié Pro sep.docx",
            ),
            _settlement(
                "7-c",
                "Nantissement de compte bancaire — actif, pro int",
                "7-c- Protocole d'accord - Normal  - nantissement compte bancaire actif Pro int.docx",
            ),
            _settlement(
                "7-d",
                "Nantissement de compte bancaire — actif, pro sep",
                "7-d- Protocole d'accord - Normal  - nantissement compte bancaire actif Pro sep.docx",
            ),
        ),
    ),
    CategorySpec(
        folder="03-recovery-letters",
        name="Lettres de recouvrement",
        summary="Mise en demeure, notification avant radiation, puis lettre de radiation.",
        sub_categories=(
            SubCategorySpec(
                "LMD-CP",
                "Mise en demeure — cessation de paiement",
                "lmd2_cp.docx",
            ),
            SubCategorySpec(
                "LMD-CPD",
                "Mise en demeure — cessation de paiement et de déclaration",
                "lmd2_cpd.docx",
            ),
            SubCategorySpec(
                "LMD-PS-CD",
                "Notification avant radiation — cessation de déclaration",
                "lmd2_ps_cd.docx",
            ),
            SubCategorySpec(
                "LMD-PS-CP-SD",
                "Notification avant radiation — cessation de paiement (SD)",
                "lmd2_ps_cp_sd.docx",
            ),
            SubCategorySpec(
                "LMD-PS-CPD-SD",
                "Notification avant radiation — cessation de paiement et de déclaration (SD)",
                "lmd2_ps_cpd_sd.docx",
            ),
            SubCategorySpec(
                "LMD-PS-CPD-SNC",
                "Notification avant radiation — cessation de paiement et de déclaration (SNC)",
                "lmd2_ps_cpd_snc.docx",
            ),
            SubCategorySpec(
                "RAD-SD",
                "Lettre de radiation (SD)",
                "lettre_radiation_sd.docx",
            ),
            SubCategorySpec(
                "RAD-SNC",
                "Lettre de radiation (SNC)",
                "lettre_radiation_snc.docx",
            ),
        ),
    ),
    CategorySpec(
        folder="04-litigation-letters",
        name="Lettres de contentieux",
        summary="Mise en demeure, puis courriers à l'avocat et à l'expert.",
        sub_categories=(
            SubCategorySpec(
                "MED",
                "Lettre de mise en demeure",
                "Lettre_de_mise_en_demeure.docx",
            ),
            SubCategorySpec("AVOCAT", "Courrier à l'avocat", "Avocat.docx"),
            SubCategorySpec("EXPERT", "Courrier à l'expert", "Expert.docx"),
        ),
    ),
    CategorySpec(
        folder="05-quality-tools",
        name="Outils qualité",
        summary="Procédure, mode opératoire, guide, formulaire, puis rapport d'audit.",
        sub_categories=(
            SubCategorySpec("PROC", "Procédure", "procedure.docx"),
            SubCategorySpec("MODOP", "Mode opératoire", "mode_operatoire.docx"),
            SubCategorySpec("GUIDE", "Guide d'utilisation", "guide.docx"),
            SubCategorySpec("FORM", "Formulaire", "Formulaire.docx"),
            SubCategorySpec("AUDIT", "Rapport d'audit", "Rapport_audit.docx"),
        ),
    ),
    CategorySpec(
        folder="06-procurement",
        name="Achats",
        summary="Cahier des charges de service, puis de solution.",
        sub_categories=(
            SubCategorySpec(
                "CDC-SERVICE",
                "Cahier des charges — service",
                "Cahier_des_charges-service.docx",
            ),
            SubCategorySpec(
                "CDC-SOLUTION",
                "Cahier des charges — solution",
                "Cahier_des_charges-solution.docx",
            ),
        ),
    ),
    CategorySpec(
        folder="07-notes",
        name="Notes",
        summary="Note de cadrage, puis note fonctionnelle.",
        sub_categories=(
            SubCategorySpec(
                "NOTE-CADRAGE",
                "Note de cadrage",
                "Note-de-cadrage.docx",
            ),
            SubCategorySpec(
                "NOTE-FONCTIONNELLE",
                "Note fonctionnelle",
                "Note-fonctionnelle.docx",
            ),
        ),
    ),
)


class SubCategory(BaseModel):
    id: str
    order: int
    code: str
    name: str
    template_file: str
    has_template: bool


class Category(BaseModel):
    id: str
    order: int
    name: str
    summary: str
    sub_categories: list[SubCategory]


class Catalogue(BaseModel):
    categories: list[Category] = Field(description="Categories in product-catalogue order.")


def build_catalogue(templates_dir: Path | None = None) -> Catalogue:
    """Return the catalogue in product order, with a real template flag."""
    root = templates_dir or TEMPLATES_DIR
    categories: list[Category] = []

    for category_order, spec in enumerate(CATALOGUE, start=1):
        sub_categories: list[SubCategory] = []
        for sub_order, sub in enumerate(spec.sub_categories, start=1):
            relative = f"{spec.folder}/{sub.template_file}"
            sub_categories.append(
                SubCategory(
                    id=f"{spec.folder}/{sub.code}",
                    order=sub_order,
                    code=sub.code,
                    name=sub.name,
                    template_file=relative,
                    has_template=(root / spec.folder / sub.template_file).is_file(),
                )
            )
        categories.append(
            Category(
                id=spec.folder,
                order=category_order,
                name=spec.name,
                summary=spec.summary,
                sub_categories=sub_categories,
            )
        )

    return Catalogue(categories=categories)
