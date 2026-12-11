"""Fill a template in place and export PDF only after that Word file exists.

The .docx is a copy of the mock template. Placeholder text is replaced inside
the existing paragraphs, tables, headers and footers. Locked paragraphs are
left as they are. A short origin block records the catalogue entry and each
mandatory field under its placeholder name.
"""

import json
import re
import uuid
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile, ZipInfo

from pydantic import BaseModel

from app.intake import IncompleteIntake, collect_intake
from app.template_binding import LoadedTemplate, TemplateNotFound, load_template

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
XML_SPACE = "{http://www.w3.org/XML/1998/namespace}space"
NS_DECL = re.compile(br'xmlns(?::([A-Za-z0-9]+))?="([^"]+)"')

GENERATED_DIR = Path(__file__).resolve().parents[1] / "generated"

__all__ = [
    "GENERATED_DIR",
    "GeneratedDocument",
    "GenerationNotFound",
    "IncompleteIntake",
    "PdfExportError",
    "PdfNotAvailable",
    "TemplateNotFound",
    "docx_path",
    "export_pdf",
    "generate_document",
]


class GenerationNotFound(Exception):
    """No generation exists for this identifier."""


class PdfNotAvailable(Exception):
    """PDF export was requested before a Word file existed."""

    def __init__(self) -> None:
        super().__init__(
            "L'export PDF n'est disponible qu'après une génération Word réussie."
        )


class PdfExportError(Exception):
    """Word produced the .docx, but PDF conversion failed."""


class GeneratedDocument(BaseModel):
    id: str
    category_id: str
    code: str
    filename: str
    document_generated: bool
    docx_url: str
    pdf_url: str | None = None
    message: str


def generate_document(
    category_id: str,
    code: str,
    values: dict[str, str],
    output_dir: Path | None = None,
) -> GeneratedDocument:
    """Write a .docx from the template. Refuse when a mandatory field is empty."""
    accepted = collect_intake(category_id, code, values)
    loaded = load_template(category_id, code)
    root = output_dir or GENERATED_DIR
    root.mkdir(parents=True, exist_ok=True)
    generation_id = uuid.uuid4().hex
    folder = root / generation_id
    folder.mkdir()
    destination = folder / "document.docx"
    _write_docx(loaded, accepted.values, destination)
    meta = {
        "id": generation_id,
        "category_id": loaded.category_id,
        "category_name": loaded.category_name,
        "code": loaded.code,
        "name": loaded.name,
        "filename": f"{loaded.code}.docx",
        "document_generated": True,
    }
    (folder / "meta.json").write_text(json.dumps(meta), encoding="utf-8")
    return GeneratedDocument(
        id=generation_id,
        category_id=loaded.category_id,
        code=loaded.code,
        filename=meta["filename"],
        document_generated=True,
        docx_url=f"/api/generations/{generation_id}/docx",
        pdf_url=f"/api/generations/{generation_id}/pdf",
        message="Document Word généré. L'export PDF est maintenant disponible.",
    )


def docx_path(generation_id: str, output_dir: Path | None = None) -> tuple[Path, str]:
    folder, meta = _ready_generation(generation_id, output_dir)
    path = folder / "document.docx"
    if not path.is_file():
        raise PdfNotAvailable()
    return path, meta["filename"]


def export_pdf(generation_id: str, output_dir: Path | None = None) -> tuple[Path, str]:
    """Convert an already generated Word file. Refuse when that file is absent."""
    folder, meta = _ready_generation(generation_id, output_dir)
    docx = folder / "document.docx"
    if not meta.get("document_generated") or not docx.is_file():
        raise PdfNotAvailable()
    pdf = folder / "document.pdf"
    pdf_name = f"{meta['code']}.pdf"
    if not pdf.is_file():
        _convert_with_word(docx, pdf)
    return pdf, pdf_name


def require_generated_docx(generation_id: str, output_dir: Path | None = None) -> None:
    """Refuse prose assistance until a Word file exists for this generation."""
    folder, _meta = _ready_generation(generation_id, output_dir)
    if not (folder / "document.docx").is_file():
        raise PdfNotAvailable()


def insert_generated_prose(
    generation_id: str,
    label: str,
    passage: str,
    output_dir: Path | None = None,
) -> None:
    """Insert a prose passage into an existing Word file, before the origin block.

    The template tables and locked paragraphs stay in place. A previous PDF is
    removed so the next export is built from this updated Word file.
    """
    folder, _meta = _ready_generation(generation_id, output_dir)
    docx = folder / "document.docx"
    if not docx.is_file():
        raise PdfNotAvailable()
    blocks = [_paragraph(label, bold=True)]
    blocks.extend(_paragraph(line) for line in passage.splitlines() if line.strip())
    _rewrite_document(docx, lambda body: _insert_before_origin(body, blocks))
    pdf = folder / "document.pdf"
    if pdf.is_file():
        pdf.unlink()


