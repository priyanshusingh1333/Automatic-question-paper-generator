from __future__ import annotations

import io
import json
import re
from collections import Counter
from functools import lru_cache
from typing import List, Optional, Sequence, Tuple

import pymupdf
from PIL import Image, ImageOps
from pypdf import PdfReader
from rapidocr_onnxruntime import RapidOCR

from .groq_client import FAST_GROQ_MODEL, get_groq_api_key, groq_chat_json
from .models import ChapterInput, DocumentParseResponse

IMAGE_EXTENSIONS = (".png", ".jpg", ".jpeg", ".webp", ".bmp", ".tif", ".tiff")
TEXT_EXTENSIONS = (".txt", ".md", ".markdown", ".csv", ".rst")
MAX_OCR_PDF_PAGES = 25

STOPWORDS = {
    "the", "and", "for", "that", "with", "this", "from", "are", "was", "were",
    "have", "has", "had", "not", "but", "can", "could", "will", "would", "shall",
    "should", "may", "might", "into", "onto", "upon", "about", "above", "below",
    "between", "among", "through", "during", "before", "after", "while", "where",
    "when", "which", "who", "whom", "whose", "what", "how", "why", "than", "then",
    "there", "their", "they", "them", "these", "those", "such", "each", "other",
    "more", "most", "some", "many", "much", "very", "also", "only", "used", "using",
    "use", "based", "within", "without", "well", "being", "been", "both", "one",
    "two", "three", "first", "second", "third", "new", "high", "low", "large",
    "small", "different", "same", "example", "examples", "called", "known", "system",
    "systems", "data", "process", "method", "methods", "value", "values", "time",
    "form", "case", "cases", "type", "types", "number", "make", "makes", "made",
    "provide", "provides", "include", "includes", "including", "often", "usually",
    "models", "model", "processing", "dimension", "dimensions", "layer", "layers",
    "based", "technique", "techniques", "approach", "approaches", "mechanisms",
    "mechanism", "information", "context", "vectors", "vector", "sequence",
    "sequences", "training", "language", "natural", "large", "word", "words",
    "tokens", "token", "text", "human", "modern", "various", "several", "major",
    "corpus", "knowledge", "architectures", "architecture", "representations",
    "representation", "relationships", "relationship", "comprising", "combining",
    "preventing", "allows", "allowing", "enables", "enabling", "reduces", "reducing",
    "eliminates", "separates", "divides", "allocates", "maintaining", "considering",
    "predicting", "producing", "evaluating", "suitable", "downstream", "standardized",
    "unstructured", "continuous", "discrete", "smaller", "adjacent", "frequent",
    "canonical", "inflected", "heuristic", "external", "intermediate", "massive",
    "curated", "plausible", "unsupported", "contradicted", "combined", "combines",
    "overall", "primary", "central", "specific", "related", "general", "multiple",
    "different", "important", "significant", "effective", "efficient", "standard",
}

HEADING_PATTERNS = [
    re.compile(r"^(?:chapter|unit|module|lesson|part|section)\s+\d+[:.\-\s]*.*$", re.IGNORECASE),
    re.compile(r"^#{1,3}\s+(.+)$"),
    re.compile(r"^\d{1,2}\.\s+[A-Z][A-Za-z0-9\s,&:/()\-]{3,70}$"),
]


@lru_cache(maxsize=1)
def _get_ocr_engine() -> RapidOCR:
    return RapidOCR()


def _normalize_image_bytes(image_bytes: bytes, max_dim: int = 2200) -> bytes:
    """Validate an image, fix EXIF orientation, and convert to clean RGB PNG bytes."""
    try:
        with Image.open(io.BytesIO(image_bytes)) as raw_img:
            img = ImageOps.exif_transpose(raw_img)
            if img.mode not in ("RGB", "L"):
                img = img.convert("RGB")
            elif img.mode == "L":
                img = img.convert("RGB")

            width, height = img.size
            if max(width, height) > max_dim:
                scale = max_dim / float(max(width, height))
                img = img.resize((int(width * scale), int(height * scale)), Image.Resampling.LANCZOS)

            buf = io.BytesIO()
            img.save(buf, format="PNG")
            return buf.getvalue()
    except Exception as exc:
        raise ValueError(f"Could not read image file: {exc}") from exc


