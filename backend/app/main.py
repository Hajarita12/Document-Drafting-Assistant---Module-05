"""HTTP API. Catalogue, template binding, intake, then Word and PDF export."""

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse

from app.catalogue import Catalogue, build_catalogue
from app.generation import (
    GeneratedDocument,
    GenerationNotFound,
    PdfExportError,
    PdfNotAvailable,
    docx_path,
    export_pdf,
    generate_document,
)
from app.intake import IncompleteIntake, IntakeAccepted, IntakeSubmission, collect_intake
from app.language import (
    EmptyProse,
    LanguageModelUnavailable,
    ProseRequest,
    ProseResult,
    draft_prose,
)
from app.template_binding import LoadedTemplate, TemplateNotFound, load_template

app = FastAPI(title="Document Drafting Assistant", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)


@app.get("/api/catalogue", response_model=Catalogue)
def get_catalogue() -> Catalogue:
    return build_catalogue()


@app.get(
    "/api/catalogue/{category_id}/sub-categories/{code}/template",
    response_model=LoadedTemplate,
)
def get_template(category_id: str, code: str) -> LoadedTemplate:
    try:
        return load_template(category_id, code)
    except TemplateNotFound as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@app.post(
    "/api/catalogue/{category_id}/sub-categories/{code}/intake",
    response_model=IntakeAccepted,
)
def post_intake(category_id: str, code: str, submission: IntakeSubmission) -> IntakeAccepted:
    try:
        return collect_intake(category_id, code, submission.values)
    except TemplateNotFound as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except IncompleteIntake as exc:
        raise HTTPException(
            status_code=422,
            detail={"message": str(exc), "missing": exc.missing},
        ) from exc


@app.post(
    "/api/catalogue/{category_id}/sub-categories/{code}/generate",
    response_model=GeneratedDocument,
)
def post_generate(category_id: str, code: str, submission: IntakeSubmission) -> GeneratedDocument:
    try:
        return generate_document(category_id, code, submission.values)
    except TemplateNotFound as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except IncompleteIntake as exc:
        raise HTTPException(
            status_code=422,
            detail={"message": str(exc), "missing": exc.missing},
        ) from exc


@app.post("/api/generations/{generation_id}/prose", response_model=ProseResult)
def post_prose(generation_id: str, request: ProseRequest) -> ProseResult:
    try:
        return draft_prose(generation_id, request)
    except GenerationNotFound as exc:
        raise HTTPException(status_code=404, detail="Génération inconnue.") from exc
    except PdfNotAvailable as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    except EmptyProse as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except LanguageModelUnavailable as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@app.get("/api/generations/{generation_id}/docx")
def get_docx(generation_id: str) -> FileResponse:
    try:
        path, filename = docx_path(generation_id)
    except GenerationNotFound as exc:
        raise HTTPException(status_code=404, detail="Génération inconnue.") from exc
    except PdfNotAvailable as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    return FileResponse(
        path,
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        filename=filename,
    )


@app.get("/api/generations/{generation_id}/pdf")
def get_pdf(generation_id: str) -> FileResponse:
    try:
        path, filename = export_pdf(generation_id)
    except GenerationNotFound as exc:
        raise HTTPException(status_code=404, detail="Génération inconnue.") from exc
    except PdfNotAvailable as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    except PdfExportError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    return FileResponse(path, media_type="application/pdf", filename=filename)
