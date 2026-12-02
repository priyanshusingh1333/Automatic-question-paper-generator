from __future__ import annotations

import os
from typing import List, Optional, Tuple

from fastapi import FastAPI, File, Form, HTTPException, Query, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response

from .exporter import export_paper_to_markdown, export_paper_to_pdf
from .generator import generate_question_paper
from .groq_client import get_groq_api_key, get_groq_model
from .models import (
    DocumentParseResponse,
    EngineStatusResponse,
    ExportRequest,
    GeneratePaperRequest,
    GeneratedPaper,
)
from .pdf_parser import parse_document, parse_documents
from .sample_course import DEMO_COURSES

app = FastAPI(
    title="Automatic Question Paper Generator API",
    description="Generates constraint-compliant, Bloom-tagged, source-grounded question papers and answer keys.",
    version="1.0.0",
)

DEFAULT_CORS_ORIGINS = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    "http://localhost:4173",
    "http://127.0.0.1:4173",
]


def _get_cors_origins() -> list[str]:
    extra = [
        origin.strip().rstrip("/")
        for origin in os.environ.get("CORS_ORIGINS", "").split(",")
        if origin.strip()
    ]
    # Preserve order while deduplicating
    return list(dict.fromkeys([*DEFAULT_CORS_ORIGINS, *extra]))


app.add_middleware(
    CORSMiddleware,
    allow_origins=_get_cors_origins(),
    allow_origin_regex=r"^https://.*\.vercel\.app$",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["Content-Disposition"],
)


@app.get("/")
@app.get("/api/health")
def health_check() -> dict[str, str | bool]:
    groq_ready = bool(get_groq_api_key())
    return {
        "status": "ok",
        "service": "automatic-question-paper-generator",
        "engine": "groq+grounded-nlp" if groq_ready else "grounded-nlp",
        "groq_configured": groq_ready,
        "llm_required": False,
    }


@app.get("/api/engine-status", response_model=EngineStatusResponse)
def engine_status() -> EngineStatusResponse:
    groq_ready = bool(get_groq_api_key())
    return EngineStatusResponse(
        engine="groq+grounded-nlp" if groq_ready else "grounded-nlp",
        groq_configured=groq_ready,
        groq_model=get_groq_model(),
    )


@app.get("/api/sample-courses")
def list_demo_courses() -> list[dict[str, str]]:
    return [
        {
            "id": course["id"],
            "short_label": course["short_label"],
            "title": course["title"],
            "exam_title": course["exam_title"],
            "subject": course["subject"],
        }
        for course in DEMO_COURSES.values()
    ]


@app.get("/api/sample-course", response_model=DocumentParseResponse)
def get_sample_course(course_id: str = Query(default="nlp-llms")) -> DocumentParseResponse:
    course = DEMO_COURSES.get(course_id) or DEMO_COURSES["nlp-llms"]
    return parse_document(
        filename=f"{course['title']}.txt",
        raw_text=course["text"],
        use_groq=False,
    )


@app.post("/api/parse-document", response_model=DocumentParseResponse)
async def parse_uploaded_document(
    file: UploadFile | None = File(default=None),
    files: List[UploadFile] | None = File(default=None),
    raw_text: str | None = Form(default=None),
    title: str | None = Form(default=None),
    ocr_mode: str = Form(default="auto"),
) -> DocumentParseResponse:
    try:
        uploaded_items: List[UploadFile] = []
        if file is not None:
            uploaded_items.append(file)
        if files:
            uploaded_items.extend(files)

        if uploaded_items:
            file_payloads: List[Tuple[str, bytes]] = []
            for item in uploaded_items:
                file_bytes = await item.read()
                if not file_bytes:
                    raise HTTPException(
                        status_code=400,
                        detail=f"Uploaded file '{item.filename or 'file'}' is empty.",
                    )
                file_payloads.append((item.filename or "course_material.pdf", file_bytes))
            return parse_documents(
                files=file_payloads,
                ocr_mode=ocr_mode,
            )

        if raw_text and raw_text.strip():
            filename = (title or "Pasted Course Material").strip() + ".txt"
            return parse_document(filename=filename, raw_text=raw_text)
        raise HTTPException(
            status_code=400,
            detail="Provide a PDF, image (PNG/JPG/WEBP), text file upload, or raw course text.",
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Failed to parse document: {exc}") from exc


@app.post("/api/generate-paper", response_model=GeneratedPaper)
def generate_paper_endpoint(payload: GeneratePaperRequest) -> GeneratedPaper:
    try:
        return generate_question_paper(
            chapters=payload.chapters,
            constraints=payload.constraints,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Generation failed: {exc}") from exc


@app.post("/api/export/pdf")
def export_pdf_endpoint(payload: ExportRequest) -> Response:
    pdf_bytes = export_paper_to_pdf(
        paper=payload.paper,
        include_paper=payload.include_paper,
        include_answer_key=payload.include_answer_key,
        include_bloom_tags=payload.include_bloom_tags,
    )
    suffix = "combined"
    if payload.include_paper and not payload.include_answer_key:
        suffix = "question-paper"
    elif payload.include_answer_key and not payload.include_paper:
        suffix = "answer-key"
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="{payload.paper.paper_id}-{suffix}.pdf"'
        },
    )


@app.post("/api/export/markdown")
def export_markdown_endpoint(payload: ExportRequest) -> Response:
    md_text = export_paper_to_markdown(
        paper=payload.paper,
        include_paper=payload.include_paper,
        include_answer_key=payload.include_answer_key,
        include_bloom_tags=payload.include_bloom_tags,
    )
    return Response(
        content=md_text.encode("utf-8"),
        media_type="text/markdown; charset=utf-8",
        headers={
            "Content-Disposition": f'attachment; filename="{payload.paper.paper_id}.md"'
        },
    )
