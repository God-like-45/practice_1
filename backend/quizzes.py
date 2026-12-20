from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Path
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from database import get_db
from llm_service import generate_quiz
from models import Quiz, QuizAttempt, QuizQuestion
from quiz_schemas import QuizDetail, QuizHistory, QuizRequest, Result, Review, Submission

router = APIRouter(prefix="/quizzes", tags=["Quizzes"])
Database = Annotated[Session, Depends(get_db)]
QuizId = Annotated[int, Path(gt=0, le=2**63 - 1)]


def find_quiz(quiz_id: QuizId, db: Database):
    quiz = db.get(Quiz, quiz_id)
    if quiz is None:
        raise HTTPException(404, "Quiz not found")
    return quiz


@router.post("/generate", response_model=QuizDetail)
def create_quiz(request: QuizRequest, db: Database):
    generated = generate_quiz(request)

    quiz = Quiz(**request.model_dump(), questions=[
        QuizQuestion(**item.model_dump()) for item in generated.questions
    ])
    db.add(quiz)
    db.flush()
    public = QuizDetail.model_validate(quiz, from_attributes=True)
    db.commit()
    return public


@router.get("", response_model=list[QuizHistory])
def list_quizzes(db: Database):
    query = select(Quiz).options(
        selectinload(Quiz.attempts).load_only(QuizAttempt.score, QuizAttempt.created_at)
    ).order_by(Quiz.created_at.desc(), Quiz.id.desc())
    return db.scalars(query).all()


@router.get("/{quiz_id}", response_model=QuizDetail)
def read_quiz(quiz: Quiz = Depends(find_quiz)):
    return quiz


@router.post("/{quiz_id}/submit", response_model=Result)
def submit(submission: Submission, db: Database, quiz: Quiz = Depends(find_quiz)):
    choices = {a.question_id: a.selected_index for a in submission.answers}
    if len(choices) != len(submission.answers) or choices.keys() != {q.id for q in quiz.questions}:
        raise HTTPException(422, "Answer each question in this quiz exactly once.")

    review = [
        Review(question_id=q.id, selected_index=choices[q.id],
               correct_index=q.correct_index, explanation=q.explanation)
        for q in quiz.questions
    ]
    score = sum(item.selected_index == item.correct_index for item in review)
    attempt = QuizAttempt(quiz_id=quiz.id, score=score, answers=submission.model_dump()["answers"])
    db.add(attempt)
    db.flush()
    result = Result(score=score, total=len(review), created_at=attempt.created_at,
                    percentage=round(100 * score / len(review), 2), review=review)
    db.commit()
    return result
