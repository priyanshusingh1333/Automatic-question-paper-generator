from __future__ import annotations

import re
from collections import Counter
from typing import Dict, List, Tuple

from .models import (
    BloomLevel,
    ChapterInput,
    ConstraintComplianceReport,
    DifficultyLevel,
    PaperConstraints,
    QuestionItem,
    QuestionSlot,
    QuestionType,
)

SECTION_NAMES = {
    QuestionType.MCQ: "Section A — Multiple Choice Questions",
    QuestionType.TRUE_FALSE: "Section B — True / False Statements",
    QuestionType.FILL_BLANK: "Section C — Fill in the Blanks",
    QuestionType.SHORT_ANSWER: "Section D — Short Answer Questions",
    QuestionType.LONG_ANSWER: "Section E — Long / Analytical Questions",
}

BLOOM_MAP: Dict[Tuple[DifficultyLevel, QuestionType], List[BloomLevel]] = {
    (DifficultyLevel.EASY, QuestionType.MCQ): [BloomLevel.REMEMBER, BloomLevel.UNDERSTAND],
    (DifficultyLevel.EASY, QuestionType.TRUE_FALSE): [BloomLevel.REMEMBER, BloomLevel.UNDERSTAND],
    (DifficultyLevel.EASY, QuestionType.FILL_BLANK): [BloomLevel.REMEMBER],
    (DifficultyLevel.EASY, QuestionType.SHORT_ANSWER): [BloomLevel.REMEMBER, BloomLevel.UNDERSTAND],
    (DifficultyLevel.EASY, QuestionType.LONG_ANSWER): [BloomLevel.UNDERSTAND],
    (DifficultyLevel.MEDIUM, QuestionType.MCQ): [BloomLevel.UNDERSTAND, BloomLevel.APPLY],
    (DifficultyLevel.MEDIUM, QuestionType.TRUE_FALSE): [BloomLevel.UNDERSTAND, BloomLevel.ANALYZE],
    (DifficultyLevel.MEDIUM, QuestionType.FILL_BLANK): [BloomLevel.UNDERSTAND, BloomLevel.APPLY],
    (DifficultyLevel.MEDIUM, QuestionType.SHORT_ANSWER): [BloomLevel.APPLY, BloomLevel.UNDERSTAND],
    (DifficultyLevel.MEDIUM, QuestionType.LONG_ANSWER): [BloomLevel.APPLY, BloomLevel.ANALYZE],
    (DifficultyLevel.HARD, QuestionType.MCQ): [BloomLevel.ANALYZE, BloomLevel.EVALUATE],
    (DifficultyLevel.HARD, QuestionType.TRUE_FALSE): [BloomLevel.ANALYZE, BloomLevel.EVALUATE],
    (DifficultyLevel.HARD, QuestionType.FILL_BLANK): [BloomLevel.APPLY, BloomLevel.ANALYZE],
    (DifficultyLevel.HARD, QuestionType.SHORT_ANSWER): [BloomLevel.ANALYZE, BloomLevel.EVALUATE],
    (DifficultyLevel.HARD, QuestionType.LONG_ANSWER): [BloomLevel.EVALUATE, BloomLevel.CREATE, BloomLevel.ANALYZE],
}


def compute_difficulty_counts(total_questions: int, easy_pct: int, medium_pct: int, hard_pct: int) -> Dict[DifficultyLevel, int]:
    """Allocate exact integer counts per difficulty using largest-remainder rounding."""
    raw = {
        DifficultyLevel.EASY: total_questions * easy_pct / 100.0,
        DifficultyLevel.MEDIUM: total_questions * medium_pct / 100.0,
        DifficultyLevel.HARD: total_questions * hard_pct / 100.0,
    }
    counts = {k: int(v) for k, v in raw.items()}
    remainder = total_questions - sum(counts.values())
    order = sorted(raw.keys(), key=lambda k: (raw[k] - counts[k], raw[k]), reverse=True)
    for idx in range(remainder):
        counts[order[idx % len(order)]] += 1
    return counts


def select_active_chapters(chapters: List[ChapterInput], selected_chapters: List[str]) -> List[ChapterInput]:
    """Return filtered chapters matching selected IDs or titles, or all chapters if none specified."""
    if not chapters:
        raise ValueError("At least one parsed chapter is required to generate a paper.")
    if not selected_chapters:
        return chapters
    selected_set = {item.strip().lower() for item in selected_chapters if item.strip()}
    filtered = [
        ch for ch in chapters
        if ch.id.lower() in selected_set or ch.title.strip().lower() in selected_set
    ]
    return filtered if filtered else chapters


