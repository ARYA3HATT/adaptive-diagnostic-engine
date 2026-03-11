"""
Adaptive Algorithm — Production-Grade IRT Engine
=================================================

This module implements a full Computerized Adaptive Testing (CAT) engine
based on Item Response Theory (IRT), mirroring the methodology used by
ETS for the GRE, GMAC for the GMAT, and NCSBN for the NCLEX.

── IRT Model: 3-Parameter Logistic (3PL) ──────────────────────────────────────

  P(θ) = c + (1 - c) / (1 + exp(-a · (θ - b)))

  θ (theta)  — Latent ability trait, range [-3, 3] internally,
               normalized to [0, 1] for API exposure.
  b          — Item difficulty parameter, mapped [0.1, 1.0] → [-2, 2]
  a          — Discrimination: steepness of ICC curve around b (0.9–1.9)
  c          — Pseudo-guessing: lower asymptote for 4-option MCQ (0.25)

── Ability Estimation: Newton-Raphson MLE ──────────────────────────────────────

  After each response u ∈ {0, 1}, θ is updated via one Newton-Raphson
  step on the IRT log-likelihood:

    L'(θ)  = a · (P(θ)-c) · (u-P(θ)) / [P(θ) · (1-c)]
    L''(θ) ≈ -I(θ)
    θ_new  = θ - L'(θ) / L''(θ)

── Item Selection: Maximum Fisher Information (MFI) ────────────────────────────

  Fisher Information quantifies how much a given item tells us about θ:

    I(θ) = a² · (P(θ)-c)² / [P(θ) · (1-P(θ)) · (1-c)²]

  We select the unseen item with the highest I(θ_current), subject to
  per-topic content balancing. This is the gold-standard selection rule
  used in operational CATs (GRE, GMAT, NCLEX).

── Stopping Rule: Standard Error of Measurement (SEM) ──────────────────────────

  SEM = 1 / sqrt(Σ I_i(θ))

  Test terminates early when SEM < SEM_THRESHOLD (confident estimate) OR
  when max_questions is reached, whichever comes first.

── Content Balancing ───────────────────────────────────────────────────────────

  A per-topic cap prevents any single domain from dominating the test,
  ensuring diagnostic breadth across Algebra, Geometry, Vocabulary, etc.

References:
  Lord, F.M. (1980). Applications of Item Response Theory to Practical
    Testing Problems. Lawrence Erlbaum Associates.
  van der Linden, W.J. & Glas, C.A.W. (2000). Computerized Adaptive
    Testing: Theory and Practice. Kluwer Academic Publishers.
"""

import math
import logging
from typing import List, Dict, Optional, Tuple

from app.models.schemas import AnswerRecord

logger = logging.getLogger(__name__)


# ── CAT Configuration ─────────────────────────────────────────────────────────

THETA_MIN: float = -3.0
THETA_MAX: float = 3.0
NR_LEARNING_RATE: float = 0.6
SEM_THRESHOLD: float = 0.35
MAX_QUESTIONS_PER_TOPIC: int = 3
MIN_QUESTIONS_BEFORE_STOP: int = 5


# ── Core IRT Math ─────────────────────────────────────────────────────────────

def difficulty_to_b(difficulty: float) -> float:
    return (difficulty - 0.1) / 0.9 * 4.0 - 2.0


def theta_to_ability(theta: float) -> float:
    return (theta - THETA_MIN) / (THETA_MAX - THETA_MIN)


def ability_to_theta(ability: float) -> float:
    return ability * (THETA_MAX - THETA_MIN) + THETA_MIN


def irt_probability(theta: float, b: float, a: float = 1.0, c: float = 0.25) -> float:
    exponent = max(-500.0, min(500.0, -a * (theta - b)))
    return c + (1.0 - c) / (1.0 + math.exp(exponent))


def fisher_information(theta: float, b: float, a: float = 1.0, c: float = 0.25) -> float:
    p = irt_probability(theta, b, a, c)
    numerator = (a ** 2) * ((p - c) ** 2)
    denominator = p * (1.0 - p) * ((1.0 - c) ** 2)
    if denominator < 1e-10:
        return 0.0
    return numerator / denominator


# ── Ability Estimation ────────────────────────────────────────────────────────

