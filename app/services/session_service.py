import uuid
import logging
from datetime import datetime
from typing import Optional
from bson import ObjectId
from app.core.database import get_db
from app.models.schemas import UserSession, AnswerRecord
from app.services.adaptive_algorithm import (
    update_ability,
    compute_sem,
    compute_confidence_interval,
    should_stop_early,
    analyze_performance,
)
from app.services.question_service import (
    get_best_question_mfi,
    get_question_by_id,
    increment_exposure,
)
from app.services.llm_service import generate_study_plan

logger = logging.getLogger(__name__)


def _session_to_doc(session: UserSession) -> dict:
    data = session.model_dump()
    data["answers"] = [a.model_dump() for a in session.answers]
    return data


async def create_session(student_name: str, max_questions: int) -> UserSession:
    session = UserSession(
        session_id=str(uuid.uuid4()),
        student_name=student_name,
        max_questions=max_questions,
    )
    db = get_db()
    await db.sessions.insert_one(_session_to_doc(session))
    logger.info("Session created: %s for '%s'", session.session_id, student_name)
    return session


async def get_session(session_id: str) -> Optional[UserSession]:
    db = get_db()
    doc = await db.sessions.find_one({"session_id": session_id})
    if not doc:
        return None
    doc.pop("_id", None)
    doc["answers"] = [AnswerRecord(**a) for a in doc.get("answers", [])]
    return UserSession(**doc)


async def _save_session(session: UserSession) -> None:
    db = get_db()
    await db.sessions.update_one(
        {"session_id": session.session_id},
        {"$set": _session_to_doc(session)},
    )


async def get_next_question(session_id: str) -> Optional[dict]:
    session = await get_session(session_id)
    if not session or session.completed:
        return None

    seen_ids = [a.question_id for a in session.answers]
    answered_topics = {}
    for a in session.answers:
        answered_topics[a.topic] = answered_topics.get(a.topic, 0) + 1

    return await get_best_question_mfi(
        current_ability=session.ability_score,
        exclude_ids=seen_ids,
        answered_topics=answered_topics,
    )


async def submit_answer(
    session_id: str,
    question_id: str,
    selected_answer: str,
    response_time_seconds: Optional[float] = None,
) -> Optional[dict]:
    session = await get_session(session_id)
    if not session or session.completed:
        return None

    question = await get_question_by_id(question_id)
    if not question:
        return None

    is_correct = selected_answer.upper() == question["correct_answer"].upper()
    old_ability = session.ability_score

    new_ability = update_ability(
        current_ability=old_ability,
        is_correct=is_correct,
        question_difficulty=question["difficulty"],
        discrimination=question.get("discrimination", 1.0),
        guessing=question.get("guessing", 0.25),
    )

    record = AnswerRecord(
        question_id=question_id,
        topic=question["topic"],
        difficulty=question["difficulty"],
        discrimination=question.get("discrimination", 1.0),
        guessing=question.get("guessing", 0.25),
        correct=is_correct,
        selected_answer=selected_answer.upper(),
        ability_before=old_ability,
        ability_after=new_ability,
        response_time_seconds=response_time_seconds,
    )

    session.answers.append(record)
    session.ability_score = new_ability
    session.questions_answered += 1
    session.updated_at = datetime.utcnow()

    new_sem = compute_sem(session.answers)
    session.sem = new_sem

    await increment_exposure(question_id)

    questions_remaining = session.max_questions - session.questions_answered
    early_stop = should_stop_early(session.answers)
    session_complete = questions_remaining <= 0 or early_stop
    session.early_stopped = early_stop and questions_remaining > 0

    ci_lower, ci_upper = compute_confidence_interval(new_ability, session.answers)

    if session_complete:
        session.completed = True
        session.study_plan = await generate_study_plan(
            student_name=session.student_name,
            final_ability=new_ability,
            sem=new_sem,
            answers=session.answers,
        )

    await _save_session(session)

    return {
        "correct": is_correct,
        "correct_answer": question["correct_answer"],
        "ability_score": round(new_ability, 4),
        "sem": round(new_sem, 4),
        "confidence_interval": [ci_lower, ci_upper],
        "questions_answered": session.questions_answered,
        "questions_remaining": max(0, questions_remaining),
        "session_complete": session_complete,
        "early_stopped": session.early_stopped,
        "message": (
            "Correct! Great work." if is_correct
            else f"Incorrect. The correct answer was {question['correct_answer']}."
        ),
    }


async def get_session_results(session_id: str) -> Optional[dict]:
    session = await get_session(session_id)
    if not session:
        return None

    correct = sum(1 for a in session.answers if a.correct)
    total = len(session.answers)
    topic_breakdown = analyze_performance(session.answers)
    ci_lower, ci_upper = compute_confidence_interval(session.ability_score, session.answers)

    return {
        "session_id": session.session_id,
        "student_name": session.student_name,
        "final_ability_score": round(session.ability_score, 4),
        "sem": round(session.sem, 4),
        "confidence_interval": [ci_lower, ci_upper],
        "questions_answered": total,
        "correct_answers": correct,
        "accuracy": round(correct / total, 2) if total > 0 else 0.0,
        "early_stopped": session.early_stopped,
        "topic_breakdown": topic_breakdown,
        "study_plan": session.study_plan,
    }
