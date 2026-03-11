import os
import logging
from typing import List, Optional
from openai import OpenAI
from app.models.schemas import AnswerRecord
from app.services.adaptive_algorithm import analyze_performance, compute_sem

logger = logging.getLogger(__name__)

client = OpenAI(
    api_key=os.getenv("XAI_API_KEY"),
    base_url="https://api.x.ai/v1",
)

MODEL = "grok-3-mini"


def _build_study_plan_prompt(
    student_name: str,
    final_ability: float,
    sem: float,
    answers: List[AnswerRecord],
    topic_breakdown: dict,
) -> str:
    correct = sum(1 for a in answers if a.correct)
    total = len(answers)
    accuracy = correct / total if total else 0

    weak = [t for t, d in topic_breakdown.items() if d["accuracy"] < 0.6]
    strong = [t for t, d in topic_breakdown.items() if d["accuracy"] >= 0.8]
    medium = [t for t, d in topic_breakdown.items() if 0.6 <= d["accuracy"] < 0.8]

    topic_details = "\n".join(
        f"  - {topic}: {d['correct']}/{d['total']} correct "
        f"| accuracy {d['accuracy']*100:.0f}% "
        f"| avg difficulty {d['avg_difficulty_attempted']:.2f}"
        for topic, d in topic_breakdown.items()
    )

    if final_ability >= 0.75:
        band = "Advanced (top 25%)"
    elif final_ability >= 0.50:
        band = "Intermediate (middle 50%)"
    else:
        band = "Developing (bottom 25%)"

    ci_half = 1.96 * sem
    ci_lower = max(0, final_ability - ci_half)
    ci_upper = min(1, final_ability + ci_half)

    return f"""You are an expert GRE tutor analyzing a student's adaptive test results.

STUDENT DIAGNOSTIC REPORT
Student:         {student_name}
Ability Score:   {final_ability:.2f} / 1.0  ({band})
95% CI:          [{ci_lower:.2f}, {ci_upper:.2f}]
SEM:             {sem:.3f}
Overall:         {correct}/{total} correct ({accuracy*100:.0f}%)

TOPIC BREAKDOWN:
{topic_details}

Weak areas   (<60%): {', '.join(weak) if weak else 'None'}
Medium areas (60-79%): {', '.join(medium) if medium else 'None'}
Strong areas (>=80%): {', '.join(strong) if strong else 'None'}

Generate a highly specific, actionable 3-step personalized GRE study plan.
Each step must reference their actual performance data and specific topics.

Format exactly as:

## Your Personalized GRE Study Plan

**Step 1: [Specific Title]**
[2-3 sentences of concrete, data-driven advice]
Time: [X hours/week] for [Y weeks]

**Step 2: [Specific Title]**
[2-3 sentences of concrete, data-driven advice]
Time: [X hours/week] for [Y weeks]

**Step 3: [Specific Title]**
[2-3 sentences of concrete, data-driven advice]
Time: [X hours/week] for [Y weeks]

**GRE Readiness:** [One sentence on current readiness and next score milestone]
"""


async def generate_study_plan(
    student_name: str,
    final_ability: float,
    sem: float,
    answers: List[AnswerRecord],
) -> str:
    topic_breakdown = analyze_performance(answers)
    prompt = _build_study_plan_prompt(student_name, final_ability, sem, answers, topic_breakdown)

    try:
        response = client.chat.completions.create(
            model=MODEL,
            messages=[{"role": "user", "content": prompt}],
            max_tokens=1024,
            temperature=0.7,
        )
        return response.choices[0].message.content
    except Exception as e:
        logger.error("Study plan generation failed: %s", e)
        return f"Study plan generation failed: {str(e)}"


async def explain_answer(
    question_text: str,
    options: List[str],
    correct_answer: str,
    selected_answer: str,
    topic: str,
) -> str:
    options_text = "\n".join(options)
    was_correct = selected_answer.upper() == correct_answer.upper()

    if was_correct:
        focus = "Confirm why this answer is correct and reinforce the underlying concept."
    else:
        focus = (
            f"The student chose {selected_answer}, which is wrong. "
            f"Explain clearly why {correct_answer} is correct and why {selected_answer} is incorrect."
        )

    prompt = f"""You are a GRE tutor. A student answered a {topic} question.

Question: {question_text}

Options:
{options_text}

Correct Answer: {correct_answer}
Student Answer: {selected_answer}

Task: {focus}

Keep it to 3-4 sentences. Be clear and encouraging.
End with one sentence naming the core concept to review.
"""

    try:
        response = client.chat.completions.create(
            model=MODEL,
            messages=[{"role": "user", "content": prompt}],
            max_tokens=300,
            temperature=0.5,
        )
        return response.choices[0].message.content
    except Exception as e:
        logger.error("Explanation failed: %s", e)
        return f"Explanation unavailable: {str(e)}"
