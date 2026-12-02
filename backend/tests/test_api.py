from __future__ import annotations

import io
from unittest.mock import patch

from fastapi.testclient import TestClient
from PIL import Image, ImageDraw
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas

from app.main import app
from app.models import (
    DifficultyMix,
    PaperConstraints,
    QuestionType,
    QuestionTypeSpec,
)
from app.sample_course import SAMPLE_COURSE_TEXT

client = TestClient(app)


def _make_sample_pdf_bytes(text: str) -> bytes:
    buf = io.BytesIO()
    c = canvas.Canvas(buf)
    y = 800
    for line in text.splitlines():
        if y < 50:
            c.showPage()
            y = 800
        c.drawString(40, y, line[:95])
        y -= 14
    c.save()
    return buf.getvalue()


def _make_course_image_bytes(lines: list[str]) -> bytes:
    img = Image.new("RGB", (1100, 700), color="white")
    draw = ImageDraw.Draw(img)
    y = 40
    for line in lines:
        draw.text((40, y), line, fill="black")
        y += 28
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def _make_scanned_pdf_bytes(lines: list[str]) -> bytes:
    png_bytes = _make_course_image_bytes(lines)
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=(595, 842))
    c.drawImage(ImageReader(io.BytesIO(png_bytes)), 30, 320, width=530, height=340)
    c.save()
    return buf.getvalue()


def test_health() -> None:
    res = client.get("/api/health")
    assert res.status_code == 200
    assert res.json()["status"] == "ok"


def test_parse_pdf_document_and_chapters() -> None:
    pdf_bytes = _make_sample_pdf_bytes(SAMPLE_COURSE_TEXT)
    res = client.post(
        "/api/parse-document",
        files={"file": ("nlp_course.pdf", pdf_bytes, "application/pdf")},
    )
    assert res.status_code == 200, res.text
    data = res.json()
    assert data["filename"] == "nlp_course.pdf"
    assert len(data["chapters"]) == 4
    assert data["total_words"] > 400


def test_rejects_fewer_than_20_questions() -> None:
    sample = client.get("/api/sample-course").json()
    payload = {
        "chapters": sample["chapters"],
        "constraints": {
            "title": "Short Quiz",
            "subject": "NLP",
            "duration_minutes": 45,
            "question_types": [
                {"question_type": "MCQ", "count": 5, "marks_each": 1},
            ],
            "difficulty_mix": {"easy_pct": 40, "medium_pct": 40, "hard_pct": 20},
            "use_gemini": False,
        },
    }
    res = client.post("/api/generate-paper", json=payload)
    assert res.status_code == 422


def test_generate_complete_paper_respects_all_constraints() -> None:
    sample = client.get("/api/sample-course").json()
    chapters = sample["chapters"]

    payload = {
        "chapters": chapters,
        "constraints": {
            "title": "CS-402 End-Semester Examination",
            "subject": "Natural Language Processing & LLMs",
            "duration_minutes": 180,
            "question_types": [
                {"question_type": "MCQ", "count": 8, "marks_each": 1},
                {"question_type": "True/False", "count": 4, "marks_each": 1},
                {"question_type": "Fill in the Blank", "count": 4, "marks_each": 2},
                {"question_type": "Short Answer", "count": 4, "marks_each": 5},
                {"question_type": "Long Answer", "count": 2, "marks_each": 10},
            ],
            "difficulty_mix": {"easy_pct": 30, "medium_pct": 45, "hard_pct": 25},
            "selected_chapters": [chapters[0]["id"], chapters[2]["id"], chapters[3]["id"]],
            "use_gemini": False,
        },
    }

    res = client.post("/api/generate-paper", json=payload)
    assert res.status_code == 200, res.text
    paper = res.json()

    # 8 + 4 + 4 + 4 + 2 = 22 questions (>= 20)
    assert paper["total_questions"] == 22
    # 8*1 + 4*1 + 4*2 + 4*5 + 2*10 = 8 + 4 + 8 + 20 + 20 = 60 marks
    assert paper["total_marks"] == 60

    compliance = paper["compliance"]
    assert compliance["meets_min_questions"] is True
    assert compliance["all_constraints_satisfied"] is True
    assert compliance["average_grounding_score"] > 0.3

    # Verify selected chapters filter was respected
    used_chapters = set(compliance["chapter_distribution"].keys())
    assert chapters[1]["title"] not in used_chapters
    assert len(used_chapters) == 3

    # Verify every question has Bloom's tag, answer key, and source excerpt
    for q in paper["questions"]:
        assert q["bloom_level"] in {
            "Remember", "Understand", "Apply", "Analyze", "Evaluate", "Create"
        }
        assert len(q["correct_answer"].strip()) > 0
        assert len(q["source_excerpt"].strip()) > 10

    # Verify PDF & Markdown exports work
    pdf_res = client.post(
        "/api/export/pdf",
        json={"paper": paper, "include_paper": True, "include_answer_key": True, "include_bloom_tags": True},
    )
    assert pdf_res.status_code == 200
    assert pdf_res.content[:4] == b"%PDF"

    md_res = client.post(
        "/api/export/markdown",
        json={"paper": paper, "include_paper": True, "include_answer_key": True, "include_bloom_tags": True},
    )
    assert md_res.status_code == 200
    assert "# CS-402 End-Semester Examination" in md_res.text


