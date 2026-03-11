import logging
from fastapi import APIRouter, HTTPException
from app.models.schemas import (
    StartSessionRequest,
    StartSessionResponse,
    SubmitAnswerRequest,
    SubmitAnswerResponse,
    SessionResultResponse,
)
from app.services import session_service

logger = logging.getLogger(__name__)
router = APIRouter()


@router.post("/session/start", response_model=StartSessionResponse, status_code=201)
async def start_session(body: StartSessionRequest):
    session = await session_service.create_session(
        student_name=body.student_name,
        max_questions=body.max_questions,
    )
    return StartSessionResponse(
        session_id=session.session_id,
        student_name=session.student_name,
        message=(
            f"Session started! You'll answer up to {session.max_questions} adaptive questions. "
            f"The test may end early if your ability is estimated with sufficient precision."
        ),
    )


@router.post("/submit-answer", response_model=SubmitAnswerResponse)
async def submit_answer(body: SubmitAnswerRequest):
    result = await session_service.submit_answer(
        session_id=body.session_id,
        question_id=body.question_id,
        selected_answer=body.selected_answer,
        response_time_seconds=body.response_time_seconds,
    )
    if result is None:
        raise HTTPException(
            status_code=404,
            detail="Session not found, already completed, or question not found.",
        )
    return SubmitAnswerResponse(**result)


@router.get("/session/{session_id}/results", response_model=SessionResultResponse)
async def get_results(session_id: str):
    result = await session_service.get_session_results(session_id)
    if result is None:
        raise HTTPException(status_code=404, detail="Session not found.")
    return SessionResultResponse(**result)
