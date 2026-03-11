from pydantic import BaseModel, Field, field_validator
from typing import Optional, List, Tuple
from datetime import datetime


# ── Question Models ───────────────────────────────────────────────────────────

class QuestionBase(BaseModel):
    text: str
    options: List[str]
    correct_answer: str
    difficulty: float = Field(..., ge=0.1, le=1.0)
    topic: str
    tags: List[str] = []
    discrimination: float = Field(default=1.0, ge=0.1, le=3.0)
    guessing: float = Field(default=0.25, ge=0.0, le=0.35)
    exposure_count: int = Field(default=0, ge=0)


class QuestionInDB(QuestionBase):
    id: str


class QuestionOut(BaseModel):
    id: str
    text: str
    options: List[str]
    difficulty: float
    topic: str


# ── Session Models ────────────────────────────────────────────────────────────

class AnswerRecord(BaseModel):
    question_id: str
    topic: str
    difficulty: float
    discrimination: float = 1.0
    guessing: float = 0.25
    correct: bool
    selected_answer: str = ""
    ability_before: float
    ability_after: float
    response_time_seconds: Optional[float] = None
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class UserSession(BaseModel):
    session_id: str
    student_name: Optional[str] = "Anonymous"
    ability_score: float = 0.5
    sem: float = 1.0
    current_difficulty: float = 0.5
    questions_answered: int = 0
    max_questions: int = 10
    answers: List[AnswerRecord] = []
    completed: bool = False
    early_stopped: bool = False
    study_plan: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)


# ── Request Schemas ───────────────────────────────────────────────────────────

class StartSessionRequest(BaseModel):
    student_name: Optional[str] = "Anonymous"
    max_questions: Optional[int] = Field(default=10, ge=5, le=20)


class SubmitAnswerRequest(BaseModel):
    session_id: str
    question_id: str
    selected_answer: str
    response_time_seconds: Optional[float] = Field(default=None, ge=0, le=3600)

    @field_validator("selected_answer")
    @classmethod
    def validate_answer(cls, v: str) -> str:
        cleaned = v.upper().strip()
        if cleaned not in {"A", "B", "C", "D"}:
            raise ValueError("selected_answer must be one of: A, B, C, D")
        return cleaned


class ExplainAnswerRequest(BaseModel):
    question_id: str
    selected_answer: str
    session_id: Optional[str] = None


# ── Response Schemas ──────────────────────────────────────────────────────────

class StartSessionResponse(BaseModel):
    session_id: str
    message: str
    student_name: str


class NextQuestionResponse(BaseModel):
    session_id: str
    question: QuestionOut
    question_number: int
    total_questions: int
    current_ability: float
    current_sem: float
    estimated_questions_remaining: int


class SubmitAnswerResponse(BaseModel):
    correct: bool
    correct_answer: str
    ability_score: float
    sem: float
    confidence_interval: List[float]
    questions_answered: int
    questions_remaining: int
    session_complete: bool
    early_stopped: bool
    message: str


class SessionResultResponse(BaseModel):
    session_id: str
    student_name: str
    final_ability_score: float
    sem: float
    confidence_interval: List[float]
    questions_answered: int
    correct_answers: int
    accuracy: float
    early_stopped: bool
    topic_breakdown: dict
    study_plan: Optional[str]


class ExplainAnswerResponse(BaseModel):
    question_id: str
    correct_answer: str
    explanation: str


class HealthResponse(BaseModel):
    status: str
    database: str
    version: str = "2.0.0"
