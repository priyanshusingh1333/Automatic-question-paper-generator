from __future__ import annotations

from enum import Enum
from typing import Dict, List, Optional
from pydantic import BaseModel, Field, model_validator


class BloomLevel(str, Enum):
    REMEMBER = "Remember"
    UNDERSTAND = "Understand"
    APPLY = "Apply"
    ANALYZE = "Analyze"
    EVALUATE = "Evaluate"
    CREATE = "Create"


class DifficultyLevel(str, Enum):
    EASY = "Easy"
    MEDIUM = "Medium"
    HARD = "Hard"


class QuestionType(str, Enum):
    MCQ = "MCQ"
    TRUE_FALSE = "True/False"
    FILL_BLANK = "Fill in the Blank"
    SHORT_ANSWER = "Short Answer"
    LONG_ANSWER = "Long Answer"


class ChapterInput(BaseModel):
    id: str
    title: str
    content: str
    word_count: int
    key_concepts: List[str] = Field(default_factory=list)


class DocumentParseResponse(BaseModel):
    filename: str
    total_words: int
    chapters: List[ChapterInput]
    raw_preview: str
    extraction_method: str = "text"
    pages_processed: int = 1
    warnings: List[str] = Field(default_factory=list)


class LLMStatusResponse(BaseModel):
    ollama_running: bool
    ollama_url: str
    installed_models: List[str] = Field(default_factory=list)
    recommended_model: Optional[str] = None
    vision_models: List[str] = Field(default_factory=list)
    recommended_vision_model: Optional[str] = None
    gemini_env_configured: bool = False


class QuestionTypeSpec(BaseModel):
    question_type: QuestionType
    count: int = Field(ge=0, le=100)
    marks_each: int = Field(ge=1, le=25)


class DifficultyMix(BaseModel):
    easy_pct: int = Field(ge=0, le=100)
    medium_pct: int = Field(ge=0, le=100)
    hard_pct: int = Field(ge=0, le=100)

    @model_validator(mode="after")
    def validate_sum(self) -> "DifficultyMix":
        total = self.easy_pct + self.medium_pct + self.hard_pct
        if total != 100:
            raise ValueError(f"Difficulty percentages must sum to 100 (got {total}).")
        return self


class PaperConstraints(BaseModel):
    title: str = "Mid-Semester Examination"
    subject: str = "Course Assessment"
    duration_minutes: int = Field(default=180, ge=15, le=360)
    instructions: str = (
        "All questions are compulsory. Figures to the right indicate full marks. "
        "Support your answers with relevant concepts from the course material."
    )
    question_types: List[QuestionTypeSpec]
    difficulty_mix: DifficultyMix = Field(
        default_factory=lambda: DifficultyMix(easy_pct=30, medium_pct=45, hard_pct=25)
    )
    selected_chapters: List[str] = Field(default_factory=list)
    bloom_targets: Optional[Dict[str, int]] = None
    llm_provider: Optional[str] = None  # "ollama" | "openai_compatible" | "gemini" | "fallback"
    local_base_url: str = "http://127.0.0.1:11434"
    local_model: str = ""
    use_gemini: bool = True
    gemini_model: str = "gemini-2.5-flash"
    api_key: Optional[str] = None
    enforce_min_questions: bool = True

    @model_validator(mode="after")
    def validate_question_count(self) -> "PaperConstraints":
        total = sum(spec.count for spec in self.question_types)
        if self.enforce_min_questions and total < 20:
            raise ValueError(
                f"Paper must contain at least 20 questions (got {total})."
            )
        if total == 0:
            raise ValueError("Paper must contain at least 1 question.")
        return self


class GeneratePaperRequest(BaseModel):
    chapters: List[ChapterInput]
    constraints: PaperConstraints


class QuestionSlot(BaseModel):
    slot_index: int
    section: str
    question_type: QuestionType
    marks: int
    difficulty: DifficultyLevel
    target_bloom: BloomLevel
    chapter_id: str
    chapter_title: str


class QuestionItem(BaseModel):
    id: str
    number: int
    section: str
    question_type: QuestionType
    marks: int
    difficulty: DifficultyLevel
    bloom_level: BloomLevel
    bloom_rationale: str
    chapter: str
    source_excerpt: str
    question_text: str
    options: Optional[List[str]] = None
    correct_answer: str
    answer_explanation: str
    marking_scheme: List[str] = Field(default_factory=list)
    grounding_overlap: float = 0.0


class ConstraintComplianceReport(BaseModel):
    total_questions: int
    total_marks: int
    meets_min_questions: bool
    difficulty_actual: Dict[str, int]
    difficulty_target: Dict[str, int]
    question_type_actual: Dict[str, int]
    question_type_target: Dict[str, int]
    chapter_distribution: Dict[str, int]
    bloom_distribution: Dict[str, int]
    average_grounding_score: float
    all_constraints_satisfied: bool
    notes: List[str] = Field(default_factory=list)


class GeneratedPaper(BaseModel):
    paper_id: str
    title: str
    subject: str
    duration_minutes: int
    total_marks: int
    total_questions: int
    instructions: str
    generation_mode: str
    created_at: str
    questions: List[QuestionItem]
    compliance: ConstraintComplianceReport


class ExportRequest(BaseModel):
    paper: GeneratedPaper
    include_paper: bool = True
    include_answer_key: bool = True
    include_bloom_tags: bool = True
