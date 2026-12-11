"""Load a catalogue template without rewriting it.

The .docx stays the source of layout. This module only reads it and
splits each paragraph into locked phrases and the placeholders already
present in the file: {{FIELD}} tokens, [DATE], [●], and numbered slots
such as [  2  ]. It does not invent fields or a new layout.
"""

import re
from pathlib import Path
from typing import Literal
from xml.etree import ElementTree as ET
from zipfile import ZipFile

from pydantic import BaseModel, Field

from app.catalogue import TEMPLATES_DIR, CATALOGUE

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"

PLACEHOLDER = re.compile(r"\{\{[^{}]*\}\}|\[DATE\]|\[●\]|\[\s*\d+\s*\]")


class TemplateNotFound(Exception):
    """The catalogue entry or its Word file cannot be loaded."""


class Segment(BaseModel):
    kind: Literal["locked", "placeholder"]
    text: str
    name: str | None = None


class ParagraphBlock(BaseModel):
    type: Literal["paragraph"] = "paragraph"
    segments: list[Segment]


class Cell(BaseModel):
    colspan: int = 1
    blocks: list["ParagraphBlock | TableBlock"] = Field(default_factory=list)


class TableBlock(BaseModel):
    type: Literal["table"] = "table"
    rows: list[list[Cell]]


class Region(BaseModel):
    role: Literal["header", "body", "footer"]
    label: str
    blocks: list[ParagraphBlock | TableBlock]


class PlaceholderUse(BaseModel):
    name: str
    token: str
    occurrences: int


class RequiredField(BaseModel):
    name: str
    tokens: list[str]
    occurrences: int
    input_type: Literal["text", "date"]


class LoadedTemplate(BaseModel):
    category_id: str
    category_name: str
    code: str
    name: str
    template_file: str
    regions: list[Region]
    placeholders: list[PlaceholderUse]
    required_fields: list[RequiredField]


Cell.model_rebuild()
TableBlock.model_rebuild()
Region.model_rebuild()


def load_template(
    category_id: str,
    code: str,
    templates_dir: Path | None = None,
) -> LoadedTemplate:
    """Read the mock template bound to this sub-category."""
    root = templates_dir or TEMPLATES_DIR
    category_name, sub_name, relative, path = _resolve(category_id, code, root)

    with ZipFile(path) as archive:
        regions = _regions(archive)

    placeholders = _placeholder_index(regions)
    return LoadedTemplate(
        category_id=category_id,
        category_name=category_name,
        code=code,
        name=sub_name,
        template_file=relative,
        regions=regions,
        placeholders=placeholders,
        required_fields=_required_fields(placeholders),
    )


def _resolve(category_id: str, code: str, root: Path) -> tuple[str, str, str, Path]:
    category = next((item for item in CATALOGUE if item.folder == category_id), None)
    if category is None:
        raise TemplateNotFound("Catégorie inconnue.")
    sub = next((item for item in category.sub_categories if item.code == code), None)
    if sub is None:
        raise TemplateNotFound("Sous-catégorie inconnue.")

    path = (root / category.folder / sub.template_file).resolve()
    if not path.is_relative_to(root.resolve()) or not path.is_file():
        raise TemplateNotFound("Aucun modèle Word pour cette sous-catégorie.")
    return category.name, sub.name, f"{category.folder}/{sub.template_file}", path


def _regions(archive: ZipFile) -> list[Region]:
    regions: list[Region] = []
    regions.extend(_part_regions(archive, "header", "word/header"))
    body = _part_blocks(archive, "word/document.xml")
    if body:
        regions.append(Region(role="body", label="Corps", blocks=body))
    regions.extend(_part_regions(archive, "footer", "word/footer"))
    return regions


def _part_regions(archive: ZipFile, role: Literal["header", "footer"], prefix: str) -> list[Region]:
    names = sorted(name for name in archive.namelist() if name.startswith(prefix) and name.endswith(".xml"))
    label = "En-tête" if role == "header" else "Pied de page"
    regions: list[Region] = []
    for index, name in enumerate(names, start=1):
        blocks = _part_blocks(archive, name)
        if not blocks:
            continue
        suffix = "" if len(names) == 1 or index == 1 else f" {index}"
        regions.append(Region(role=role, label=f"{label}{suffix}", blocks=blocks))
    return regions


