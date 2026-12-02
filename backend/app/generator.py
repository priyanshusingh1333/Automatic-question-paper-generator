from __future__ import annotations

import json
import re
import uuid
from datetime import datetime, timezone
from typing import Dict, List, Optional, Tuple

from .constraint_engine import (
    build_question_slots,
    validate_and_compile_report,
)
from .groq_client import get_groq_api_key, get_groq_model, groq_chat_json
from .models import (
    BloomLevel,
    ChapterInput,
    GeneratedPaper,
    PaperConstraints,
    QuestionItem,
    QuestionSlot,
    QuestionType,
)

BLOOM_RATIONALE_TEMPLATES = {
    BloomLevel.REMEMBER: "Assesses recall of foundational terminology and facts directly stated in the source material.",
    BloomLevel.UNDERSTAND: "Evaluates comprehension of core mechanisms, definitions, and relationships explained in the chapter.",
    BloomLevel.APPLY: "Tests ability to apply chapter concepts and principles to concrete scenarios or problem contexts.",
    BloomLevel.ANALYZE: "Requires breaking down components, comparing trade-offs, or examining cause-and-effect relationships.",
    BloomLevel.EVALUATE: "Assesses critical judgment regarding effectiveness, limitations, or design choices from the material.",
    BloomLevel.CREATE: "Requires synthesizing concepts from the chapter to propose or design a structured solution.",
}

DEFINITION_PATTERN = re.compile(
    r"^([A-Z][A-Za-z0-9\-\(\)\s]{2,55}?)\s+(?:is|are|refers to|represents|denotes|means)\s+(.{20,220})\.?$"
)

ACTION_PATTERN = re.compile(
    r"^([A-Z][A-Za-z0-9\-\(\)\s]{2,55}?)\s+"
    r"(is|are|refers to|represents|denotes|means|measures|reduces|prevents|optimizes|trains|grounds|"
    r"splits|maps|projects|injects|eliminates|separates|divides|allocates|organizes|acts as|stores|"
    r"saves|selects|assigns|mitigates|simplifies|simplify|transforms|learns|factorizes|combines|"
    r"enforces|guarantees|records|maintains|accelerates|avoids|evicts|happens when|occurs when|"
    r"arises when|provides|decomposes|strengthens|requires|removes|weights|estimate|estimates|"
    r"computes|freezes|predicts|predict|uses|use)\s+(.{15,240})\.?$"
)

GENERIC_TERM_BLOCKLIST = {
    "because", "through", "between", "within", "during", "system", "systems", "process",
    "models", "model", "dimension", "dimensions", "processing", "corpus", "knowledge",
    "architectures", "architecture", "representations", "representation", "relationships",
    "relationship", "extremely", "sequentially", "inherently", "drastically", "comprising",
    "combining", "preventing", "external", "intermediate", "pre-trained", "standardized",
    "continuous", "variable", "discrete", "smaller", "adjacent", "frequent", "canonical",
}


def _short_chapter_label(title: str) -> str:
    return re.sub(r"^(?:chapter|unit|module|lesson|part|section)\s+\d+\s*[:.\-]\s*", "", title, flags=re.IGNORECASE).strip() or title


def _is_clean_term(term: str) -> bool:
    t = term.strip(" .,:;()[]{}\"'")
    if len(t) < 3:
        return False
    if re.match(r"^[A-Z]{1,5}-\d{2,4}$", t):
        return False
    low = t.lower()
    if low in GENERIC_TERM_BLOCKLIST:
        return False
    if " " not in t and low.endswith(("ly", "ing", "ed")) and not t.isupper():
        return False
    return True


def _split_sentences(text: str) -> List[str]:
    raw = re.split(r"(?<=[.!?])\s+", text.replace("\n", " "))
    sentences = [s.strip() for s in raw if 7 <= len(s.split()) <= 55]
    return sentences


