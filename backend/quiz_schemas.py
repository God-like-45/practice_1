from datetime import datetime
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, field_validator

Text = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
Choice = Annotated[int, Field(strict=True, ge=0, le=3)]
Count = Annotated[int, Field(strict=True, ge=5, le=10)]


class StrictInput(BaseModel):
    model_config = ConfigDict(extra="forbid")


class QuizRequest(StrictInput):
    topic: Text = Field(max_length=300)
    difficulty: Literal["easy", "medium", "hard"]
    question_count: Count


class Question(StrictInput):
    question: Text
    options: list[Text] = Field(min_length=4, max_length=4)

    @field_validator("options")
    @classmethod
    def distinct_options(cls, options):
        if len({option.casefold() for option in options}) != 4:
            raise ValueError("Options must be distinct")
        return options


class GeneratedQuestion(Question):
    correct_index: Choice
    explanation: Text = Field(max_length=600)


class GeneratedQuiz(StrictInput):
    questions: list[GeneratedQuestion] = Field(min_length=5, max_length=10)

    @field_validator("questions")
    @classmethod
    def distinct_questions(cls, questions):
        if len({q.question.casefold() for q in questions}) != len(questions):
            raise ValueError("Questions must be distinct")
        return questions


class PublicQuestion(Question):
    id: int


class QuizInfo(QuizRequest):
    id: int
    created_at: datetime


class QuizDetail(QuizInfo):
    questions: list[PublicQuestion] = Field(min_length=5, max_length=10)


class AttemptInfo(BaseModel):
    score: int = Field(ge=0, le=10)
    created_at: datetime


class QuizHistory(QuizInfo):
    attempts: list[AttemptInfo]


class Answer(StrictInput):
    question_id: int = Field(strict=True, gt=0)
    selected_index: Choice


class Submission(StrictInput):
    answers: list[Answer] = Field(min_length=5, max_length=10)


class Review(Answer):
    correct_index: Choice
    explanation: Text


class Result(AttemptInfo):
    total: Count
    percentage: float = Field(ge=0, le=100)
    review: list[Review]
