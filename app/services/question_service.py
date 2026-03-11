import logging
from typing import Optional, List, Dict
from bson import ObjectId
from app.core.database import get_db
from app.services.adaptive_algorithm import select_best_question

logger = logging.getLogger(__name__)


def _serialize(doc: dict) -> dict:
    doc["id"] = str(doc.pop("_id"))
    return doc


async def get_question_by_id(question_id: str) -> Optional[dict]:
    db = get_db()
    try:
        doc = await db.questions.find_one({"_id": ObjectId(question_id)})
    except Exception:
        return None
    if doc:
        return _serialize(doc)
    return None


async def get_best_question_mfi(
    current_ability: float,
    exclude_ids: List[str],
    answered_topics: Dict[str, int],
) -> Optional[dict]:
    db = get_db()

    exclude_object_ids = []
    for qid in exclude_ids:
        try:
            exclude_object_ids.append(ObjectId(qid))
        except Exception:
            pass

    cursor = db.questions.find({"_id": {"$nin": exclude_object_ids}})
    candidates = await cursor.to_list(length=None)

    if not candidates:
        logger.warning("Question pool exhausted.")
        return None

    candidates = [_serialize(q) for q in candidates]
    return select_best_question(current_ability, candidates, answered_topics)


async def increment_exposure(question_id: str) -> None:
    db = get_db()
    try:
        await db.questions.update_one(
            {"_id": ObjectId(question_id)},
            {"$inc": {"exposure_count": 1}},
        )
    except Exception as e:
        logger.error("Failed to increment exposure for %s: %s", question_id, e)


async def get_all_questions() -> List[dict]:
    db = get_db()
    cursor = db.questions.find({})
    docs = await cursor.to_list(length=None)
    return [_serialize(doc) for doc in docs]
