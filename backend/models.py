from datetime import datetime, timezone

from sqlalchemy import JSON, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from database import Base


class Generation(Base):
    __tablename__ = "generations"

    id: Mapped[int] = mapped_column(primary_key=True)
    prompt: Mapped[str]
    topic: Mapped[str]
    summary: Mapped[str]
    key_points: Mapped[list[str]] = mapped_column(JSON)
    provider: Mapped[str]
    fallback_used: Mapped[bool]
    created_at: Mapped[str] = mapped_column(
        default=lambda: datetime.now(timezone.utc).isoformat(timespec="microseconds")
    )


def utc_now():
    return datetime.now(timezone.utc).isoformat(timespec="microseconds")


class Quiz(Base):
    __tablename__ = "quizzes"

    id: Mapped[int] = mapped_column(primary_key=True)
    topic: Mapped[str]
    difficulty: Mapped[str]
    question_count: Mapped[int]
    created_at: Mapped[str] = mapped_column(default=utc_now)
    questions: Mapped[list["QuizQuestion"]] = relationship(order_by="QuizQuestion.id")
    attempts: Mapped[list["QuizAttempt"]] = relationship(order_by="QuizAttempt.id.desc()")


class QuizQuestion(Base):
    __tablename__ = "quiz_questions"

    id: Mapped[int] = mapped_column(primary_key=True)
    quiz_id: Mapped[int] = mapped_column(ForeignKey("quizzes.id"), index=True)
    question: Mapped[str]
    options: Mapped[list[str]] = mapped_column(JSON)
    correct_index: Mapped[int]
    explanation: Mapped[str]


class QuizAttempt(Base):
    __tablename__ = "quiz_attempts"

    id: Mapped[int] = mapped_column(primary_key=True)
    quiz_id: Mapped[int] = mapped_column(ForeignKey("quizzes.id"), index=True)
    answers: Mapped[list[dict]] = mapped_column(JSON)
    score: Mapped[int]
    created_at: Mapped[str] = mapped_column(default=utc_now)
