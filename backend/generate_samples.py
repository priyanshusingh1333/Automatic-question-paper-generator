from __future__ import annotations

import json
from pathlib import Path
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer

from app.exporter import export_paper_to_markdown, export_paper_to_pdf
from app.generator import generate_question_paper
from app.models import (
    DifficultyMix,
    PaperConstraints,
    QuestionType,
    QuestionTypeSpec,
)
from app.pdf_parser import parse_document
from app.sample_course import SAMPLE_COURSE_TEXT, SAMPLE_COURSE_TITLE


def create_sample_course_pdf(out_path: Path) -> None:
    doc = SimpleDocTemplate(str(out_path), pagesize=A4, leftMargin=0.75 * inch, rightMargin=0.75 * inch)
    styles = getSampleStyleSheet()
    h_style = ParagraphStyle("ChHead", parent=styles["Heading2"], fontSize=11.5, leading=15, spaceBefore=12, spaceAfter=6)
    b_style = ParagraphStyle("Body", parent=styles["Normal"], fontSize=10, leading=14, spaceAfter=4)
    story = [Paragraph(SAMPLE_COURSE_TITLE, styles["Title"]), Spacer(1, 10)]
    for line in SAMPLE_COURSE_TEXT.strip().splitlines():
        if line.startswith("Chapter "):
            story.append(Paragraph(line, h_style))
        elif line.strip():
            story.append(Paragraph(line, b_style))
    doc.build(story)


def main() -> None:
    root = Path(__file__).resolve().parent.parent
    samples_dir = root / "samples"
    samples_dir.mkdir(parents=True, exist_ok=True)

    course_pdf_path = samples_dir / "sample_course_material.pdf"
    create_sample_course_pdf(course_pdf_path)

    parsed = parse_document(
        filename=course_pdf_path.name,
        file_bytes=course_pdf_path.read_bytes(),
    )

    constraints = PaperConstraints(
        title="CS-402 End-Semester Examination",
        subject="Natural Language Processing & Large Language Models",
        duration_minutes=180,
        question_types=[
            QuestionTypeSpec(question_type=QuestionType.MCQ, count=8, marks_each=1),
            QuestionTypeSpec(question_type=QuestionType.TRUE_FALSE, count=4, marks_each=1),
            QuestionTypeSpec(question_type=QuestionType.FILL_BLANK, count=4, marks_each=2),
            QuestionTypeSpec(question_type=QuestionType.SHORT_ANSWER, count=4, marks_each=5),
            QuestionTypeSpec(question_type=QuestionType.LONG_ANSWER, count=2, marks_each=10),
        ],
        difficulty_mix=DifficultyMix(easy_pct=30, medium_pct=45, hard_pct=25),
        selected_chapters=[ch.id for ch in parsed.chapters],
        llm_provider="fallback",
        use_gemini=False,
    )

    paper = generate_question_paper(parsed.chapters, constraints)

    (samples_dir / "sample_question_paper.pdf").write_bytes(
        export_paper_to_pdf(paper, include_paper=True, include_answer_key=False, include_bloom_tags=True)
    )
    (samples_dir / "sample_answer_key.pdf").write_bytes(
        export_paper_to_pdf(paper, include_paper=False, include_answer_key=True, include_bloom_tags=True)
    )
    (samples_dir / "sample_paper_and_answer_key.md").write_text(
        export_paper_to_markdown(paper, include_paper=True, include_answer_key=True, include_bloom_tags=True),
        encoding="utf-8",
    )
    (samples_dir / "sample_paper_data.json").write_text(
        json.dumps(paper.model_dump(mode="json"), indent=2),
        encoding="utf-8",
    )
    print(f"Generated {paper.total_questions} questions ({paper.total_marks} marks) in {samples_dir}")


if __name__ == "__main__":
    main()