def _run_rapidocr(png_bytes: bytes) -> str:
    """Run local offline RapidOCR on PNG bytes and reconstruct line-ordered text."""
    engine = _get_ocr_engine()
    result, _ = engine(png_bytes)
    if not result:
        return ""

    # Sort detections top-to-bottom, then left-to-right into readable lines
    items = []
    for entry in result:
        box, text, score = entry[0], str(entry[1]).strip(), float(entry[2])
        if not text or score < 0.35:
            continue
        ys = [pt[1] for pt in box]
        xs = [pt[0] for pt in box]
        items.append((sum(ys) / len(ys), min(xs), max(ys) - min(ys), text))

    if not items:
        return ""

    items.sort(key=lambda item: (item[0], item[1]))
    lines: List[List[Tuple[float, str]]] = []
    current_y = items[0][0]
    line_tol = max(10.0, items[0][2] * 0.65)
    current_line: List[Tuple[float, str]] = []

    for y_center, x_left, height, text in items:
        if abs(y_center - current_y) <= line_tol:
            current_line.append((x_left, text))
        else:
            current_line.sort(key=lambda pair: pair[0])
            lines.append(current_line)
            current_line = [(x_left, text)]
            current_y = y_center
            line_tol = max(10.0, height * 0.65)

    if current_line:
        current_line.sort(key=lambda pair: pair[0])
        lines.append(current_line)

    return "\n".join(" ".join(seg for _, seg in line) for line in lines)


def extract_text_from_image(
    file_bytes: bytes,
    ocr_mode: str = "auto",
) -> Tuple[str, str]:
    """Extract text from an uploaded image using offline RapidOCR."""
    png_bytes = _normalize_image_bytes(file_bytes)
    ocr_text = _run_rapidocr(png_bytes)
    return ocr_text, "image-ocr (RapidOCR)"


def _extract_pdf_with_pypdf(file_bytes: bytes) -> Tuple[str, int]:
    reader = PdfReader(io.BytesIO(file_bytes))
    if reader.is_encrypted:
        try:
            if reader.decrypt("") == 0:
                raise ValueError(
                    "This PDF is password-protected/encrypted. Unlock it or upload page images instead."
                )
        except ValueError:
            raise
        except Exception as exc:
            raise ValueError(
                "This PDF is encrypted and cannot be read without a password."
            ) from exc

    pages: List[str] = []
    for page in reader.pages:
        text = page.extract_text() or ""
        if text.strip():
            pages.append(text.strip())
    return "\n\n".join(pages), len(reader.pages)


def extract_text_from_pdf(
    file_bytes: bytes,
    ocr_mode: str = "auto",
) -> str:
    """Extract readable text from PDF bytes (supports both text PDFs and scanned/image PDFs)."""
    text, _, _, _ = extract_pdf_detailed(
        file_bytes=file_bytes,
        ocr_mode=ocr_mode,
    )
    return text


def extract_pdf_detailed(
    file_bytes: bytes,
    ocr_mode: str = "auto",
) -> Tuple[str, str, int, List[str]]:
    """Extract text from PDF using PyMuPDF + per-page RapidOCR for scanned PDFs."""
    warnings: List[str] = []

    try:
        doc = pymupdf.open(stream=file_bytes, filetype="pdf")
    except Exception:
        fallback_text, page_count = _extract_pdf_with_pypdf(file_bytes)
        return fallback_text, "pdf-text (pypdf)", max(1, page_count), warnings

    try:
        if doc.needs_pass:
            if not doc.authenticate(""):
                raise ValueError(
                    "This PDF is password-protected/encrypted. Unlock it or upload screenshots/images of the pages."
                )

        total_pages = len(doc)
        if total_pages == 0:
            raise ValueError("The uploaded PDF contains zero pages.")

        page_texts: List[str] = []
        used_text_layer = False
        used_ocr = False
        ocr_pages_count = 0

        for page in doc:
            embedded = (page.get_text("text") or "").strip()
            embedded_words = len(embedded.split())

            if embedded_words >= 18 and (ocr_mode or "auto").lower() != "ocr":
                page_texts.append(embedded)
                used_text_layer = True
                continue

            if ocr_pages_count >= MAX_OCR_PDF_PAGES:
                if embedded:
                    page_texts.append(embedded)
                continue

            ocr_pages_count += 1
            pix = page.get_pixmap(matrix=pymupdf.Matrix(2.0, 2.0), alpha=False)
            png_bytes = pix.tobytes("png")

            ocr_res = _run_rapidocr(png_bytes)
            if len(ocr_res.split()) >= embedded_words:
                page_extracted = ocr_res
                if ocr_res.strip():
                    used_ocr = True
            else:
                page_extracted = embedded
                if embedded:
                    used_text_layer = True

            if page_extracted.strip():
                page_texts.append(page_extracted.strip())

        if total_pages > MAX_OCR_PDF_PAGES and ocr_pages_count >= MAX_OCR_PDF_PAGES:
            warnings.append(
                f"Scanned PDF OCR processed the first {MAX_OCR_PDF_PAGES} scanned pages out of {total_pages} total pages."
            )

        methods = []
        if used_text_layer:
            methods.append("pdf-text")
        if used_ocr:
            methods.append("pdf-ocr (RapidOCR)")
        method_label = " + ".join(methods) if methods else "pdf-text"

        return "\n\n".join(page_texts), method_label, total_pages, warnings
    finally:
        doc.close()


