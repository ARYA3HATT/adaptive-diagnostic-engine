import asyncio
import os
import sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from motor.motor_asyncio import AsyncIOMotorClient
from dotenv import load_dotenv

load_dotenv()

MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017")
DB_NAME = os.getenv("DB_NAME", "adaptive_engine")

QUESTIONS = [
    {
        "text": "If 3x + 6 = 21, what is the value of x?",
        "options": ["A) 3", "B) 5", "C) 7", "D) 9"],
        "correct_answer": "B",
        "difficulty": 0.15,
        "topic": "Algebra",
        "tags": ["linear equations", "basic"],
        "discrimination": 1.0,
        "guessing": 0.25,
    },
    {
        "text": "If f(x) = 2x² - 3x + 1, what is f(3)?",
        "options": ["A) 8", "B) 10", "C) 12", "D) 14"],
        "correct_answer": "B",
        "difficulty": 0.35,
        "topic": "Algebra",
        "tags": ["functions", "quadratic"],
        "discrimination": 1.2,
        "guessing": 0.25,
    },
    {
        "text": "For which value of k does the system 2x + ky = 4, x + 2y = 3 have no solution?",
        "options": ["A) 1", "B) 2", "C) 4", "D) 6"],
        "correct_answer": "C",
        "difficulty": 0.55,
        "topic": "Algebra",
        "tags": ["systems of equations"],
        "discrimination": 1.4,
        "guessing": 0.25,
    },
    {
        "text": "The sum of the roots of 3x² - 7x + 2 = 0 is:",
        "options": ["A) 2/3", "B) 7/3", "C) -7/3", "D) 3/7"],
        "correct_answer": "B",
        "difficulty": 0.72,
        "topic": "Algebra",
        "tags": ["quadratic", "Vieta's formulas"],
        "discrimination": 1.5,
        "guessing": 0.25,
    },
    {
        "text": "If log₂(x) + log₂(x-2) = 3, what is x?",
        "options": ["A) 2", "B) 3", "C) 4", "D) 6"],
        "correct_answer": "C",
        "difficulty": 0.90,
        "topic": "Algebra",
        "tags": ["logarithms", "advanced"],
        "discrimination": 1.8,
        "guessing": 0.25,
    },
    {
        "text": "What is the area of a triangle with base 8 and height 5?",
        "options": ["A) 13", "B) 20", "C) 40", "D) 80"],
        "correct_answer": "B",
        "difficulty": 0.10,
        "topic": "Geometry",
        "tags": ["triangle", "area", "basic"],
        "discrimination": 0.9,
        "guessing": 0.25,
    },
    {
        "text": "In a circle with radius 6, what is the length of an arc subtended by a 60° central angle?",
        "options": ["A) π", "B) 2π", "C) 3π", "D) 6π"],
        "correct_answer": "B",
        "difficulty": 0.40,
        "topic": "Geometry",
        "tags": ["circles", "arcs"],
        "discrimination": 1.2,
        "guessing": 0.25,
    },
    {
        "text": "A right triangle has legs of length 5 and 12. What is the length of the hypotenuse?",
        "options": ["A) 10", "B) 13", "C) 15", "D) 17"],
        "correct_answer": "B",
        "difficulty": 0.25,
        "topic": "Geometry",
        "tags": ["Pythagorean theorem"],
        "discrimination": 1.0,
        "guessing": 0.25,
    },
    {
        "text": "Two parallel lines are cut by a transversal. If one co-interior angle is 70°, what is the other?",
        "options": ["A) 70°", "B) 90°", "C) 110°", "D) 180°"],
        "correct_answer": "C",
        "difficulty": 0.60,
        "topic": "Geometry",
        "tags": ["parallel lines", "transversal"],
        "discrimination": 1.3,
        "guessing": 0.25,
    },
    {
        "text": "The diagonal of a square is 8√2. What is the area of the square?",
        "options": ["A) 32", "B) 64", "C) 96", "D) 128"],
        "correct_answer": "B",
        "difficulty": 0.80,
        "topic": "Geometry",
        "tags": ["square", "diagonal", "area"],
        "discrimination": 1.6,
        "guessing": 0.25,
    },
    {
        "text": "Choose the word most similar in meaning to BENEVOLENT:",
        "options": ["A) Malicious", "B) Charitable", "C) Indifferent", "D) Aggressive"],
        "correct_answer": "B",
        "difficulty": 0.20,
        "topic": "Vocabulary",
        "tags": ["synonyms"],
        "discrimination": 1.0,
        "guessing": 0.25,
    },
    {
        "text": "The word EPHEMERAL most nearly means:",
        "options": ["A) Eternal", "B) Transient", "C) Substantial", "D) Recurring"],
        "correct_answer": "B",
        "difficulty": 0.45,
        "topic": "Vocabulary",
        "tags": ["synonyms"],
        "discrimination": 1.3,
        "guessing": 0.25,
    },
    {
        "text": "LOQUACIOUS most nearly means:",
        "options": ["A) Silent", "B) Wise", "C) Talkative", "D) Angry"],
        "correct_answer": "C",
        "difficulty": 0.55,
        "topic": "Vocabulary",
        "tags": ["synonyms"],
        "discrimination": 1.2,
        "guessing": 0.25,
    },
    {
        "text": "Which word is most nearly OPPOSITE in meaning to LACONIC?",
        "options": ["A) Verbose", "B) Concise", "C) Quiet", "D) Terse"],
        "correct_answer": "A",
        "difficulty": 0.75,
        "topic": "Vocabulary",
        "tags": ["antonyms"],
        "discrimination": 1.5,
        "guessing": 0.25,
    },
    {
        "text": "The professor's argument was described as TENDENTIOUS. This most likely means the argument was:",
        "options": ["A) Well-reasoned and objective", "B) Promoting a particular cause", "C) Lacking in evidence", "D) Overly simplistic"],
        "correct_answer": "B",
        "difficulty": 0.92,
        "topic": "Vocabulary",
        "tags": ["contextual meaning"],
        "discrimination": 1.9,
        "guessing": 0.25,
    },
    {
        "text": "The mean of 5 numbers is 12. If four of the numbers are 10, 11, 13, and 14, what is the fifth?",
        "options": ["A) 10", "B) 11", "C) 12", "D) 13"],
        "correct_answer": "C",
        "difficulty": 0.20,
        "topic": "Data Analysis",
        "tags": ["mean", "arithmetic"],
        "discrimination": 1.0,
        "guessing": 0.25,
    },
    {
        "text": "A dataset has values: 3, 7, 7, 9, 10. What is the median?",
        "options": ["A) 7", "B) 7.2", "C) 8", "D) 9"],
        "correct_answer": "A",
        "difficulty": 0.30,
        "topic": "Data Analysis",
        "tags": ["median", "statistics"],
        "discrimination": 1.0,
        "guessing": 0.25,
    },
    {
        "text": "In a normal distribution, approximately what percentage of data falls within 2 standard deviations of the mean?",
        "options": ["A) 68%", "B) 90%", "C) 95%", "D) 99%"],
        "correct_answer": "C",
        "difficulty": 0.50,
        "topic": "Data Analysis",
        "tags": ["normal distribution"],
        "discrimination": 1.4,
        "guessing": 0.25,
    },
    {
        "text": "A bag has 4 red and 6 blue marbles. Two are drawn without replacement. What is P(both red)?",
        "options": ["A) 2/15", "B) 4/25", "C) 8/90", "D) 1/6"],
        "correct_answer": "A",
        "difficulty": 0.70,
        "topic": "Data Analysis",
        "tags": ["probability", "combinations"],
        "discrimination": 1.5,
        "guessing": 0.25,
    },
    {
        "text": "If X and Y are independent events with P(X)=0.4 and P(Y)=0.3, what is P(X∪Y)?",
        "options": ["A) 0.12", "B) 0.58", "C) 0.70", "D) 1.00"],
        "correct_answer": "B",
        "difficulty": 0.85,
        "topic": "Data Analysis",
        "tags": ["probability", "union"],
        "discrimination": 1.7,
        "guessing": 0.25,
    },
    {
        "text": "All mammals are warm-blooded. Whales are mammals. Which conclusion is definitely true?",
        "options": ["A) Whales live in the ocean", "B) Whales are warm-blooded", "C) All warm-blooded animals are mammals", "D) Whales breathe air only"],
        "correct_answer": "B",
        "difficulty": 0.15,
        "topic": "Critical Reasoning",
        "tags": ["deductive logic"],
        "discrimination": 0.9,
        "guessing": 0.25,
    },
    {
        "text": "A study found that people who drink coffee daily have fewer headaches. Which would most WEAKEN this conclusion?",
        "options": ["A) Tea drinkers also report fewer headaches", "B) The study only included office workers", "C) People with chronic headaches often avoid caffeine due to sensitivity", "D) Coffee contains antioxidants"],
        "correct_answer": "C",
        "difficulty": 0.50,
        "topic": "Critical Reasoning",
        "tags": ["weaken argument"],
        "discrimination": 1.4,
        "guessing": 0.25,
    },
    {
        "text": "If the city builds a stadium, property values increase. Values have increased. Concluding 'a stadium was built' commits which error?",
        "options": ["A) Slippery slope", "B) Ad hominem", "C) Affirming the consequent", "D) Straw man"],
        "correct_answer": "C",
        "difficulty": 0.78,
        "topic": "Critical Reasoning",
        "tags": ["logical fallacy"],
        "discrimination": 1.7,
        "guessing": 0.25,
    },
    {
        "text": "'Banning social media for under-18s will protect mental health' — Which assumption is this MOST reliant on?",
        "options": ["A) Teenagers spend too much money online", "B) Social media is a primary cause of mental health issues in teens", "C) Parents cannot supervise their children online", "D) Adults are not affected by social media"],
        "correct_answer": "B",
        "difficulty": 0.65,
        "topic": "Critical Reasoning",
        "tags": ["identify assumption"],
        "discrimination": 1.5,
        "guessing": 0.25,
    },
    {
        "text": "Economist A: 'Raising minimum wage always causes unemployment.' Economist B: 'Seattle showed no significant job losses after a wage increase.' B's response is best described as:",
        "options": ["A) An appeal to authority", "B) Empirical evidence challenging a general claim", "C) A red herring", "D) An ad hominem attack"],
        "correct_answer": "B",
        "difficulty": 0.88,
        "topic": "Critical Reasoning",
        "tags": ["evaluate argument"],
        "discrimination": 1.8,
        "guessing": 0.25,
    },
]


async def seed():
    client = AsyncIOMotorClient(MONGO_URI)
    db = client[DB_NAME]

    existing = await db.questions.count_documents({})
    if existing > 0:
        print(f"⚠️  {existing} questions already exist. Dropping and re-seeding...")
        await db.questions.drop()

    result = await db.questions.insert_many(QUESTIONS)
    print(f"✅ Seeded {len(result.inserted_ids)} questions into '{DB_NAME}.questions'")

    await db.questions.create_index("difficulty")
    await db.questions.create_index("topic")
    await db.sessions.create_index("session_id", unique=True)
    print("✅ Indexes created.")

    client.close()


if __name__ == "__main__":
    asyncio.run(seed())