def build_question_slots(constraints: PaperConstraints, chapters: List[ChapterInput]) -> Tuple[List[QuestionSlot], Dict[str, int]]:
    """Build deterministic question slots that strictly satisfy all paper constraints."""
    active_chapters = select_active_chapters(chapters, constraints.selected_chapters)
    active_specs = [spec for spec in constraints.question_types if spec.count > 0]
    total_questions = sum(spec.count for spec in active_specs)

    diff_counts = compute_difficulty_counts(
        total_questions,
        constraints.difficulty_mix.easy_pct,
        constraints.difficulty_mix.medium_pct,
        constraints.difficulty_mix.hard_pct,
    )

    # Order question types so sections appear in canonical exam progression
    type_order = [
        QuestionType.MCQ,
        QuestionType.TRUE_FALSE,
        QuestionType.FILL_BLANK,
        QuestionType.SHORT_ANSWER,
        QuestionType.LONG_ANSWER,
    ]
    ordered_specs = sorted(active_specs, key=lambda s: type_order.index(s.question_type))

    # Build raw slot templates before assigning difficulties so harder difficulties align naturally with longer answers
    raw_items: List[Tuple[QuestionType, int]] = []
    for spec in ordered_specs:
        for _ in range(spec.count):
            raw_items.append((spec.question_type, spec.marks_each))

    # Assign difficulty pool thoughtfully: Long Answer prefers Hard/Medium; MCQ/TF/FIB get Easy/Medium/Hard proportionally
    difficulty_pool: List[DifficultyLevel] = (
        [DifficultyLevel.EASY] * diff_counts[DifficultyLevel.EASY]
        + [DifficultyLevel.MEDIUM] * diff_counts[DifficultyLevel.MEDIUM]
        + [DifficultyLevel.HARD] * diff_counts[DifficultyLevel.HARD]
    )

    # Distribute difficulties across items by priority: Long Answer -> Hardest first, Objective -> Easiest first
    weight_rank = {
        QuestionType.MCQ: 1,
        QuestionType.TRUE_FALSE: 0,
        QuestionType.FILL_BLANK: 2,
        QuestionType.SHORT_ANSWER: 3,
        QuestionType.LONG_ANSWER: 4,
    }
    indices_by_weight = sorted(range(len(raw_items)), key=lambda idx: weight_rank[raw_items[idx][0]])
    assigned_difficulties: List[DifficultyLevel] = [DifficultyLevel.MEDIUM] * len(raw_items)
    for pos, item_idx in enumerate(indices_by_weight):
        assigned_difficulties[item_idx] = difficulty_pool[pos]

    slots: List[QuestionSlot] = []
    bloom_counter: Dict[Tuple[DifficultyLevel, QuestionType], int] = Counter()

    for slot_idx, (q_type, marks) in enumerate(raw_items):
        diff = assigned_difficulties[slot_idx]
        chapter = active_chapters[slot_idx % len(active_chapters)]
        bloom_candidates = BLOOM_MAP[(diff, q_type)]
        bloom_idx = bloom_counter[(diff, q_type)] % len(bloom_candidates)
        bloom_counter[(diff, q_type)] += 1
        target_bloom = bloom_candidates[bloom_idx]

        slots.append(
            QuestionSlot(
                slot_index=slot_idx + 1,
                section=SECTION_NAMES[q_type],
                question_type=q_type,
                marks=marks,
                difficulty=diff,
                target_bloom=target_bloom,
                chapter_id=chapter.id,
                chapter_title=chapter.title,
            )
        )

    target_diff_dict = {d.value: c for d, c in diff_counts.items()}
    return slots, target_diff_dict


def compute_grounding_overlap(question: QuestionItem, chapter: ChapterInput) -> float:
    """Measure lexical grounding of the question & excerpt against the source chapter."""
    chapter_tokens = set(re.findall(r"\b[a-zA-Z]{4,}\b", chapter.content.lower()))
    if not chapter_tokens:
        return 0.0

    combined_text = f"{question.question_text} {question.correct_answer} {question.source_excerpt}".lower()
    q_tokens = set(re.findall(r"\b[a-zA-Z]{4,}\b", combined_text))
    if not q_tokens:
        return 0.0

    overlap = len(q_tokens & chapter_tokens) / max(1, min(len(q_tokens), 18))
    return round(min(1.0, overlap), 2)