def _ready_generation(generation_id: str, output_dir: Path | None) -> tuple[Path, dict]:
    if not re.fullmatch(r"[0-9a-f]{32}", generation_id):
        raise GenerationNotFound()
    folder = (output_dir or GENERATED_DIR) / generation_id
    meta_path = folder / "meta.json"
    if not meta_path.is_file():
        raise GenerationNotFound()
    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    if not meta.get("document_generated"):
        raise PdfNotAvailable()
    return folder, meta


def _write_docx(loaded: LoadedTemplate, values: dict[str, str], destination: Path) -> None:
    source = _template_path(loaded)
    replacements = [
        (token, values[field.name])
        for field in loaded.required_fields
        for token in field.tokens
    ]
    with ZipFile(source) as archive, ZipFile(destination, "w") as output:
        for info in archive.infolist():
            data = archive.read(info.filename)
            if _is_story_part(info.filename):
                data = _fill_part(data, replacements, trace=_trace(loaded, values) if info.filename == "word/document.xml" else None)
            new_info = ZipInfo(filename=info.filename, date_time=info.date_time)
            new_info.compress_type = info.compress_type
            new_info.external_attr = info.external_attr
            output.writestr(new_info, data)


def _rewrite_document(docx: Path, mutate) -> None:
    temporary = docx.with_name(docx.name + ".tmp")
    with ZipFile(docx) as archive, ZipFile(temporary, "w") as output:
        for info in archive.infolist():
            data = archive.read(info.filename)
            if info.filename == "word/document.xml":
                data = _mutate_body(data, mutate)
            new_info = ZipInfo(filename=info.filename, date_time=info.date_time)
            new_info.compress_type = info.compress_type
            new_info.external_attr = info.external_attr
            output.writestr(new_info, data)
    temporary.replace(docx)


def _mutate_body(xml: bytes, mutate) -> bytes:
    for prefix, uri in NS_DECL.findall(xml):
        ET.register_namespace(prefix.decode() if prefix else "", uri.decode())
    root = ET.fromstring(xml)
    body = root.find(f"{W}body")
    if body is not None:
        mutate(body)
    serialized = ET.tostring(root, encoding="UTF-8", xml_declaration=False)
    serialized = _restore_root_tag(xml, serialized)
    return _xml_declaration(xml) + serialized


def _insert_before_origin(body: ET.Element, blocks: list[ET.Element]) -> None:
    index = len(list(body))
    for position, child in enumerate(list(body)):
        if child.tag == f"{W}p" and _paragraph_text(child).strip() == "Origine du document":
            index = position
            break
        if child.tag == f"{W}sectPr":
            index = position
    for offset, element in enumerate(blocks):
        body.insert(index + offset, element)


def _paragraph_text(paragraph: ET.Element) -> str:
    return "".join(node.text or "" for node in paragraph.iter(f"{W}t"))


def _template_path(loaded: LoadedTemplate) -> Path:
    from app.catalogue import TEMPLATES_DIR

    return TEMPLATES_DIR / loaded.template_file


def _is_story_part(name: str) -> bool:
    return name == "word/document.xml" or name.startswith(("word/header", "word/footer")) and name.endswith(".xml")


def _fill_part(xml: bytes, replacements: list[tuple[str, str]], trace: list[ET.Element] | None) -> bytes:
    for prefix, uri in NS_DECL.findall(xml):
        ET.register_namespace(prefix.decode() if prefix else "", uri.decode())
    root = ET.fromstring(xml)
    for paragraph in root.iter(f"{W}p"):
        _fill_paragraph(paragraph, replacements)
    if trace:
        body = root.find(f"{W}body")
        if body is not None:
            sect = body.find(f"{W}sectPr")
            index = list(body).index(sect) if sect is not None else len(list(body))
            for offset, element in enumerate(trace):
                body.insert(index + offset, element)
    serialized = ET.tostring(root, encoding="UTF-8", xml_declaration=False)
    # ElementTree drops unused xmlns declarations. Word rejects the package when
    # mc:Ignorable still names those prefixes, so the original root tag is kept.
    serialized = _restore_root_tag(xml, serialized)
    return _xml_declaration(xml) + serialized


def _fill_paragraph(paragraph: ET.Element, replacements: list[tuple[str, str]]) -> None:
    nodes = [node for node in paragraph.iter(f"{W}t")]
    if not nodes or not replacements:
        return
    original = "".join(node.text or "" for node in nodes)
    updated = _substitute(original, replacements)
    if updated == original:
        return
    if _tokens_fit_in_single_runs(original, nodes, replacements):
        for node in nodes:
            if node.text:
                node.text = _substitute(node.text, replacements)
                _keep_spaces(node)
        return
    nodes[0].text = updated
    _keep_spaces(nodes[0])
    for node in nodes[1:]:
        node.text = ""