def _pick_sentence_and_term(
    chapter: ChapterInput,
    used_indices: set[int],
    slot_index: int,
) -> Tuple[str, str, int, List[str]]:
    sentences = _split_sentences(chapter.content)
    if not sentences:
        fallback = chapter.content[:240].strip()
        concept = chapter.key_concepts[0] if chapter.key_concepts else _short_chapter_label(chapter.title)
        return fallback, concept, 0, [fallback]

    available = [i for i in range(len(sentences)) if i not in used_indices]
    if not available:
        available = list(range(len(sentences)))

    chosen_idx = available[slot_index % len(available)]
    used_indices.add(chosen_idx)
    sentence = sentences[chosen_idx]

    # 1. Prefer the grammatical subject of the sentence when it matches a clean technical term
    action_match = ACTION_PATTERN.match(sentence)
    if action_match:
        subj = action_match.group(1).strip()
        if 1 <= len(subj.split()) <= 6 and _is_clean_term(subj):
            return sentence, subj, chosen_idx, sentences

    # 2. Otherwise pick the longest clean key concept present in the sentence
    matched_concept = None
    clean_concepts = [c for c in chapter.key_concepts if _is_clean_term(c)]
    for concept in sorted(clean_concepts, key=len, reverse=True):
        if len(concept) >= 3 and re.search(rf"(?<!-)\b{re.escape(concept)}\b(?!-)", sentence, flags=re.IGNORECASE):
            matched_concept = concept
            break

    # 3. Fallback to capitalized technical terms or acronyms inside the sentence
    if not matched_concept:
        cap_phrases = re.findall(r"\b([A-Z][A-Za-z0-9\-]+(?:\s+[A-Z][A-Za-z0-9\-]+){0,2})\b", sentence)
        valid_caps = [p for p in cap_phrases if _is_clean_term(p)]
        if valid_caps:
            matched_concept = max(valid_caps, key=len)
        else:
            matched_concept = clean_concepts[0] if clean_concepts else _short_chapter_label(chapter.title)

    return sentence, matched_concept, chosen_idx, sentences


def _collect_distractor_pool(chapters: List[ChapterInput], exclude_term: str) -> List[str]:
    pool: List[str] = []
    seen = {exclude_term.lower()}

    def _add(term: str) -> None:
        cleaned = term.strip(" .,:;")
        low = cleaned.lower()
        if low not in seen and _is_clean_term(cleaned) and len(cleaned) >= 3:
            if low not in exclude_term.lower() and exclude_term.lower() not in low:
                pool.append(cleaned)
                seen.add(low)

    for ch in chapters:
        for sent in _split_sentences(ch.content):
            m = ACTION_PATTERN.match(sent)
            if m and len(m.group(1).split()) <= 6:
                _add(m.group(1))
        for concept in ch.key_concepts:
            _add(concept)

    defaults = [
        "Heuristic Approximation",
        "Static Partitioning",
        "Sequential Bottleneck",
        "Deterministic Normalization",
        "Distributed Consensus",
        "Stochastic Regularization",
    ]
    for item in defaults:
        _add(item)
    return pool


def _collect_clause_distractors(
    chapters: List[ChapterInput],
    exclude_sentence: str,
) -> List[str]:
    clauses: List[str] = []
    for ch in chapters:
        for sent in _split_sentences(ch.content):
            if sent == exclude_sentence:
                continue
            m = ACTION_PATTERN.match(sent)
            if m:
                verb = m.group(2).strip()
                rest = m.group(3).strip().rstrip(".")
                if verb == "is" or verb == "are":
                    clause = f"{verb.capitalize()} {rest}"
                else:
                    clause = f"{verb.capitalize()} {rest}"
                if 20 <= len(clause) <= 135:
                    clauses.append(clause)
    return clauses


def _find_supporting_sentence(sentences: List[str], concept: str, exclude_idx: int) -> str:
    for idx, sent in enumerate(sentences):
        if idx != exclude_idx and re.search(rf"\b{re.escape(concept)}\b", sent, flags=re.IGNORECASE):
            return sent
    if len(sentences) > 1:
        return sentences[(exclude_idx + 1) % len(sentences)]
    return ""


