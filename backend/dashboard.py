from fastapi import APIRouter, Depends
from sqlalchemy import distinct, func, select
from sqlalchemy.orm import Session

from database import get_db
from models import Generation, Quiz, QuizAttempt

router = APIRouter(tags=["Analytics"])


@router.get("/analytics/dashboard")
def dashboard(db: Session = Depends(get_db)):
    # Normalize before averaging so each submission carries equal weight.
    percent = 100.0 * QuizAttempt.score / Quiz.question_count

    def attempts(*columns):
        return select(*columns).select_from(QuizAttempt).join(Quiz)

    overview = dict(db.execute(attempts(
        func.count(distinct(Quiz.id)).label("quizzes_attempted"),
        func.count().label("attempts"),
        func.round(func.avg(percent), 2).label("average"),
        func.round(func.max(percent), 2).label("best"),
    )).mappings().one())

    def breakdown(column):
        query = attempts(
            column.label("name"), func.count().label("attempts"),
            func.round(func.avg(percent), 2).label("average"),
        ).group_by(column).order_by(func.count().desc(), column)
        return db.execute(query).mappings().all()

    recent = attempts(
        QuizAttempt.id, Quiz.topic, Quiz.difficulty, QuizAttempt.created_at,
        QuizAttempt.score, Quiz.question_count, func.round(percent, 2).label("percentage"),
    ).order_by(QuizAttempt.created_at.desc(), QuizAttempt.id.desc()).limit(5)

    counts = {"Gemini": 0, "Groq": 0}
    counts.update(db.execute(select(Generation.provider, func.count())
                             .group_by(Generation.provider)).all())
    total = sum(counts.values())
    overview["generations"] = total
    generations = select(
        Generation.id, Generation.topic, Generation.provider, Generation.created_at
    ).order_by(Generation.created_at.desc(), Generation.id.desc()).limit(5)

    return {
        "overview": overview,
        "topics": breakdown(Quiz.topic),
        "difficulties": breakdown(Quiz.difficulty),
        "recent_attempts": db.execute(recent).mappings().all(),
        "providers": [
            {"name": name, "count": count, "percentage": round(100 * count / total, 2) if total else 0}
            for name, count in counts.items()
        ],
        "recent_generations": db.execute(generations).mappings().all(),
    }