def update_ability(
    current_ability: float,
    is_correct: bool,
    question_difficulty: float,
    discrimination: float = 1.0,
    guessing: float = 0.25,
) -> float:
    theta = ability_to_theta(current_ability)
    b = difficulty_to_b(question_difficulty)
    p = irt_probability(theta, b, discrimination, guessing)
    u = 1.0 if is_correct else 0.0

    p_minus_c = p - guessing
    p_times_1mp = p * (1.0 - p)

    if abs(p_minus_c) < 1e-9 or abs(p_times_1mp) < 1e-9:
        delta = NR_LEARNING_RATE * (u - p)
    else:
        gradient = discrimination * p_minus_c * (u - p) / (p * (1.0 - guessing))
        fi = fisher_information(theta, b, discrimination, guessing)
        hessian_abs = fi if fi > 1e-6 else 0.5
        delta = NR_LEARNING_RATE * gradient / hessian_abs

    new_theta = max(THETA_MIN, min(THETA_MAX, theta + delta))
    return theta_to_ability(new_theta)


# ── Standard Error of Measurement ────────────────────────────────────────────

def compute_sem(answers: List[AnswerRecord]) -> float:
    if not answers:
        return 1.0
    current_theta = ability_to_theta(answers[-1].ability_after)
    total_info = sum(
        fisher_information(
            theta=current_theta,
            b=difficulty_to_b(a.difficulty),
            a=getattr(a, "discrimination", 1.0),
            c=getattr(a, "guessing", 0.25),
        )
        for a in answers
    )
    if total_info < 1e-9:
        return 1.0
    return 1.0 / math.sqrt(total_info)


def should_stop_early(answers: List[AnswerRecord]) -> bool:
    if len(answers) < MIN_QUESTIONS_BEFORE_STOP:
        return False
    sem = compute_sem(answers)
    if sem < SEM_THRESHOLD:
        logger.info("Early stop: SEM=%.4f < %.2f after %d items", sem, SEM_THRESHOLD, len(answers))
        return True
    return False


# ── Maximum Fisher Information Item Selection ─────────────────────────────────

def select_best_question(
    current_ability: float,
    candidate_questions: List[dict],
    answered_topics: Dict[str, int],
) -> Optional[dict]:
    theta = ability_to_theta(current_ability)
    best_question: Optional[dict] = None
    best_info: float = -1.0

    def score_question(q: dict) -> float:
        b = difficulty_to_b(q["difficulty"])
        a = q.get("discrimination", 1.0)
        c = q.get("guessing", 0.25)
        return fisher_information(theta, b, a, c)

    for q in candidate_questions:
        if answered_topics.get(q["topic"], 0) >= MAX_QUESTIONS_PER_TOPIC:
            continue
        info = score_question(q)
        if info > best_info:
            best_info = info
            best_question = q

    if best_question is None:
        for q in candidate_questions:
            info = score_question(q)
            if info > best_info:
                best_info = info
                best_question = q

    return best_question


# ── Confidence Interval ───────────────────────────────────────────────────────

def compute_confidence_interval(
    ability: float,
    answers: List[AnswerRecord],
    z: float = 1.96,
) -> Tuple[float, float]:
    sem = compute_sem(answers)
    lower = max(0.0, round(ability - z * sem, 4))
    upper = min(1.0, round(ability + z * sem, 4))
    return lower, upper


# ── Performance Analysis ──────────────────────────────────────────────────────

def analyze_performance(answers: List[AnswerRecord]) -> dict:
    if not answers:
        return {}

    topic_data: dict = {}
    for a in answers:
        t = a.topic
        if t not in topic_data:
            topic_data[t] = {"correct": 0, "total": 0, "difficulties": [], "times": []}
        topic_data[t]["total"] += 1
        topic_data[t]["difficulties"].append(a.difficulty)
        rt = getattr(a, "response_time_seconds", None)
        if rt:
            topic_data[t]["times"].append(rt)
        if a.correct:
            topic_data[t]["correct"] += 1

    breakdown = {}
    for topic, data in topic_data.items():
        accuracy = data["correct"] / data["total"]
        avg_diff = sum(data["difficulties"]) / len(data["difficulties"])
        entry: dict = {
            "correct": data["correct"],
            "total": data["total"],
            "accuracy": round(accuracy, 2),
            "avg_difficulty_attempted": round(avg_diff, 2),
        }
        if data["times"]:
            entry["avg_response_time_seconds"] = round(
                sum(data["times"]) / len(data["times"]), 1
            )
        breakdown[topic] = entry

    return breakdown