def _build_fallback_question(
    slot: QuestionSlot,
    chapter: ChapterInput,
    all_chapters: List[ChapterInput],
    used_sentences: Dict[str, set[int]],
) -> QuestionItem:
    used_set = used_sentences.setdefault(chapter.id, set())
    sentence, concept, chosen_idx, sentences = _pick_sentence_and_term(chapter, used_set, slot.slot_index)
    distractors = _collect_distractor_pool(all_chapters, concept)
    bloom = slot.target_bloom
    short_ch = _short_chapter_label(chapter.title)

    excerpt = sentence if len(sentence) <= 260 else sentence[:257] + "..."

    if slot.question_type == QuestionType.MCQ:
        action_match = ACTION_PATTERN.match(sentence)
        clause_distractors = _collect_clause_distractors(all_chapters, sentence)

        # Alternate between Concept-Identification MCQs and Function/Description MCQs
        use_description_style = (
            action_match is not None
            and slot.slot_index % 2 == 1
            and len(clause_distractors) >= 3
            and len(action_match.group(3)) <= 125
        )

        if use_description_style and action_match:
            subj = action_match.group(1).strip()
            verb = action_match.group(2).strip()
            rest = action_match.group(3).strip().rstrip(".")
            correct = f"{verb.capitalize()} {rest}"
            q_text = f"In {short_ch}, which statement accurately describes {subj}?"
            step = max(1, (slot.slot_index * 3) % len(clause_distractors))
            rotated_clauses = clause_distractors[step:] + clause_distractors[:step]
            local_distractors = rotated_clauses[:3]
        elif action_match:
            subj = action_match.group(1).strip()
            verb = action_match.group(2).strip()
            rest = action_match.group(3).strip().rstrip(".")
            q_text = f"In {short_ch}, which concept {verb} {rest}?"
            correct = subj
            pool = _collect_distractor_pool(all_chapters, correct)
            offset = (slot.slot_index * 3) % max(1, len(pool))
            rotated_pool = pool[offset:] + pool[:offset]
            local_distractors = rotated_pool[:3]
        else:
            masked = re.sub(rf"(?<!-)\b{re.escape(concept)}\b(?!-)", "________", sentence, count=1, flags=re.IGNORECASE)
            if masked == sentence:
                q_text = f"According to {short_ch}, which concept is explained by: \"{excerpt}\"?"
            else:
                q_text = f"In {short_ch}, select the term that accurately completes the statement: \"{masked}\""
            correct = concept
            offset = (slot.slot_index * 3) % max(1, len(distractors))
            rotated_pool = distractors[offset:] + distractors[:offset]
            local_distractors = rotated_pool[:3]

        local_distractors = [d for d in local_distractors if d.lower() != correct.lower()][:3]
        for pad in ["Heuristic Approximation", "Static Partitioning", "Sequential Bottleneck", "Stochastic Regularization"]:
            if len(local_distractors) >= 3:
                break
            if pad.lower() != correct.lower() and all(pad.lower() != d.lower() for d in local_distractors):
                local_distractors.append(pad)

        raw_options = [correct] + local_distractors[:3]
        shift = slot.slot_index % 4
        rotated = raw_options[-shift:] + raw_options[:-shift] if shift else raw_options
        labels = ["A", "B", "C", "D"]
        labeled_options = [f"{labels[i]}. {opt}" for i, opt in enumerate(rotated)]
        correct_label = labels[rotated.index(correct)]

        return QuestionItem(
            id=f"q-{slot.slot_index}",
            number=slot.slot_index,
            section=slot.section,
            question_type=slot.question_type,
            marks=slot.marks,
            difficulty=slot.difficulty,
            bloom_level=bloom,
            bloom_rationale=BLOOM_RATIONALE_TEMPLATES[bloom],
            chapter=chapter.title,
            source_excerpt=excerpt,
            question_text=q_text,
            options=labeled_options,
            correct_answer=f"{correct_label}. {correct}",
            answer_explanation=f"From {short_ch}: {excerpt}",
            marking_scheme=[f"{slot.marks} {'mark' if slot.marks == 1 else 'marks'} for selecting {correct_label}."],
        )

    if slot.question_type == QuestionType.TRUE_FALSE:
        make_false = (slot.slot_index % 2 == 0)
        action_match = ACTION_PATTERN.match(sentence)
        if make_false and distractors:
            replacement = distractors[(slot.slot_index * 2) % len(distractors)]
            if action_match:
                subj = action_match.group(1).strip()
                verb = action_match.group(2).strip()
                rest = action_match.group(3).strip().rstrip(".")
                altered = f"{replacement} {verb} {rest}."
                q_text = f"State whether the following statement is True or False: \"{altered}\""
                correct = "False"
                explanation = f"False. In {short_ch}, this property describes '{subj}', not '{replacement}': {excerpt}"
            else:
                altered = re.sub(rf"(?<!-)\b{re.escape(concept)}\b(?!-)", replacement, sentence, count=1, flags=re.IGNORECASE)
                if altered != sentence:
                    q_text = f"State whether the following statement is True or False: \"{altered}\""
                    correct = "False"
                    explanation = f"False. In {short_ch}, the source refers to '{concept}' rather than '{replacement}': {excerpt}"
                else:
                    q_text = f"State whether the following statement is True or False: \"{sentence} (This operates completely independently of {concept}.)\""
                    correct = "False"
                    explanation = f"False. According to {short_ch}, {concept} is directly involved: {excerpt}"
        else:
            q_text = f"State whether the following statement is True or False: \"{sentence}\""
            correct = "True"
            explanation = f"True. Directly supported by {short_ch}: {excerpt}"

        return QuestionItem(
            id=f"q-{slot.slot_index}",
            number=slot.slot_index,
            section=slot.section,
            question_type=slot.question_type,
            marks=slot.marks,
            difficulty=slot.difficulty,
            bloom_level=bloom,
            bloom_rationale=BLOOM_RATIONALE_TEMPLATES[bloom],
            chapter=chapter.title,
            source_excerpt=excerpt,
            question_text=q_text,
            options=["True", "False"],
            correct_answer=correct,
            answer_explanation=explanation,
            marking_scheme=[f"{slot.marks} {'mark' if slot.marks == 1 else 'marks'} for identifying '{correct}' with brief justification."],
        )

    if slot.question_type == QuestionType.FILL_BLANK:
        masked = re.sub(rf"(?<!-)\b{re.escape(concept)}\b(?!-)", "__________", sentence, count=1, flags=re.IGNORECASE)
        if masked == sentence:
            q_text = f"Complete the statement from {short_ch}: In the context \"{excerpt}\", the central concept referenced is __________."
        else:
            q_text = f"Fill in the blank ({short_ch}): {masked}"
        return QuestionItem(
            id=f"q-{slot.slot_index}",
            number=slot.slot_index,
            section=slot.section,
            question_type=slot.question_type,
            marks=slot.marks,
            difficulty=slot.difficulty,
            bloom_level=bloom,
            bloom_rationale=BLOOM_RATIONALE_TEMPLATES[bloom],
            chapter=chapter.title,
            source_excerpt=excerpt,
            question_text=q_text,
            options=None,
            correct_answer=concept,
            answer_explanation=f"The missing term '{concept}' comes directly from {short_ch}: {excerpt}",
            marking_scheme=[f"{slot.marks} {'mark' if slot.marks == 1 else 'marks'} for exact term '{concept}' (or accepted equivalent)."],
        )

    clean_other = [
        c for c in chapter.key_concepts
        if c.lower() != concept.lower() and _is_clean_term(c)
    ]
    secondary_concept = clean_other[slot.slot_index % len(clean_other)] if clean_other else "supporting chapter mechanisms"
    supporting = _find_supporting_sentence(sentences, secondary_concept, chosen_idx)

    if slot.question_type == QuestionType.SHORT_ANSWER:
        verb_prompts = {
            BloomLevel.REMEMBER: f"Define {concept} in the context of {short_ch} and state its primary purpose.",
            BloomLevel.UNDERSTAND: f"Explain how {concept} works in {short_ch} and how it relates to {secondary_concept}.",
            BloomLevel.APPLY: f"Describe a practical scenario in {short_ch} where {concept} is applied and explain the expected outcome.",
            BloomLevel.ANALYZE: f"Analyze the role of {concept} in {short_ch} and compare it with {secondary_concept}.",
            BloomLevel.EVALUATE: f"Evaluate one key strength and one limitation or trade-off of {concept} discussed in {short_ch}.",
            BloomLevel.CREATE: f"Outline a concise workflow combining {concept} and {secondary_concept} to address a task in {short_ch}.",
        }
        q_text = verb_prompts[bloom]
        ans = f"{excerpt} Additionally, {supporting}" if supporting and supporting != excerpt else excerpt
        rubric = [
            f"{max(1, slot.marks // 2)} mark(s): Accurate explanation of {concept} grounded in the source text.",
            f"{max(1, slot.marks - max(1, slot.marks // 2))} mark(s): Clear connection to {secondary_concept} or practical impact.",
        ]
        return QuestionItem(
            id=f"q-{slot.slot_index}",
            number=slot.slot_index,
            section=slot.section,
            question_type=slot.question_type,
            marks=slot.marks,
            difficulty=slot.difficulty,
            bloom_level=bloom,
            bloom_rationale=BLOOM_RATIONALE_TEMPLATES[bloom],
            chapter=chapter.title,
            source_excerpt=excerpt,
            question_text=q_text,
            options=None,
            correct_answer=ans,
            answer_explanation=f"Expected response synthesizes core statements from {short_ch}.",
            marking_scheme=rubric,
        )

    # Long Answer
    long_prompts = {
        BloomLevel.UNDERSTAND: f"Provide a comprehensive explanation of {concept} and {secondary_concept} in {short_ch}, detailing their underlying principles and workflow.",
        BloomLevel.APPLY: f"Demonstrate how {concept} and {secondary_concept} from {short_ch} can be applied end-to-end to solve a real-world problem. Illustrate each step clearly.",
        BloomLevel.ANALYZE: f"Critically analyze the mechanism, trade-offs, and interactions between {concept} and {secondary_concept} as presented in {short_ch}.",
        BloomLevel.EVALUATE: f"Evaluate the effectiveness, assumptions, and potential limitations of {concept} in {short_ch}. Justify when alternatives such as {secondary_concept} should be preferred.",
        BloomLevel.CREATE: f"Design a structured pipeline incorporating {concept} and {secondary_concept} based on {short_ch}. Specify inputs, processing stages, and evaluation criteria.",
        BloomLevel.REMEMBER: f"Summarize the core mechanisms, stages, and key properties of {concept} and {secondary_concept} covered in {short_ch}.",
    }
    q_text = long_prompts[bloom]
    third_sentence = sentences[(chosen_idx + 2) % len(sentences)] if len(sentences) > 2 else ""
    ans_parts = [
        f"1. Core Principle ({concept}): {excerpt}",
        f"2. Mechanism & Comparison ({secondary_concept}): {supporting}",
    ]
    if third_sentence and third_sentence != supporting and third_sentence != excerpt:
        ans_parts.append(f"3. Practical Implications: {third_sentence}")
    ans = "\n".join(ans_parts)

    m1 = max(1, slot.marks // 3)
    m2 = max(1, slot.marks // 3)
    m3 = max(1, slot.marks - m1 - m2)
    rubric = [
        f"{m1} mark(s): Clear conceptual foundation of {concept} aligned with source material.",
        f"{m2} mark(s): Detailed analysis/application connecting {secondary_concept} and mechanisms.",
        f"{m3} mark(s): Structured reasoning, trade-offs/limitations, and coherent presentation.",
    ]
    return QuestionItem(
        id=f"q-{slot.slot_index}",
        number=slot.slot_index,
        section=slot.section,
        question_type=slot.question_type,
        marks=slot.marks,
        difficulty=slot.difficulty,
        bloom_level=bloom,
        bloom_rationale=BLOOM_RATIONALE_TEMPLATES[bloom],
        chapter=chapter.title,
        source_excerpt=excerpt,
        question_text=q_text,
        options=None,
        correct_answer=ans,
        answer_explanation=f"Comprehensive model answer grounded across key paragraphs of {chapter.title}.",
        marking_scheme=rubric,
    )


def _build_groq_batch_prompt(
    slots: List[QuestionSlot],
    chapters_by_id: Dict[str, ChapterInput],
    max_chapter_chars: int = 3800,
) -> str:
    relevant_chapters: Dict[str, ChapterInput] = {}
    for slot in slots:
        ch = chapters_by_id[slot.chapter_id]
        relevant_chapters[ch.id] = ch

    chapters_context = "\n\n".join(
        f"=== CHAPTER {ch.id}: {ch.title} ===\n{ch.content[:max_chapter_chars]}"
        for ch in relevant_chapters.values()
    )

    slot_specs = [
        {
            "slot_index": s.slot_index,
            "question_type": s.question_type.value,
            "marks": s.marks,
            "difficulty": s.difficulty.value,
            "target_bloom": s.target_bloom.value,
            "chapter_title": s.chapter_title,
        }
        for s in slots
    ]

    return f"""You are an expert university exam paper designer.
Generate accurate, unambiguous exam questions strictly grounded in the COURSE MATERIAL below.
Every question MUST be directly answerable from the assigned chapter and include a short verbatim `source_excerpt` copied from that chapter.

COURSE MATERIAL:
{chapters_context}

QUESTION SLOTS TO GENERATE (one JSON object per slot_index):
{json.dumps(slot_specs, indent=2)}

STRICT RULES:
1. Output a valid JSON object with shape {{"questions": [ ... ]}}, containing one object per slot_index.
2. Follow `question_type` strictly:
   - "MCQ": provide exactly 4 distinct options ("A. ...", "B. ...", "C. ...", "D. ...") and set "correct_answer" to the exact matching option string (e.g., "B. ...").
   - "True/False": write a clear declarative statement (NEVER "Which of the following"), set "options" to ["True", "False"], and set "correct_answer" to strictly "True" or "False".
   - "Fill in the Blank": write a single statement containing "_____" for the missing technical term, set "options" to null, and set "correct_answer" to ONLY the missing term/phrase.
   - "Short Answer": write an open-ended question matching target_bloom, set "options" to null, and set "correct_answer" to a clear 2-4 sentence model answer.
   - "Long Answer": write an analytical/design prompt matching target_bloom, set "options" to null, and set "correct_answer" to a structured multi-point model answer.
3. Each item must include:
   - "slot_index": integer matching the slot
   - "bloom_level": one of ["Remember", "Understand", "Apply", "Analyze", "Evaluate", "Create"]
   - "bloom_rationale": 1 concise sentence explaining why the question matches that Bloom level
   - "source_excerpt": verbatim quote (10-28 words) from the assigned chapter
   - "question_text": clean exam question
   - "options": array of 4 strings for MCQ, ["True", "False"] for True/False, or null otherwise
   - "correct_answer": exact answer string
   - "answer_explanation": 1 concise sentence citing the chapter concept
   - "marking_scheme": array of 1-3 short rubric bullet strings summing to `marks`
4. Avoid duplicate questions across slots. Output JSON only."""


def _normalize_mcq_options_and_answer(
    raw_options: object,
    raw_answer: str,
    chapters: List[ChapterInput],
    chapter_title: str,
) -> Optional[Tuple[List[str], str]]:
    if not isinstance(raw_options, list) or len(raw_options) < 2:
        return None

    labels = ["A", "B", "C", "D"]
    bodies: List[str] = []
    seen_bodies: set[str] = set()
    for opt in raw_options:
        text_opt = re.sub(r"^[A-Da-d][.)]\s*", "", str(opt).strip()).strip()
        if text_opt and text_opt.lower() not in seen_bodies:
            bodies.append(text_opt)
            seen_bodies.add(text_opt.lower())
        if len(bodies) == 4:
            break

    if len(bodies) < 4:
        pool = _collect_distractor_pool(chapters, bodies[0] if bodies else chapter_title)
        for item in pool:
            if item.lower() not in seen_bodies:
                bodies.append(item)
                seen_bodies.add(item.lower())
            if len(bodies) == 4:
                break

    if len(bodies) < 4:
        return None

    labeled = [f"{labels[i]}. {bodies[i]}" for i in range(4)]
    ans_clean = raw_answer.strip()
    if not ans_clean:
        return None

    # 1. Exact full option match
    for opt in labeled:
        if ans_clean.lower() == opt.lower():
            return labeled, opt

    # 2. Letter-only or "Option B" match
    letter_match = re.match(r"^(?:option\s+)?([A-Da-d])(?:[.)]|\s|$)", ans_clean, flags=re.IGNORECASE)
    if letter_match and len(re.sub(r"^(?:option\s+)?[A-Da-d][.)]?\s*", "", ans_clean, flags=re.IGNORECASE)) == 0:
        idx = labels.index(letter_match.group(1).upper())
        return labeled, labeled[idx]

    # 3. Body text match (with or without letter prefix)
    ans_body = re.sub(r"^[A-Da-d][.)]\s*", "", ans_clean).strip().lower()
    for idx, body in enumerate(bodies):
        if ans_body == body.lower() or (len(ans_body) >= 4 and ans_body in body.lower()):
            return labeled, labeled[idx]

    # 4. Prefix letter match if body slightly differed
    if letter_match:
        idx = labels.index(letter_match.group(1).upper())
        return labeled, labeled[idx]

    return None


def _parse_groq_batch_response(
    parsed_items: object,
    slots: List[QuestionSlot],
    chapters: List[ChapterInput],
) -> Dict[int, QuestionItem]:
    if isinstance(parsed_items, dict):
        for key in ("questions", "items", "data"):
            if key in parsed_items and isinstance(parsed_items[key], list):
                parsed_items = parsed_items[key]
                break

    if not isinstance(parsed_items, list):
        return {}

    slot_map = {s.slot_index: s for s in slots}
    results: Dict[int, QuestionItem] = {}

    for entry in parsed_items:
        if not isinstance(entry, dict):
            continue
        try:
            idx = int(entry.get("slot_index", 0))
        except (TypeError, ValueError):
            continue
        if idx not in slot_map:
            continue

        slot = slot_map[idx]
        raw_bloom = str(entry.get("bloom_level", slot.target_bloom.value)).strip().title()
        try:
            bloom = BloomLevel(raw_bloom)
        except ValueError:
            bloom = slot.target_bloom

        q_text = str(entry.get("question_text", "")).strip()
        correct = str(entry.get("correct_answer", "")).strip()
        if not q_text or not correct:
            continue

        options: Optional[List[str]] = None
        if slot.question_type == QuestionType.MCQ:
            normalized = _normalize_mcq_options_and_answer(
                entry.get("options"),
                correct,
                chapters,
                slot.chapter_title,
            )
            if not normalized:
                continue
            options, correct = normalized
        elif slot.question_type == QuestionType.TRUE_FALSE:
            if "which of the following" in q_text.lower():
                continue
            options = ["True", "False"]
            low_c = correct.lower()
            if "true" in low_c and "false" not in low_c:
                correct = "True"
            elif "false" in low_c and "true" not in low_c:
                correct = "False"
            else:
                continue
        else:
            if "which of the following" in q_text.lower() or re.match(r"^[A-Da-d][.)]\s+", correct):
                continue
            if slot.question_type == QuestionType.FILL_BLANK and "_" not in q_text:
                q_text = f"{q_text.rstrip('.?')} (_____)."

        marking = entry.get("marking_scheme")
        if not isinstance(marking, list) or not marking:
            marking = [f"{slot.marks} {'mark' if slot.marks == 1 else 'marks'} for an accurate, course-grounded response."]
        else:
            marking = [str(m).strip() for m in marking if str(m).strip()] or [
                f"{slot.marks} {'mark' if slot.marks == 1 else 'marks'} for an accurate, course-grounded response."
            ]

        results[idx] = QuestionItem(
            id=f"q-{idx}",
            number=idx,
            section=slot.section,
            question_type=slot.question_type,
            marks=slot.marks,
            difficulty=slot.difficulty,
            bloom_level=bloom,
            bloom_rationale=str(entry.get("bloom_rationale") or BLOOM_RATIONALE_TEMPLATES[bloom]).strip(),
            chapter=slot.chapter_title,
            source_excerpt=str(entry.get("source_excerpt") or "").strip(),
            question_text=q_text,
            options=options,
            correct_answer=correct,
            answer_explanation=str(entry.get("answer_explanation") or f"Grounded in {slot.chapter_title}.").strip(),
            marking_scheme=marking,
        )

    return results


def _generate_with_groq_batch(
    slots: List[QuestionSlot],
    chapters_by_id: Dict[str, ChapterInput],
    all_chapters: List[ChapterInput],
) -> Dict[int, QuestionItem]:
    system_prompt = (
        "You are an expert academic assessment generator. Reply strictly with valid JSON "
        "matching the requested schema, grounded accurately in the provided course chapters."
    )
    user_prompt = _build_groq_batch_prompt(slots, chapters_by_id)
    parsed = groq_chat_json(
        system_prompt=system_prompt,
        user_prompt=user_prompt,
        temperature=0.25,
        max_tokens=4500,
        timeout=45.0,
    )
    return _parse_groq_batch_response(parsed, slots, all_chapters)


def generate_question_paper(
    chapters: List[ChapterInput],
    constraints: PaperConstraints,
) -> GeneratedPaper:
    """Generate a complete constraint-verified question paper via Groq AI with deterministic Grounded NLP repair."""
    slots, target_diff_dict = build_question_slots(constraints, chapters)
    chapters_by_id = {ch.id: ch for ch in chapters}
    fallback_chapter = chapters[0]

    generated_by_slot: Dict[int, QuestionItem] = {}
    generation_mode = "grounded-nlp-engine"

    if constraints.use_groq and get_groq_api_key():
        model_name = get_groq_model()
        batch_size = 6
        for start in range(0, len(slots), batch_size):
            batch_slots = slots[start : start + batch_size]
            try:
                batch_result = _generate_with_groq_batch(
                    slots=batch_slots,
                    chapters_by_id=chapters_by_id,
                    all_chapters=chapters,
                )
                generated_by_slot.update(batch_result)
            except Exception:
                # Never fail paper generation if a batch errors or rate-limits
                continue

        if len(generated_by_slot) == len(slots):
            generation_mode = f"groq ({model_name})"
        elif generated_by_slot:
            generation_mode = f"groq ({model_name}) + grounded-nlp repair"
        else:
            generation_mode = "grounded-nlp-engine (groq fallback)"

    used_sentences: Dict[str, set[int]] = {}
    ordered_questions: List[QuestionItem] = []
    for slot in slots:
        if slot.slot_index in generated_by_slot:
            ordered_questions.append(generated_by_slot[slot.slot_index])
        else:
            ch = chapters_by_id.get(slot.chapter_id, fallback_chapter)
            ordered_questions.append(
                _build_fallback_question(slot, ch, chapters, used_sentences)
            )

    verified_questions, compliance = validate_and_compile_report(
        questions=ordered_questions,
        slots=slots,
        chapters=chapters,
        constraints=constraints,
        difficulty_target=target_diff_dict,
    )

    return GeneratedPaper(
        paper_id=f"paper-{uuid.uuid4().hex[:8]}",
        title=constraints.title,
        subject=constraints.subject,
        duration_minutes=constraints.duration_minutes,
        total_marks=compliance.total_marks,
        total_questions=compliance.total_questions,
        instructions=constraints.instructions,
        generation_mode=generation_mode,
        created_at=datetime.now(timezone.utc).isoformat(),
        questions=verified_questions,
        compliance=compliance,
    )