def find_best_excerpt(question_text: str, answer_text: str, chapter_content: str) -> str:
    """Find the most relevant verbatim sentence from chapter_content for grounding."""
    sentences = [
        s.strip()
        for s in re.split(r"(?<=[.!?])\s+", chapter_content.replace("\n", " "))
        if len(s.split()) >= 6
    ]
    if not sentences:
        return chapter_content[:220].strip()

    query_tokens = set(re.findall(r"\b[a-zA-Z]{4,}\b", f"{question_text} {answer_text}".lower()))
    best_sentence = sentences[0]
    best_score = -1
    for sent in sentences:
        sent_tokens = set(re.findall(r"\b[a-zA-Z]{4,}\b", sent.lower()))
        score = len(query_tokens & sent_tokens)
        if score > best_score:
            best_score = score
            best_sentence = sent
    return best_sentence[:280]


def validate_and_compile_report(
    questions: List[QuestionItem],
    slots: List[QuestionSlot],
    chapters: List[ChapterInput],
    constraints: PaperConstraints,
    difficulty_target: Dict[str, int],
) -> Tuple[List[QuestionItem], ConstraintComplianceReport]:
    """Enforce slot invariants, compute grounding scores, and return compliance report."""
    chapter_by_title = {ch.title: ch for ch in chapters}
    fallback_chapter = chapters[0]

    repaired: List[QuestionItem] = []
    for idx, (q, slot) in enumerate(zip(questions, slots), start=1):
        ch = chapter_by_title.get(slot.chapter_title, fallback_chapter)
        excerpt = q.source_excerpt.strip()
        if not excerpt or len(excerpt.split()) < 4:
            excerpt = find_best_excerpt(q.question_text, q.correct_answer, ch.content)

        item = q.model_copy(
            update={
                "number": idx,
                "section": slot.section,
                "question_type": slot.question_type,
                "marks": slot.marks,
                "difficulty": slot.difficulty,
                "chapter": slot.chapter_title,
                "source_excerpt": excerpt,
            }
        )
        overlap = compute_grounding_overlap(item, ch)
        item = item.model_copy(update={"grounding_overlap": overlap})
        repaired.append(item)

    diff_actual = Counter(q.difficulty.value for q in repaired)
    type_actual = Counter(q.question_type.value for q in repaired)
    chapter_dist = Counter(q.chapter for q in repaired)
    bloom_dist = Counter(q.bloom_level.value for q in repaired)

    type_target = {
        spec.question_type.value: spec.count
        for spec in constraints.question_types
        if spec.count > 0
    }

    diff_actual_full = {
        DifficultyLevel.EASY.value: diff_actual.get(DifficultyLevel.EASY.value, 0),
        DifficultyLevel.MEDIUM.value: diff_actual.get(DifficultyLevel.MEDIUM.value, 0),
        DifficultyLevel.HARD.value: diff_actual.get(DifficultyLevel.HARD.value, 0),
    }

    total_questions = len(repaired)
    total_marks = sum(q.marks for q in repaired)
    meets_min = total_questions >= 20 if constraints.enforce_min_questions else total_questions >= 1
    avg_grounding = round(
        sum(q.grounding_overlap for q in repaired) / max(1, total_questions), 2
    )

    notes: List[str] = []
    diff_ok = diff_actual_full == difficulty_target
    type_ok = dict(type_actual) == type_target
    if not diff_ok:
        notes.append("Difficulty distribution adjusted during post-processing.")
    if not type_ok:
        notes.append("Question type counts differ from requested target.")
    if not meets_min:
        notes.append("Paper has fewer than 20 questions.")

    all_ok = meets_min and diff_ok and type_ok

    report = ConstraintComplianceReport(
        total_questions=total_questions,
        total_marks=total_marks,
        meets_min_questions=meets_min,
        difficulty_actual=diff_actual_full,
        difficulty_target=difficulty_target,
        question_type_actual=dict(type_actual),
        question_type_target=type_target,
        chapter_distribution=dict(chapter_dist),
        bloom_distribution=dict(bloom_dist),
        average_grounding_score=avg_grounding,
        all_constraints_satisfied=all_ok,
        notes=notes,
    )
    return repaired, report
