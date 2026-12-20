
from typing import Annotated
from pydantic import BaseModel, ConfigDict, Field, StringConstraints

Text = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]


class PromptRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    prompt: Text = Field(max_length=10000)


class LearningResponse(BaseModel):
    topic: Text
    summary: Text
    key_points: list[Text] = Field(min_length=3, max_length=5)