def _part_blocks(archive: ZipFile, name: str) -> list[ParagraphBlock | TableBlock]:
    if name not in archive.namelist():
        return []
    root = ET.fromstring(archive.read(name))
    body = root.find(f"{W}body")
    return _blocks(body if body is not None else root)


def _blocks(parent: ET.Element) -> list[ParagraphBlock | TableBlock]:
    blocks: list[ParagraphBlock | TableBlock] = []
    for child in list(parent):
        tag = _local(child.tag)
        if tag == "p":
            paragraph = _paragraph(child)
            if paragraph is not None:
                blocks.append(paragraph)
        elif tag == "tbl":
            blocks.append(_table(child))
        elif tag == "sdt":
            content = child.find(f"{W}sdtContent")
            if content is not None:
                blocks.extend(_blocks(content))
    return blocks


def _table(table: ET.Element) -> TableBlock:
    rows: list[list[Cell]] = []
    for row in table.findall(f"{W}tr"):
        cells: list[Cell] = []
        for cell in row.findall(f"{W}tc"):
            span = cell.find(f"{W}tcPr/{W}gridSpan")
            colspan = int(span.get(f"{W}val", "1")) if span is not None else 1
            cells.append(Cell(colspan=colspan, blocks=_blocks(cell)))
        rows.append(cells)
    return TableBlock(rows=rows)


def _paragraph(paragraph: ET.Element) -> ParagraphBlock | None:
    text = _paragraph_text(paragraph)
    if not text.strip():
        return None
    return ParagraphBlock(segments=_segments(text))


def _paragraph_text(paragraph: ET.Element) -> str:
    parts: list[str] = []
    for node in paragraph.iter():
        tag = _local(node.tag)
        if tag == "t" and node.text:
            parts.append(node.text)
        elif tag == "tab":
            parts.append("\t")
        elif tag == "br":
            parts.append("\n")
    return "".join(parts)


def _segments(text: str) -> list[Segment]:
    segments: list[Segment] = []
    cursor = 0
    for match in PLACEHOLDER.finditer(text):
        if match.start() > cursor:
            segments.append(Segment(kind="locked", text=text[cursor : match.start()]))
        token = match.group(0)
        segments.append(Segment(kind="placeholder", text=token, name=_placeholder_name(token)))
        cursor = match.end()
    if cursor < len(text):
        segments.append(Segment(kind="locked", text=text[cursor:]))
    return segments


def _placeholder_name(token: str) -> str:
    if token.startswith("{{"):
        return token[2:-2].strip()
    if token == "[DATE]":
        return "DATE"
    if token == "[●]":
        return "●"
    return re.sub(r"\D", "", token)


def _required_fields(placeholders: list[PlaceholderUse]) -> list[RequiredField]:
    """One mandatory field per placeholder name, in first-appearance order."""
    order: list[str] = []
    tokens: dict[str, list[str]] = {}
    counts: dict[str, int] = {}
    for item in placeholders:
        if item.name not in tokens:
            order.append(item.name)
            tokens[item.name] = []
            counts[item.name] = 0
        if item.token not in tokens[item.name]:
            tokens[item.name].append(item.token)
        counts[item.name] += item.occurrences
    return [
        RequiredField(
            name=name,
            tokens=tokens[name],
            occurrences=counts[name],
            input_type="date" if name == "DATE" or name.startswith("DATE_") else "text",
        )
        for name in order
    ]


def _placeholder_index(regions: list[Region]) -> list[PlaceholderUse]:
    order: list[tuple[str, str]] = []
    counts: dict[tuple[str, str], int] = {}
    for region in regions:
        for name, token in _walk_placeholders(region.blocks):
            key = (name, token)
            if key not in counts:
                order.append(key)
                counts[key] = 0
            counts[key] += 1
    return [
        PlaceholderUse(name=name, token=token, occurrences=counts[(name, token)])
        for name, token in order
    ]


def _walk_placeholders(blocks: list[ParagraphBlock | TableBlock]) -> list[tuple[str, str]]:
    found: list[tuple[str, str]] = []
    for block in blocks:
        if isinstance(block, ParagraphBlock):
            for segment in block.segments:
                if segment.kind == "placeholder" and segment.name is not None:
                    found.append((segment.name, segment.text))
            continue
        for row in block.rows:
            for cell in row:
                found.extend(_walk_placeholders(cell.blocks))
    return found


def _local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]