def test_parse_image_upload_ocr() -> None:
    lines = [
        "Chapter 1: Operating Systems Fundamentals",
        "An operating system manages computer hardware and software resources.",
        "Process scheduling allocates CPU time among ready processes efficiently.",
        "Virtual memory separates logical memory perceived by users from physical RAM.",
        "Paging divides physical memory into fixed-size frames and logical memory into pages.",
    ]
    img_bytes = _make_course_image_bytes(lines)
    res = client.post(
        "/api/parse-document",
        files={"file": ("notes_page.png", img_bytes, "image/png")},
        data={"ocr_mode": "ocr"},
    )
    assert res.status_code == 200, res.text
    data = res.json()
    assert data["filename"] == "notes_page.png"
    assert "image-ocr" in data["extraction_method"]
    assert data["total_words"] >= 20
    assert len(data["chapters"]) >= 1


def test_parse_scanned_image_only_pdf_ocr() -> None:
    lines = [
        "Chapter 1: Database Normalization",
        "Database normalization organizes relational tables to reduce data redundancy.",
        "First Normal Form requires every table column to hold atomic indivisible values.",
        "Second Normal Form removes partial dependencies on a composite primary key.",
        "Third Normal Form eliminates transitive dependencies between non-key attributes.",
    ]
    scanned_pdf = _make_scanned_pdf_bytes(lines)
    res = client.post(
        "/api/parse-document",
        files={"file": ("scanned_notes.pdf", scanned_pdf, "application/pdf")},
        data={"ocr_mode": "ocr"},
    )
    assert res.status_code == 200, res.text
    data = res.json()
    assert data["filename"] == "scanned_notes.pdf"
    assert "pdf-ocr" in data["extraction_method"]
    assert data["total_words"] >= 20
    assert len(data["chapters"]) >= 1


def test_llm_status_and_local_ollama_generation_with_repair() -> None:
    status_res = client.get("/api/llm-status")
    assert status_res.status_code == 200
    assert "ollama_running" in status_res.json()

    sample = client.get("/api/sample-course").json()
    mock_ollama_status = {
        "ollama_running": True,
        "ollama_url": "http://127.0.0.1:11434",
        "installed_models": ["qwen2.5vl:3b"],
        "recommended_model": "qwen2.5vl:3b",
        "vision_models": ["qwen2.5vl:3b"],
        "recommended_vision_model": "qwen2.5vl:3b",
        "gemini_env_configured": False,
    }
    mock_json_reply = """{
      "questions": [
        {
          "slot_index": 1,
          "bloom_level": "Remember",
          "bloom_rationale": "Assesses factual recall of tokenization.",
          "source_excerpt": "Tokenization splits raw text into subword units.",
          "question_text": "What is the primary purpose of subword tokenization in NLP?",
          "options": ["A. Compressing images", "B. Splitting text into subword units", "C. Sorting arrays", "D. Encrypting payloads"],
          "correct_answer": "B. Splitting text into subword units",
          "answer_explanation": "Subword tokenization breaks text into manageable units.",
          "marking_scheme": ["1 mark for selecting B."]
        }
      ]
    }"""

    payload = {
        "chapters": sample["chapters"],
        "constraints": {
            "title": "Local LLM Exam",
            "subject": "NLP",
            "duration_minutes": 120,
            "question_types": [
                {"question_type": "MCQ", "count": 10, "marks_each": 1},
                {"question_type": "True/False", "count": 5, "marks_each": 1},
                {"question_type": "Short Answer", "count": 5, "marks_each": 3},
            ],
            "difficulty_mix": {"easy_pct": 40, "medium_pct": 40, "hard_pct": 20},
            "llm_provider": "ollama",
            "local_model": "qwen2.5vl:3b",
        },
    }

    with (
        patch("app.generator.get_ollama_status", return_value=mock_ollama_status),
        patch("app.generator.chat_json_completion", return_value=mock_json_reply),
    ):
        res = client.post("/api/generate-paper", json=payload)

    assert res.status_code == 200, res.text
    paper = res.json()
    assert paper["total_questions"] == 20
    assert "local-ollama" in paper["generation_mode"]
    assert paper["compliance"]["all_constraints_satisfied"] is True


def test_all_demo_courses_generate_clean_papers() -> None:
    courses_res = client.get("/api/sample-courses")
    assert courses_res.status_code == 200
    courses = courses_res.json()
    assert len(courses) >= 3

    for course in courses:
        parsed = client.get(f"/api/sample-course?course_id={course['id']}").json()
        assert len(parsed["chapters"]) == 4
        payload = {
            "chapters": parsed["chapters"],
            "constraints": {
                "title": course["exam_title"],
                "subject": course["subject"],
                "duration_minutes": 180,
                "question_types": [
                    {"question_type": "MCQ", "count": 8, "marks_each": 1},
                    {"question_type": "True/False", "count": 4, "marks_each": 1},
                    {"question_type": "Fill in the Blank", "count": 4, "marks_each": 2},
                    {"question_type": "Short Answer", "count": 4, "marks_each": 5},
                    {"question_type": "Long Answer", "count": 2, "marks_each": 10},
                ],
                "difficulty_mix": {"easy_pct": 30, "medium_pct": 45, "hard_pct": 25},
                "llm_provider": "fallback",
                "use_gemini": False,
            },
        }
        gen_res = client.post("/api/generate-paper", json=payload)
        assert gen_res.status_code == 200, gen_res.text
        paper = gen_res.json()
        assert paper["total_questions"] == 22
        assert paper["total_marks"] == 60
        assert paper["compliance"]["all_constraints_satisfied"] is True
        assert paper["compliance"]["average_grounding_score"] >= 0.4
