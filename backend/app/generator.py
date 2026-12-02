from __future__ import annotations

import json
import os
import re
import uuid
from datetime import datetime, timezone
from typing import Dict, List, Optional, Tuple

from google import genai
from google.genai import types

from .constraint_engine import (
    build_question_slots,
    validate_and_compile_report,
)
from .local_llm import (
    chat_json_completion,
    extract_json_payload,
    get_ollama_status,
)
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

        raw_options = [correct] + local_distractors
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


def _build_batch_prompt(
    slots: List[QuestionSlot],
    chapters_by_id: Dict[str, ChapterInput],
    max_chapter_chars: int = 4500,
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

    return f"""You are an expert university faculty assessment designer.
Generate exam questions strictly grounded in the COURSE MATERIAL below. Every question MUST be answerable from the provided text and include a short verbatim `source_excerpt` copied from the chapter.

COURSE MATERIAL:
{chapters_context}

QUESTION SLOTS TO GENERATE (produce one JSON object per slot_index):
{json.dumps(slot_specs, indent=2)}

RULES:
1. Return a valid JSON object with shape {{"questions": [ ... ]}}, containing one object for each slot_index above.
2. Match each slot's `question_type` strictly:
   - "MCQ": provide 4 distinct options ("A. ...", "B. ...", "C. ...", "D. ...") and set "correct_answer" to the matching option string (e.g. "B. ...").
   - "True/False": write a declarative statement (NEVER "Which of the following"), set "options" to ["True", "False"], and set "correct_answer" to strictly "True" or "False".
   - "Fill in the Blank": write a statement with "_____" for the missing concept, set "options" to null, and set "correct_answer" to only the missing term/phrase (NO option letters like A./B.).
   - "Short Answer": write an open-ended question (NEVER "Which of the following"), set "options" to null, and set "correct_answer" to a concise 2-4 sentence model answer (NO option letters).
   - "Long Answer": write an analytical/design prompt (NEVER "Which of the following"), set "options" to null, and set "correct_answer" to a detailed multi-point model answer (NO option letters).
3. Each object must contain:
   - "slot_index": integer matching the slot
   - "bloom_level": one of ["Remember", "Understand", "Apply", "Analyze", "Evaluate", "Create"] (follow target_bloom)
   - "bloom_rationale": 1 concise sentence explaining why this question matches that Bloom level
   - "source_excerpt": exact verbatim quote (10-25 words) from the assigned chapter
   - "question_text": clear, unambiguous exam question matching question_type
   - "options": array for MCQ / True/False, or null for Fill in the Blank / Short Answer / Long Answer
   - "correct_answer": exact grounded answer matching the question_type rules above
   - "answer_explanation": 1 concise sentence referencing the source material
   - "marking_scheme": array of 1-3 short rubric bullet strings
4. Ensure zero duplicate questions across slots. Output JSON only.
"""


def _parse_llm_batch_response(
    raw_text: str,
    slots: List[QuestionSlot],
) -> Dict[int, QuestionItem]:
    """Parse and validate LLM JSON output into QuestionItem objects keyed by slot_index."""
    parsed_items = extract_json_payload(raw_text)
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
        raw_bloom = str(entry.get("bloom_level", slot.target_bloom.value)).strip()
        try:
            bloom = BloomLevel(raw_bloom)
        except ValueError:
            bloom = slot.target_bloom

        options = entry.get("options")
        if slot.question_type == QuestionType.MCQ:
            if not isinstance(options, list) or len(options) < 2:
                continue
            labels = ["A", "B", "C", "D"]
            normalized_opts = []
            for opt_idx, opt in enumerate(options[:4]):
                text_opt = str(opt).strip()
                prefix = f"{labels[opt_idx]}."
                if opt_idx < 4 and not re.match(r"^[A-Da-d][.)]\s+", text_opt):
                    text_opt = f"{prefix} {text_opt}"
                normalized_opts.append(text_opt)
            options = normalized_opts
        elif slot.question_type == QuestionType.TRUE_FALSE:
            options = ["True", "False"]
        else:
            options = None

        q_text = str(entry.get("question_text", "")).strip()
        correct = str(entry.get("correct_answer", "")).strip()
        if not q_text or not correct:
            continue

        if slot.question_type == QuestionType.TRUE_FALSE:
            lower_c = correct.lower()
            if "true" in lower_c and "false" not in lower_c:
                correct = "True"
            elif "false" in lower_c and "true" not in lower_c:
                correct = "False"
            else:
                continue
        elif slot.question_type != QuestionType.MCQ:
            # Reject accidental MCQ formatting leaked into non-MCQ types
            if "which of the following" in q_text.lower() or re.match(r"^[A-Da-d][.)]\s+", correct):
                continue
            if slot.question_type == QuestionType.FILL_BLANK and "_" not in q_text:
                q_text = f"{q_text.rstrip('.?')} (_____)."

        marking = entry.get("marking_scheme") or [f"{slot.marks} mark(s) for accurate grounded response."]
        if not isinstance(marking, list):
            marking = [str(marking)]

        results[idx] = QuestionItem(
            id=f"q-{idx}",
            number=idx,
            section=slot.section,
            question_type=slot.question_type,
            marks=slot.marks,
            difficulty=slot.difficulty,
            bloom_level=bloom,
            bloom_rationale=str(entry.get("bloom_rationale") or BLOOM_RATIONALE_TEMPLATES[bloom]),
            chapter=slot.chapter_title,
            source_excerpt=str(entry.get("source_excerpt") or "").strip(),
            question_text=q_text,
            options=[str(o) for o in options] if options else None,
            correct_answer=correct,
            answer_explanation=str(entry.get("answer_explanation") or "Grounded in source course chapter."),
            marking_scheme=[str(m) for m in marking],
        )

    return results


def _generate_with_gemini_batch(
    client: genai.Client,
    model_name: str,
    slots: List[QuestionSlot],
    chapters_by_id: Dict[str, ChapterInput],
) -> Dict[int, QuestionItem]:
    """Generate a batch of questions using Gemini structured JSON output."""
    prompt = _build_batch_prompt(slots, chapters_by_id, max_chapter_chars=4500)
    response = client.models.generate_content(
        model=model_name,
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            temperature=0.35,
        ),
    )
    return _parse_llm_batch_response((response.text or "").strip(), slots)