def clean_text(raw_text: str) -> str:
    """Normalize line endings and whitespace while preserving paragraph breaks."""
    normalized = raw_text.replace("\r\n", "\n").replace("\r", "\n")
    normalized = re.sub(r"[ \t]+", " ", normalized)
    normalized = re.sub(r"\n{3,}", "\n\n", normalized)
    return normalized.strip()


def _is_heading(line: str) -> Tuple[bool, str]:
    stripped = line.strip()
    if not stripped or len(stripped) > 95:
        return False, ""

    for pattern in HEADING_PATTERNS:
        match = pattern.match(stripped)
        if match:
            title = match.group(1) if match.lastindex else stripped
            return True, title.strip(" #:-")

    # Detect short Title-Case or ALL-CAPS standalone lines (without ending punctuation)
    words = stripped.split()
    if 2 <= len(words) <= 8 and not stripped.endswith((".", ",", ";", "?", "!")):
        if stripped.isupper() and any(ch.isalpha() for ch in stripped):
            return True, stripped.title()
    return False, ""


def _is_valid_concept(term: str) -> bool:
    clean = term.strip(" .,:;()[]{}\"'")
    if len(clean) < 3:
        return False
    lower = clean.lower()
    if lower in STOPWORDS:
        return False
    # Exclude adverbs and generic participles when standalone
    if " " not in clean:
        if lower.endswith(("ly", "ing", "ed", "ible", "able")) and not clean.isupper():
            return False
    first_word = lower.split()[0]
    if first_word in STOPWORDS:
        return False
    return True


def extract_key_concepts(text: str, limit: int = 10) -> List[str]:
    """Extract salient domain terms, acronyms, and technical noun phrases from chapter text."""
    # 1. Multi-word capitalized technical phrases (including hyphenated components like Scaled Dot-Product Attention)
    phrase_matches = re.findall(
        r"\b([A-Z][A-Za-z0-9\-]*(?:[ \t]+(?:and|of|from|for)?[ \t]*[A-Z][A-Za-z0-9\-]*){1,3})\b",
        text,
    )
    phrase_counts = Counter(
        p.strip()
        for p in phrase_matches
        if _is_valid_concept(p) and len(p) >= 5
    )

    # 2. Acronyms and technical identifiers (e.g. TF-IDF, RLHF, LoRA, Word2Vec, FlashAttention, BPE)
    tech_matches = re.findall(
        r"\b(?:[A-Z]{2,}(?:-[A-Z0-9]+)*|[A-Z][a-z]+[A-Z][A-Za-z0-9]*|[A-Z][a-z]+\d+[A-Za-z]*)\b",
        text,
    )
    tech_counts = Counter(t for t in tech_matches if _is_valid_concept(t))

    # 3. Subject terms appearing right before core explanatory verbs
    subject_matches = re.findall(
        r"(?:^|[.\n]\s*)([A-Z][A-Za-z0-9\-]{2,}(?:\s+[A-Za-z0-9\-]+){0,2})\s+(?:is|are|refers to|measures|reduces|prevents|optimizes|trains|grounds|splits|maps|projects|injects|eliminates|separates|divides|allocates|organizes)\b",
        text,
    )
    subject_counts = Counter(s.strip() for s in subject_matches if _is_valid_concept(s))

    # 4. Frequent single domain nouns
    tokens = re.findall(r"\b[a-zA-Z][a-zA-Z\-]{3,}\b", text)
    word_counts = Counter(
        tok for tok in tokens if _is_valid_concept(tok) and len(tok) >= 5
    )

    concepts: List[str] = []
    seen_lower = set()

    def _add_candidate(item: str) -> None:
        key = item.lower()
        if key in seen_lower:
            return
        # Avoid adding a shorter acronym/fragment if already covered verbatim unless distinct
        concepts.append(item)
        seen_lower.add(key)

    for subj, _ in subject_counts.most_common(limit):
        if len(concepts) >= limit:
            break
        _add_candidate(subj)

    for phrase, _ in phrase_counts.most_common(limit):
        if len(concepts) >= limit:
            break
        _add_candidate(phrase)

    for tech, _ in tech_counts.most_common(limit):
        if len(concepts) >= limit:
            break
        if not any(tech.lower() in c.lower() for c in concepts):
            _add_candidate(tech)

    for word, _ in word_counts.most_common(limit * 2):
        if len(concepts) >= limit:
            break
        w_low = word.lower()
        if w_low not in seen_lower and not any(w_low in c.lower() for c in concepts):
            _add_candidate(word.title() if word.islower() else word)

    return concepts[:limit]


