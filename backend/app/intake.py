"""Collect the mandatory fields of a template before any document is generated.

Every placeholder name in the loaded template is required. Blank or missing
values are refused, and this step never writes a file.
"""

from pydantic import BaseModel, Field

from app.template_binding import TemplateNotFound, load_template

__all__ = ["IncompleteIntake", "IntakeAccepted", "IntakeSubmission", "TemplateNotFound", "collect_intake"]


class IncompleteIntake(Exception):
    """At least one mandatory field is missing or blank."""

    def __init__(self, missing: list[str]):
        self.missing = missing
        super().__init__(
            "Aucun document n'a été généré : des champs obligatoires sont vides."
        )


class IntakeSubmission(BaseModel):
    values: dict[str, str] = Field(default_factory=dict)


class IntakeAccepted(BaseModel):
    category_id: str
    code: str
    values: dict[str, str]
    document_generated: bool = False
    message: str


def collect_intake(category_id: str, code: str, values: dict[str, str]) -> IntakeAccepted:
    """Accept the intake only when every required field has a non-empty value."""
    loaded = load_template(category_id, code)
    cleaned: dict[str, str] = {}
    missing: list[str] = []

    for field in loaded.required_fields:
        text = values.get(field.name, "")
        text = text.strip() if isinstance(text, str) else ""
        if not text:
            missing.append(field.name)
        else:
            cleaned[field.name] = text

    if missing:
        raise IncompleteIntake(missing)

    if loaded.required_fields:
        message = (
            "Saisie acceptée. Tous les champs obligatoires sont renseignés. "
            "Aucun document n'a été généré."
        )
    else:
        message = "Ce modèle n'a aucun champ obligatoire. Aucun document n'a été généré."

    return IntakeAccepted(
        category_id=category_id,
        code=code,
        values=cleaned,
        document_generated=False,
        message=message,
    )
