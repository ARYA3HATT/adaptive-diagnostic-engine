import logging
from fastapi import APIRouter, HTTPException
from app.models.schemas import (
    NextQuestionResponse,
    QuestionOut,
    ExplainAnswerRequest,
    ExplainAnswerResponse,
    HealthResponse,
)
from app.services import session_service
from app.services.question_service import get_all_questions, get_question_by_id
from app.services.llm_service import explain_answer
from app.services.adaptive_algorithm import compute_sem
from app.core.database import get_db

logger = logging.getLogger(__name__)
router = APIRouter()


@router.get("/next-question", response_model=NextQuestionResponse)
async def get_next_question(session_id: str):
    session = await session_service.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found.")
    if session.completed:
        raise HTTPException(
            status_code=400,
            detail="Session is complete. Retrieve results at GET /api/session/{session_id}/results",
        )

    question = await session_service.get_next_question(session_id)
    if not question:
        raise HTTPException(status_code=404, detail="No suitable question found.")

    current_sem = compute_sem(session.answers)
    questions_remaining = session.max_questions - session.questions_answered

    return NextQuestionResponse(
        session_id=session_id,
        question=QuestionOut(
            id=question["id"],
            text=question["text"],
            options=question["options"],
            difficulty=question["difficulty"],
            topic=question["topic"],
        ),
        question_number=session.questions_answered + 1,
        total_questions=session.max_questions,
        current_ability=round(session.ability_score, 4),
        current_sem=round(current_sem, 4),
        estimated_questions_remaining=questions_remaining,
    )


@router.post("/explain-answer", response_model=ExplainAnswerResponse)
async def explain_answer_endpoint(body: ExplainAnswerRequest):
    question = await get_question_by_id(body.question_id)
    if not question:
        raise HTTPException(status_code=404, detail="Question not found.")

    explanation = await explain_answer(
        question_text=question["text"],
        options=question["options"],
        correct_answer=question["correct_answer"],
        selected_answer=body.selected_answer,
        topic=question["topic"],
    )

    return ExplainAnswerResponse(
        question_id=body.question_id,
        correct_answer=question["correct_answer"],
        explanation=explanation,
    )


@router.get("/questions")
async def list_questions():
    questions = await get_all_questions()
    return {"total": len(questions), "questions": questions}


@router.get("/health", response_model=HealthResponse)
async def health_check():
    try:
        db = get_db()
        await db.command("ping")
        db_status = "connected"
    except Exception as e:
        raise HTTPException(status_code=503, detail=f"Database unreachable: {str(e)}")
    return HealthResponse(status="healthy", database=db_status)