def segment_into_chapters(text: str, max_fallback_sections: int = 4) -> List[ChapterInput]:
    """Segment course text into logical chapters/topics."""
    cleaned = clean_text(text)
    if not cleaned:
        return []

    lines = cleaned.split("\n")
    sections: List[Tuple[str, List[str]]] = []
    current_title: str | None = None
    current_lines: List[str] = []

    for line in lines:
        is_head, heading_title = _is_heading(line)
        if is_head:
            body = "\n".join(current_lines).strip()
            if current_title is not None and len(body.split()) >= 15:
                sections.append((current_title, current_lines))
                current_lines = []
            elif body and len(body.split()) >= 25 and current_title is None:
                sections.append(("Course Introduction & Fundamentals", current_lines))
                current_lines = []
            current_title = heading_title
        else:
            current_lines.append(line)

    trailing_body = "\n".join(current_lines).strip()
    if current_title is not None and len(trailing_body.split()) >= 10:
        sections.append((current_title, current_lines))
    elif trailing_body and not sections:
        sections.append(("Module 1: Core Course Material", current_lines))
    elif trailing_body and sections:
        sections[-1][1].extend(current_lines)

    # If only 1 large section was found, split by paragraphs into balanced topics
    if len(sections) == 1:
        only_title, only_lines = sections[0]
        paragraphs = [p.strip() for p in "\n".join(only_lines).split("\n\n") if p.strip()]
        total_words = sum(len(p.split()) for p in paragraphs)
        if len(paragraphs) >= 4 and total_words >= 200:
            chunk_count = min(max_fallback_sections, max(2, len(paragraphs) // 2))
            chunk_size = max(1, (len(paragraphs) + chunk_count - 1) // chunk_count)
            rebuilt: List[Tuple[str, List[str]]] = []
            for idx in range(0, len(paragraphs), chunk_size):
                chunk_paras = paragraphs[idx : idx + chunk_size]
                sec_num = len(rebuilt) + 1
                rebuilt.append((f"{only_title} — Part {sec_num}", chunk_paras))
            sections = rebuilt

    chapters: List[ChapterInput] = []
    for idx, (title, body_lines) in enumerate(sections, start=1):
        content = clean_text("\n".join(body_lines))
        word_count = len(content.split())
        if word_count < 8:
            continue
        chapters.append(
            ChapterInput(
                id=f"ch-{idx}",
                title=title,
                content=content,
                word_count=word_count,
                key_concepts=extract_key_concepts(content),
            )
        )

    if not chapters and len(cleaned.split()) >= 8:
        chapters.append(
            ChapterInput(
                id="ch-1",
                title="Module 1: Core Course Material",
                content=cleaned,
                word_count=len(cleaned.split()),
                key_concepts=extract_key_concepts(cleaned),
            )
        )
    return chapters


def _clean_concepts(raw_concepts: object, fallback: List[str], limit: int = 8) -> List[str]:
    if not isinstance(raw_concepts, list):
        return fallback
    cleaned: List[str] = []
    seen: set[str] = set()
    for item in raw_concepts:
        term = str(item).strip(" .,:;")
        low = term.lower()
        if len(term) >= 2 and low not in seen:
            cleaned.append(term)
            seen.add(low)
        if len(cleaned) >= limit:
            break
    return cleaned if cleaned else fallback


def _organize_topics_with_groq(
    cleaned_text: str,
    heuristic_chapters: List[ChapterInput],
) -> Tuple[List[ChapterInput], bool]:
    """Use Groq to accurately sort topics, refine titles, and enrich key concepts without losing text."""
    if not get_groq_api_key() or len(cleaned_text.split()) < 40:
        return heuristic_chapters, False

    has_explicit_structure = (
        2 <= len(heuristic_chapters) <= 10
        and all("— Part " not in ch.title for ch in heuristic_chapters)
    )

    try:
        if has_explicit_structure:
            ch_summaries = [
                {
                    "index": idx + 1,
                    "title": ch.title,
                    "preview": ch.content[:420],
                    "existing_concepts": ch.key_concepts[:6],
                }
                for idx, ch in enumerate(heuristic_chapters)
            ]
            system_prompt = (
                "You are an academic curriculum organizer. Always respond with strictly valid JSON."
            )
            user_prompt = (
                "Review these extracted course chapters, sort them into logical pedagogical order "
                "(keeping numbered chapter order intact), refine any noisy titles, "
                "and extract 5-7 crisp technical key concepts per chapter. Include every index.\n\n"
                f"CHAPTERS:\n{json.dumps(ch_summaries, indent=2)}\n\n"
                'Return JSON object: {"topics": [{"index": 1, "title": "Clean Topic Title", "key_concepts": ["Term 1", ...]}]}'
            )
            result = groq_chat_json(
                system_prompt=system_prompt,
                user_prompt=user_prompt,
                model=FAST_GROQ_MODEL,
                temperature=0.1,
                max_tokens=2400,
                timeout=25.0,
            )
            raw_topics = result.get("topics") if isinstance(result, dict) else None
            if not isinstance(raw_topics, list) or not raw_topics:
                return heuristic_chapters, False

            ordered: List[ChapterInput] = []
            used_indices: set[int] = set()
            for item in raw_topics:
                if not isinstance(item, dict):
                    continue
                try:
                    idx = int(item.get("index", 0))
                except (TypeError, ValueError):
                    continue
                if not (1 <= idx <= len(heuristic_chapters)) or idx in used_indices:
                    continue
                used_indices.add(idx)
                orig = heuristic_chapters[idx - 1]
                title = str(item.get("title") or orig.title).strip() or orig.title
                concepts = _clean_concepts(item.get("key_concepts"), orig.key_concepts)
                ordered.append(
                    orig.model_copy(
                        update={
                            "id": f"ch-{len(ordered) + 1}",
                            "title": title,
                            "key_concepts": concepts,
                        }
                    )
                )

            # Append any chapter omitted by model so zero material is ever dropped
            for idx, orig in enumerate(heuristic_chapters, start=1):
                if idx not in used_indices:
                    ordered.append(
                        orig.model_copy(update={"id": f"ch-{len(ordered) + 1}"})
                    )

            return (ordered, True) if len(ordered) == len(heuristic_chapters) else (heuristic_chapters, False)

        # Group & sort unorganized text blocks into 2-6 coherent topics verbatim
        raw_blocks = [b.strip() for b in re.split(r"\n\s*\n", cleaned_text) if len(b.strip().split()) >= 5]
        if len(raw_blocks) < 2:
            raw_blocks = [s.strip() for s in re.split(r"(?<=[.!?])\s+", cleaned_text) if len(s.strip().split()) >= 5]

        while len(raw_blocks) > 24:
            merged: List[str] = []
            for i in range(0, len(raw_blocks), 2):
                if i + 1 < len(raw_blocks):
                    merged.append(f"{raw_blocks[i]}\n\n{raw_blocks[i + 1]}")
                else:
                    merged.append(raw_blocks[i])
            raw_blocks = merged

        if len(raw_blocks) < 2:
            return heuristic_chapters, False

        block_summaries = [
            {"block": idx + 1, "excerpt": blk[:320]}
            for idx, blk in enumerate(raw_blocks)
        ]
        system_prompt = (
            "You are an academic curriculum organizer. Always respond with strictly valid JSON."
        )
        user_prompt = (
            "Group and sort all numbered text blocks below into 2 to 6 logical, sequentially ordered "
            "course topics/chapters. Every block number from 1 to "
            f"{len(raw_blocks)} must appear in exactly one topic.\n\n"
            f"BLOCKS:\n{json.dumps(block_summaries, indent=2)}\n\n"
            'Return JSON object: {"topics": [{"title": "Topic 1: ...", "block_indices": [1, 2], "key_concepts": ["Term 1", ...]}]}'
        )
        result = groq_chat_json(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            model=FAST_GROQ_MODEL,
            temperature=0.1,
            max_tokens=2400,
            timeout=25.0,
        )
        raw_topics = result.get("topics") if isinstance(result, dict) else None
        if not isinstance(raw_topics, list) or not raw_topics:
            return heuristic_chapters, False

        used_blocks: set[int] = set()
        grouped: List[Tuple[str, List[int], List[str]]] = []
        for idx, item in enumerate(raw_topics, start=1):
            if not isinstance(item, dict):
                continue
            indices_raw = item.get("block_indices")
            if not isinstance(indices_raw, list):
                continue
            valid_indices: List[int] = []
            for b_num in indices_raw:
                try:
                    bi = int(b_num)
                except (TypeError, ValueError):
                    continue
                if 1 <= bi <= len(raw_blocks) and bi not in used_blocks:
                    valid_indices.append(bi)
                    used_blocks.add(bi)
            if not valid_indices:
                continue
            title = str(item.get("title") or f"Topic {idx}").strip()
            concepts = _clean_concepts(item.get("key_concepts"), [])
            grouped.append((title, valid_indices, concepts))

        if not grouped:
            return heuristic_chapters, False

        # Preserve any unmapped blocks inside the last topic
        missing_blocks = [i for i in range(1, len(raw_blocks) + 1) if i not in used_blocks]
        if missing_blocks:
            grouped[-1][1].extend(missing_blocks)

        rebuilt_chapters: List[ChapterInput] = []
        for title, block_nums, concepts in grouped:
            content = clean_text("\n\n".join(raw_blocks[b - 1] for b in block_nums))
            wc = len(content.split())
            if wc < 15 and rebuilt_chapters:
                prev = rebuilt_chapters[-1]
                merged_content = clean_text(f"{prev.content}\n\n{content}")
                rebuilt_chapters[-1] = prev.model_copy(
                    update={
                        "content": merged_content,
                        "word_count": len(merged_content.split()),
                        "key_concepts": _clean_concepts(
                            [*prev.key_concepts, *concepts],
                            extract_key_concepts(merged_content),
                        ),
                    }
                )
            elif wc >= 8:
                rebuilt_chapters.append(
                    ChapterInput(
                        id=f"ch-{len(rebuilt_chapters) + 1}",
                        title=title,
                        content=content,
                        word_count=wc,
                        key_concepts=concepts or extract_key_concepts(content),
                    )
                )

        if rebuilt_chapters:
            return rebuilt_chapters, True
    except Exception:
        return heuristic_chapters, False

    return heuristic_chapters, False


def _decode_text_bytes(file_bytes: bytes) -> str:
    for enc in ("utf-8-sig", "utf-8", "cp1252", "latin-1"):
        try:
            return file_bytes.decode(enc)
        except UnicodeDecodeError:
            continue
    return file_bytes.decode("utf-8", errors="replace")


def _extract_single_file(
    filename: str,
    file_bytes: bytes,
    ocr_mode: str = "auto",
) -> Tuple[str, str, int, List[str]]:
    lower_name = filename.lower()
    if lower_name.endswith(".pdf") or file_bytes[:4] == b"%PDF":
        return extract_pdf_detailed(
            file_bytes=file_bytes,
            ocr_mode=ocr_mode,
        )
    if lower_name.endswith(IMAGE_EXTENSIONS):
        text, method = extract_text_from_image(
            file_bytes=file_bytes,
            ocr_mode=ocr_mode,
        )
        return text, method, 1, []
    if lower_name.endswith(TEXT_EXTENSIONS) or "." not in lower_name:
        return _decode_text_bytes(file_bytes), "text", 1, []

    # Check if binary image without extension
    try:
        with Image.open(io.BytesIO(file_bytes)) as img:
            img.verify()
        text, method = extract_text_from_image(
            file_bytes=file_bytes,
            ocr_mode=ocr_mode,
        )
        return text, method, 1, []
    except Exception:
        pass

    raise ValueError(
        f"Unsupported file format for '{filename}'. Upload PDF, PNG/JPG/WEBP images, TXT, or Markdown files."
    )


def parse_documents(
    files: Sequence[Tuple[str, bytes]],
    ocr_mode: str = "auto",
    use_groq: bool = True,
) -> DocumentParseResponse:
    """Parse one or more uploaded PDFs, images, or text files into structured chapters."""
    if not files:
        raise ValueError("No files provided for parsing.")

    extracted_parts: List[str] = []
    methods_used: List[str] = []
    all_warnings: List[str] = []
    total_pages = 0

    for filename, file_bytes in files:
        text, method, pages, warnings = _extract_single_file(
            filename=filename,
            file_bytes=file_bytes,
            ocr_mode=ocr_mode,
        )
        if text.strip():
            extracted_parts.append(text.strip())
        if method not in methods_used:
            methods_used.append(method)
        total_pages += pages
        all_warnings.extend(warnings)

    combined = clean_text("\n\n".join(extracted_parts))
    word_count = len(combined.split()) if combined else 0
    display_name = (
        files[0][0]
        if len(files) == 1
        else f"{files[0][0]} (+{len(files) - 1} more)"
    )
    method_summary = " + ".join(methods_used) if methods_used else "text"

    if not combined or word_count < 15:
        raise ValueError(
            f"Extracted only {word_count} readable words from '{display_name}' using {method_summary} "
            f"(minimum 15 words required). If this is a blurry/handwritten scan or diagram-only page, "
            f"upload a clearer image, multiple page photos, or paste the notes directly."
        )

    chapters = segment_into_chapters(combined)
    if not chapters:
        raise ValueError(
            f"Could not segment readable chapters from '{display_name}' ({word_count} words extracted)."
        )

    if use_groq:
        chapters, organized_by_groq = _organize_topics_with_groq(combined, chapters)
        if organized_by_groq:
            method_summary = f"{method_summary} + groq-topic-sort"

    total_words = sum(ch.word_count for ch in chapters)
    preview = combined[:1200] + ("..." if len(combined) > 1200 else "")
    return DocumentParseResponse(
        filename=display_name,
        total_words=total_words,
        chapters=chapters,
        raw_preview=preview,
        extraction_method=method_summary,
        pages_processed=total_pages,
        warnings=all_warnings,
    )


def parse_document(
    filename: str,
    file_bytes: bytes | None = None,
    raw_text: str | None = None,
    ocr_mode: str = "auto",
    use_groq: bool = True,
) -> DocumentParseResponse:
    """Parse an uploaded PDF/Image/TXT/MD file or pasted text into structured chapters."""
    if file_bytes is not None:
        return parse_documents(
            files=[(filename, file_bytes)],
            ocr_mode=ocr_mode,
            use_groq=use_groq,
        )

    cleaned = clean_text(raw_text or "")
    word_count = len(cleaned.split()) if cleaned else 0
    if not cleaned or word_count < 15:
        raise ValueError(
            f"Pasted course material contains only {word_count} words (minimum 15 words required)."
        )

    chapters = segment_into_chapters(cleaned)
    if not chapters:
        raise ValueError("Could not segment any readable chapters from the provided material.")

    extraction_method = "pasted-text"
    if use_groq:
        chapters, organized_by_groq = _organize_topics_with_groq(cleaned, chapters)
        if organized_by_groq:
            extraction_method = "pasted-text + groq-topic-sort"

    total_words = sum(ch.word_count for ch in chapters)
    preview = cleaned[:1200] + ("..." if len(cleaned) > 1200 else "")
    return DocumentParseResponse(
        filename=filename,
        total_words=total_words,
        chapters=chapters,
        raw_preview=preview,
        extraction_method=extraction_method,
        pages_processed=1,
    )