def _tokens_fit_in_single_runs(original: str, nodes: list[ET.Element], replacements: list[tuple[str, str]]) -> bool:
    for token, _value in replacements:
        expected = original.count(token)
        if expected == 0:
            continue
        found = sum((node.text or "").count(token) for node in nodes)
        if found != expected:
            return False
    return True


def _substitute(text: str, replacements: list[tuple[str, str]]) -> str:
    present = [(token, value) for token, value in replacements if token and token in text]
    if not present:
        return text
    present.sort(key=lambda item: len(item[0]), reverse=True)
    mapping = dict(present)
    pattern = re.compile("|".join(re.escape(token) for token, _value in present))
    return pattern.sub(lambda match: mapping[match.group(0)], text)


def _xml_declaration(xml: bytes) -> bytes:
    if xml.startswith(b"<?xml"):
        end = xml.find(b"?>")
        if end != -1:
            return xml[: end + 2] + b"\n"
    return b"<?xml version='1.0' encoding='UTF-8' standalone='yes'?>\n"


def _restore_root_tag(original: bytes, serialized: bytes) -> bytes:
    original_open = _open_tag(original)
    end = serialized.find(b">")
    if original_open is None or end == -1:
        return serialized
    return original_open + serialized[end + 1 :]


def _open_tag(xml: bytes) -> bytes | None:
    start = 0
    if xml.startswith(b"<?xml"):
        declaration_end = xml.find(b"?>")
        if declaration_end == -1:
            return None
        start = declaration_end + 2
    start = xml.find(b"<", start)
    end = xml.find(b">", start)
    if start == -1 or end == -1:
        return None
    return xml[start : end + 1]


def _keep_spaces(node: ET.Element) -> None:
    if node.text and (node.text[:1].isspace() or node.text[-1:].isspace()):
        node.set(XML_SPACE, "preserve")


def _trace(loaded: LoadedTemplate, values: dict[str, str]) -> list[ET.Element]:
    rows = [
        ("Catégorie", loaded.category_name),
        ("Sous-catégorie", f"{loaded.name} ({loaded.code})"),
    ]
    rows.extend((field.name, values[field.name]) for field in loaded.required_fields)
    blocks: list[ET.Element] = [_paragraph("Origine du document", bold=True)]
    table = ET.Element(f"{W}tbl")
    table_props = ET.SubElement(table, f"{W}tblPr")
    table_width = ET.SubElement(table_props, f"{W}tblW")
    table_width.set(f"{W}w", "5000")
    table_width.set(f"{W}type", "pct")
    borders = ET.SubElement(table_props, f"{W}tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        border = ET.SubElement(borders, f"{W}{edge}")
        border.set(f"{W}val", "single")
        border.set(f"{W}sz", "4")
        border.set(f"{W}space", "0")
        border.set(f"{W}color", "1E4636")
    grid = ET.SubElement(table, f"{W}tblGrid")
    for width in ("3200", "6200"):
        column = ET.SubElement(grid, f"{W}gridCol")
        column.set(f"{W}w", width)
    for label, value in rows:
        row = ET.SubElement(table, f"{W}tr")
        for cell_text in (label, value):
            cell = ET.SubElement(row, f"{W}tc")
            cell.append(_paragraph(cell_text))
    blocks.append(table)
    return blocks


def _paragraph(text: str, bold: bool = False) -> ET.Element:
    paragraph = ET.Element(f"{W}p")
    run = ET.SubElement(paragraph, f"{W}r")
    if bold:
        props = ET.SubElement(run, f"{W}rPr")
        ET.SubElement(props, f"{W}b")
    node = ET.SubElement(run, f"{W}t")
    node.set(XML_SPACE, "preserve")
    node.text = text
    return paragraph


def _convert_with_word(docx: Path, pdf: Path) -> None:
    try:
        import pythoncom
        import win32com.client
    except ImportError as exc:
        raise PdfExportError("L'export PDF nécessite Microsoft Word sur cette machine.") from exc

    pythoncom.CoInitialize()
    word = None
    document = None
    try:
        word = win32com.client.DispatchEx("Word.Application")
        word.Visible = False
        word.DisplayAlerts = 0
        document = word.Documents.Open(str(docx.resolve()), False, True)
        document.ExportAsFixedFormat(str(pdf.resolve()), 17)
    except Exception as exc:
        raise PdfExportError("Le document Word a été généré, mais l'export PDF a échoué.") from exc
    finally:
        if document is not None:
            document.Close(False)
        if word is not None:
            word.Quit()
        pythoncom.CoUninitialize()