def _generate_with_local_llm_batch(
    provider: str,
    base_url: str,
    model_name: str,
    slots: List[QuestionSlot],
    chapters_by_id: Dict[str, ChapterInput],
    api_key: Optional[str] = None,
) -> Dict[int, QuestionItem]:
    """Generate a batch of questions using a local LLM (Ollama or OpenAI-compatible server)."""
    system_prompt = (
        "You are an expert academic assessment generator. Always reply with strictly valid JSON "
        "matching the requested schema and grounded verbatim in the provided course text."
    )
    user_prompt = _build_batch_prompt(slots, chapters_by_id, max_chapter_chars=1800)
    raw_text = chat_json_completion(
        provider=provider,
        base_url=base_url,
        model=model_name,
        system_prompt=system_prompt,
        user_prompt=user_prompt,
        api_key=api_key,
    )
    return _parse_llm_batch_response(raw_text, slots)


def _resolve_provider(constraints: PaperConstraints, api_key: str) -> str:
    explicit = (constraints.llm_provider or "").strip().lower()
    if explicit in ("ollama", "openai_compatible", "gemini", "fallback"):
        return explicit
    if constraints.use_gemini and api_key:
        return "gemini"
    if constraints.use_gemini:
        status = get_ollama_status(constraints.local_base_url, timeout=1.0)
        if status["ollama_running"] and status["recommended_model"]:
            return "ollama"
    return "fallback"


def generate_question_paper(
    chapters: List[ChapterInput],
    constraints: PaperConstraints,
) -> GeneratedPaper:
    """Generate a complete constraint-verified question paper with answer key & Bloom tags."""
    slots, target_diff_dict = build_question_slots(constraints, chapters)
    chapters_by_id = {ch.id: ch for ch in chapters}
    fallback_chapter = chapters[0]

    api_key = (constraints.api_key or os.environ.get("GEMINI_API_KEY") or "").strip()
    provider = _resolve_provider(constraints, api_key)
    generation_mode = "grounded-nlp-fallback"
    generated_by_slot: Dict[int, QuestionItem] = {}

    if provider in ("ollama", "openai_compatible"):
        chosen_model = (constraints.local_model or "").strip()
        ready = True
        if provider == "ollama":
            status = get_ollama_status(constraints.local_base_url, timeout=1.5)
            if not status["ollama_running"]:
                ready = False
                generation_mode = "grounded-nlp-fallback (Ollama not running)"
            else:
                if not chosen_model or chosen_model not in status["installed_models"]:
                    chosen_model = status["recommended_model"] or ""
                if not chosen_model:
                    ready = False
                    generation_mode = "grounded-nlp-fallback (no Ollama model pulled)"

        if ready:
            try:
                batch_size = 4
                for start in range(0, len(slots), batch_size):
                    batch_slots = slots[start : start + batch_size]
                    try:
                        batch_result = _generate_with_local_llm_batch(
                            provider=provider,
                            base_url=constraints.local_base_url,
                            model_name=chosen_model or "local-model",
                            slots=batch_slots,
                            chapters_by_id=chapters_by_id,
                            api_key=api_key,
                        )
                        generated_by_slot.update(batch_result)
                    except Exception:
                        # Continue remaining batches and let fallback repair missed slots
                        continue
                label = f"local-{provider} ({chosen_model or 'local-model'})"
                if generated_by_slot:
                    generation_mode = (
                        label
                        if len(generated_by_slot) == len(slots)
                        else f"{label} + grounded-fallback repair"
                    )
                else:
                    generation_mode = f"grounded-nlp-fallback ({provider} returned no valid slots)"
            except Exception:
                generated_by_slot = {}
                generation_mode = f"grounded-nlp-fallback ({provider} unavailable)"

    elif provider == "gemini" and api_key:
        try:
            client = genai.Client(api_key=api_key)
            batch_size = 12
            for start in range(0, len(slots), batch_size):
                batch_slots = slots[start : start + batch_size]
                batch_result = _generate_with_gemini_batch(
                    client=client,
                    model_name=constraints.gemini_model,
                    slots=batch_slots,
                    chapters_by_id=chapters_by_id,
                )
                generated_by_slot.update(batch_result)
            if generated_by_slot:
                generation_mode = (
                    f"gemini ({constraints.gemini_model})"
                    if len(generated_by_slot) == len(slots)
                    else f"gemini ({constraints.gemini_model}) + grounded-fallback repair"
                )
        except Exception:
            generated_by_slot = {}
            generation_mode = "grounded-nlp-fallback (Gemini unavailable)"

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
