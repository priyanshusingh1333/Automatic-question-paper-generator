from __future__ import annotations

import io
from collections import defaultdict
from html import escape
from typing import List

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import (
    HRFlowable,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from .models import GeneratedPaper, QuestionItem


def export_paper_to_markdown(
    paper: GeneratedPaper,
    include_paper: bool = True,
    include_answer_key: bool = True,
    include_bloom_tags: bool = True,
) -> str:
    """Render the generated paper and/or answer key as clean Markdown."""
    lines: List[str] = []
    lines.append(f"# {paper.title}")
    lines.append(
        f"**Subject:** {paper.subject} | **Duration:** {paper.duration_minutes} mins | "
        f"**Total Marks:** {paper.total_marks} | **Total Questions:** {paper.total_questions}"
    )
    lines.append("")
    lines.append(f"> **Instructions:** {paper.instructions}")
    lines.append("")

    if include_paper:
        by_section: dict[str, List[QuestionItem]] = defaultdict(list)
        for q in paper.questions:
            by_section[q.section].append(q)

        for section, items in by_section.items():
            section_marks = sum(q.marks for q in items)
            lines.append(f"## {section} ({section_marks} Marks)")
            lines.append("")
            for q in items:
                tag_parts = [f"{q.marks} Marks", q.difficulty.value]
                if include_bloom_tags:
                    tag_parts.append(f"Bloom: {q.bloom_level.value}")
                tag_parts.append(q.chapter)
                lines.append(f"**Q{q.number}.** {q.question_text}  ")
                lines.append(f"*[{' | '.join(tag_parts)}]*")
                if q.options:
                    lines.append("")
                    for opt in q.options:
                        lines.append(f"- {opt}")
                lines.append("")

    if include_answer_key:
        if include_paper:
            lines.append("---")
            lines.append("")
        lines.append(f"# Answer Key & Bloom's Taxonomy Blueprint — {paper.title}")
        lines.append("")
        for q in paper.questions:
            lines.append(
                f"### Q{q.number} [{q.question_type.value} | {q.marks} Marks | "
                f"{q.difficulty.value} | Bloom: {q.bloom_level.value} | {q.chapter}]"
            )
            lines.append(f"- **Answer:** {q.correct_answer}")
            lines.append(f"- **Explanation:** {q.answer_explanation}")
            lines.append(f"- **Bloom's Rationale:** {q.bloom_rationale}")
            lines.append(f"- **Source Grounding:** \"{q.source_excerpt}\"")
            if q.marking_scheme:
                lines.append("- **Marking Scheme:**")
                for step in q.marking_scheme:
                    lines.append(f"  - {step}")
            lines.append("")

    return "\n".join(lines)


def export_paper_to_pdf(
    paper: GeneratedPaper,
    include_paper: bool = True,
    include_answer_key: bool = True,
    include_bloom_tags: bool = True,
) -> bytes:
    """Render a publication-ready PDF for the question paper and/or answer key."""
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=0.7 * inch,
        rightMargin=0.7 * inch,
        topMargin=0.65 * inch,
        bottomMargin=0.65 * inch,
        title=paper.title,
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "ExamTitle",
        parent=styles["Heading1"],
        fontSize=16,
        leading=20,
        textColor=colors.HexColor("#1e1b4b"),
        spaceAfter=4,
    )
    meta_style = ParagraphStyle(
        "ExamMeta",
        parent=styles["Normal"],
        fontSize=9.5,
        leading=13,
        textColor=colors.HexColor("#334155"),
        spaceAfter=6,
    )
    section_style = ParagraphStyle(
        "SectionHeader",
        parent=styles["Heading2"],
        fontSize=12,
        leading=15,
        textColor=colors.HexColor("#312e81"),
        spaceBefore=12,
        spaceAfter=6,
    )
    question_style = ParagraphStyle(
        "QuestionBody",
        parent=styles["Normal"],
        fontSize=10,
        leading=14,
        textColor=colors.HexColor("#0f172a"),
        spaceBefore=4,
        spaceAfter=3,
    )
    tag_style = ParagraphStyle(
        "QuestionTag",
        parent=styles["Normal"],
        fontSize=8.5,
        leading=11,
        textColor=colors.HexColor("#6366f1"),
        spaceAfter=4,
    )
    option_style = ParagraphStyle(
        "OptionLine",
        parent=styles["Normal"],
        fontSize=9.5,
        leading=13,
        leftIndent=18,
        textColor=colors.HexColor("#1e293b"),
        spaceAfter=2,
    )
    answer_style = ParagraphStyle(
        "AnswerBody",
        parent=styles["Normal"],
        fontSize=9.5,
        leading=13,
        leftIndent=10,
        textColor=colors.HexColor("#0f172a"),
        spaceAfter=3,
    )

    story = []

    if include_paper:
        story.append(Paragraph(escape(paper.title), title_style))
        story.append(
            Paragraph(
                f"<b>Subject:</b> {escape(paper.subject)} &nbsp;|&nbsp; "
                f"<b>Time:</b> {paper.duration_minutes} mins &nbsp;|&nbsp; "
                f"<b>Max Marks:</b> {paper.total_marks} &nbsp;|&nbsp; "
                f"<b>Questions:</b> {paper.total_questions}",
                meta_style,
            )
        )
        story.append(
            Paragraph(f"<b>General Instructions:</b> {escape(paper.instructions)}", meta_style)
        )
        story.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor("#cbd5e1")))
        story.append(Spacer(1, 6))

        by_section: dict[str, List[QuestionItem]] = defaultdict(list)
        for q in paper.questions:
            by_section[q.section].append(q)

        for section, items in by_section.items():
            sec_marks = sum(q.marks for q in items)
            story.append(Paragraph(f"{escape(section)} ({sec_marks} Marks)", section_style))
            for q in items:
                story.append(
                    Paragraph(
                        f"<b>Q{q.number}.</b> {escape(q.question_text)} <b>[{q.marks} Marks]</b>",
                        question_style,
                    )
                )
                tags = [q.difficulty.value, q.chapter]
                if include_bloom_tags:
                    tags.insert(0, f"Bloom: {q.bloom_level.value}")
                story.append(Paragraph(escape(" • ".join(tags)), tag_style))
                if q.options:
                    for opt in q.options:
                        story.append(Paragraph(escape(opt), option_style))
                story.append(Spacer(1, 4))

    if include_answer_key:
        if include_paper:
            story.append(PageBreak())
        story.append(Paragraph(f"Answer Key & Assessment Blueprint — {escape(paper.title)}", title_style))
        story.append(
            Paragraph(
                f"<b>Subject:</b> {escape(paper.subject)} &nbsp;|&nbsp; "
                f"<b>Mode:</b> {escape(paper.generation_mode)} &nbsp;|&nbsp; "
                f"<b>Grounding Score:</b> {int(paper.compliance.average_grounding_score * 100)}%",
                meta_style,
            )
        )
        story.append(Spacer(1, 6))

        # Summary table for Bloom & Difficulty distribution
        bloom_rows = [["Bloom's Level", "Questions"]] + [
            [k, str(v)] for k, v in paper.compliance.bloom_distribution.items()
        ]
        table = Table(bloom_rows, colWidths=[2.4 * inch, 1.2 * inch], hAlign="LEFT")
        table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#312e81")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("FONTSIZE", (0, 0), (-1, -1), 9),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f8fafc")]),
                ]
            )
        )
        story.append(table)
        story.append(Spacer(1, 10))

        for q in paper.questions:
            story.append(
                Paragraph(
                    f"<b>Q{q.number}</b> ({escape(q.question_type.value)} | {q.marks} Marks | "
                    f"{escape(q.difficulty.value)} | Bloom: {escape(q.bloom_level.value)})",
                    question_style,
                )
            )
            story.append(
                Paragraph(
                    f"<b>Answer:</b> {escape(q.correct_answer).replace(chr(10), '<br/>')}",
                    answer_style,
                )
            )
            story.append(
                Paragraph(f"<b>Explanation:</b> {escape(q.answer_explanation)}", answer_style)
            )
            story.append(
                Paragraph(f"<b>Bloom Rationale:</b> {escape(q.bloom_rationale)}", answer_style)
            )
            story.append(
                Paragraph(
                    f"<b>Source Grounding ({escape(q.chapter)}):</b> <i>\"{escape(q.source_excerpt)}\"</i>",
                    answer_style,
                )
            )
            if q.marking_scheme:
                rubric_html = "<br/>".join(f"• {escape(step)}" for step in q.marking_scheme)
                story.append(Paragraph(f"<b>Marking Scheme:</b><br/>{rubric_html}", answer_style))
            story.append(HRFlowable(width="100%", thickness=0.4, color=colors.HexColor("#e2e8f0")))
            story.append(Spacer(1, 4))

    doc.build(story)
    return buffer.getvalue()
