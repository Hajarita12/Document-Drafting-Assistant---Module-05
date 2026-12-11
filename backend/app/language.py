"""Draft a prose passage with the local Qwen 3.5 4B model.

Template filling never calls this module. The model only translates, writes
marketing copy, or drafts assisted minutes, and the passage is inserted into
the Word file that was already generated.
"""

import os
import re
from typing import Literal

import httpx
from pydantic import BaseModel, Field

from app.generation import insert_generated_prose, require_generated_docx

MODEL_NAME = "qwen3.5:4b"
OLLAMA_HOST = os.environ.get("OLLAMA_HOST", "http://127.0.0.1:11434")

TaskName = Literal["translation", "marketing", "minutes"]

TASK_LABELS: dict[TaskName, str] = {
    "translation": "traduction",
    "marketing": "texte marketing",
    "minutes": "compte rendu assisté",
}

_LANGUAGE_NAMES = {"fr": "français", "en": "anglais"}
_THINKING = re.compile(r"<think>.*?</think>", re.DOTALL)

_SYSTEM = (
    "Tu produis uniquement le passage de prose demandé, en texte brut. "
    "Pas de titre, pas de liste à puces, pas de tableau, pas de balise, "
    "pas de commentaire sur ta réponse."
)

__all__ = [
    "MODEL_NAME",
    "EmptyProse",
    "LanguageModelUnavailable",
    "ProseRequest",
    "ProseResult",
    "draft_prose",
]


class LanguageModelUnavailable(Exception):
    """The local model could not produce the passage."""


class EmptyProse(Exception):
    """The user asked for prose without providing a source text."""

    def __init__(self) -> None:
        super().__init__(
            "Le texte à rédiger est vide. Aucun passage n'a été ajouté au document."
        )


class ProseRequest(BaseModel):
    task: TaskName
    source: str
    target_language: Literal["fr", "en"] = "fr"


class ProseResult(BaseModel):
    task: TaskName
    label: str
    passage: str
    message: str = Field(
        default=(
            "Le passage a été inséré dans le document Word. "
            "Il est identifié comme texte généré par le modèle local."
        )
    )


def draft_prose(
    generation_id: str,
    request: ProseRequest,
    output_dir=None,
) -> ProseResult:
    """Call Qwen only for this passage, then insert it into the existing file."""
    source = request.source.strip()
    if not source:
        raise EmptyProse()
    require_generated_docx(generation_id, output_dir=output_dir)
    label = f"Texte généré par le modèle local — {TASK_LABELS[request.task]}"
    passage = complete(_prompt(request.task, source, request.target_language))
    insert_generated_prose(generation_id, label, passage, output_dir=output_dir)
    return ProseResult(task=request.task, label=label, passage=passage)


def complete(prompt: str) -> str:
    """Ask the local model for one passage. Raise when it cannot answer."""
    _ensure_model()
    try:
        response = httpx.post(
            f"{_host()}/api/chat",
            json={
                "model": MODEL_NAME,
                "stream": False,
                "think": False,
                "messages": [
                    {"role": "system", "content": _SYSTEM},
                    {"role": "user", "content": prompt},
                ],
            },
            timeout=180,
        )
        response.raise_for_status()
        content = response.json().get("message", {}).get("content") or ""
    except httpx.HTTPError as exc:
        raise LanguageModelUnavailable(_unavailable()) from exc
    prose = _clean(content)
    if not prose:
        raise LanguageModelUnavailable(
            "Le modèle local Qwen 3.5 4B n'a pas renvoyé de texte. "
            "Le document Word déjà généré reste disponible."
        )
    return prose


def _prompt(task: TaskName, source: str, target_language: str) -> str:
    if task == "translation":
        language = _LANGUAGE_NAMES[target_language]
        return f"Traduis le texte suivant en {language}. Conserve le sens.\n\n{source}"
    if task == "marketing":
        return (
            "Rédige un court texte marketing en français, en un ou deux paragraphes, "
            f"à partir des éléments suivants.\n\n{source}"
        )
    return (
        "Rédige un passage de compte rendu en français, en prose institutionnelle, "
        f"à partir des notes suivantes.\n\n{source}"
    )


def _ensure_model() -> None:
    try:
        response = httpx.get(f"{_host()}/api/tags", timeout=2)
        response.raise_for_status()
        names = [item.get("name", "") for item in response.json().get("models", [])]
    except httpx.HTTPError as exc:
        raise LanguageModelUnavailable(_unavailable()) from exc
    if not any(name == MODEL_NAME or name.startswith(f"{MODEL_NAME}-") for name in names):
        raise LanguageModelUnavailable(
            "Le modèle local Qwen 3.5 4B n'est pas installé dans Ollama. "
            "Le document Word déjà généré reste disponible."
        )


def _unavailable() -> str:
    return (
        "Le modèle local Qwen 3.5 4B est indisponible. "
        "Le document Word déjà généré reste disponible."
    )


def _host() -> str:
    host = OLLAMA_HOST.strip().rstrip("/")
    if "://" not in host:
        host = f"http://{host}"
    return host


def _clean(content: str) -> str:
    text = _THINKING.sub("", content).strip()
    if text.startswith("```"):
        text = re.sub(r"^```[a-zA-Z]*\n?", "", text)
        text = re.sub(r"\n?```$", "", text)
    return text.strip()
