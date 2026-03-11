# 🧠 Adaptive Diagnostic Engine

An AI-driven Computerized Adaptive Testing (CAT) system that determines a student's GRE proficiency by dynamically selecting questions using **Item Response Theory (IRT)** — the same mathematical framework used by ETS for the real GRE.

Built with FastAPI, MongoDB, and Grok (xAI) for personalized AI study plans.

---

## 🚀 Quick Start

### Prerequisites
- Python 3.10+
- MongoDB (local or Atlas)
- xAI API key (free at [console.x.ai](https://console.x.ai))

### 1. Clone & Install
```bash
git clone https://github.com/ARYA3HATT/adaptive-diagnostic-engine.git
cd adaptive-diagnostic-engine
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### 2. Configure Environment
```bash
cp .env.example .env
# Fill in MONGO_URI and XAI_API_KEY
```

### 3. Seed the Database
```bash
python scripts/seed_questions.py
```

### 4. Run the Server
```bash
uvicorn app.main:app --reload
# API live at http://localhost:8000
# Swagger docs at http://localhost:8000/docs
```

---

## 📡 API Documentation

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/api/session/start` | Start a new adaptive test session |
| `GET` | `/api/next-question?session_id=...` | Get next question (MFI-selected) |
| `POST` | `/api/submit-answer` | Submit answer, update ability score |
| `GET` | `/api/session/{session_id}/results` | Get results + AI study plan |
| `POST` | `/api/explain-answer` | Get AI explanation for any answer |
| `GET` | `/api/health` | Health check (API + DB status) |
| `GET` | `/api/questions` | List all questions (admin/debug) |

---

## 🧮 Adaptive Algorithm

### IRT Model: 3-Parameter Logistic (3PL)
The probability of a correct response from a student with ability θ:
```
P(θ) = c + (1 - c) / (1 + exp(-a · (θ - b)))
```

- **θ (theta)** — Student ability, normalized to [0, 1]
- **b** — Item difficulty, mapped from [0.1, 1.0] → [-2, 2]
- **a** — Discrimination: how sharply the item separates ability levels
- **c** — Pseudo-guessing: lower asymptote (0.25 for 4-option MCQ)

### Item Selection: Maximum Fisher Information (MFI)
For each question step, we select the unseen item with the highest Fisher Information at the student's current ability:
```
I(θ) = a² · (P(θ) - c)² / [P(θ) · (1 - P(θ)) · (1 - c)²]
```

This is the gold-standard CAT selection rule used operationally by the GRE, GMAT, and NCLEX.

### Ability Update: Newton-Raphson MLE
After each response, θ is updated via one Newton-Raphson step on the IRT log-likelihood:
```
θ_new = θ + learning_rate · gradient / I(θ)
```

### Stopping Rule: Standard Error of Measurement (SEM)
```
SEM = 1 / sqrt(Σ I_i(θ))
```
The test terminates early when SEM < 0.35, or when max_questions is reached. Every result includes a 95% confidence interval: `[ability ± 1.96 · SEM]`

### Content Balancing
A per-topic cap (max 3 questions per topic) ensures diagnostic breadth across all GRE domains.

---

## 🤖 AI Log

### How AI tools accelerated development
- **Algorithm design:** Used Claude to verify the 3PL IRT formula, Newton-Raphson gradient derivation, and Fisher Information function.
- **Question bank:** Generated 25 GRE-style questions across 5 topics with calibrated difficulty and IRT parameters, then manually reviewed each for correctness.
- **Prompt engineering:** Iterated the study-plan prompt to include psychometric data (SEM, CI, topic breakdown) for richer AI output.
- **Boilerplate:** FastAPI route stubs, Pydantic validators, and Motor async patterns were generated quickly, freeing time to focus on the algorithm.

### Where AI fell short
- **IRT parameter calibration:** Discrimination and guessing values need empirical calibration from real response data. AI-suggested values are reasonable starting points only.
- **Convergence tuning:** NR_LEARNING_RATE and SEM_THRESHOLD required manual experimentation — AI suggestions were a useful starting point but not sufficient without domain knowledge.
- **Architectural decisions:** Deciding between MFI and shadow-test CAT required reading academic references — AI summarized tradeoffs but couldn't make the final call.

---

## 📚 References
- Lord, F.M. (1980). *Applications of Item Response Theory to Practical Testing Problems.* Lawrence Erlbaum.
- van der Linden & Glas (2000). *Computerized Adaptive Testing: Theory and Practice.* Kluwer Academic.
