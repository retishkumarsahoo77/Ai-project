from pydantic import BaseModel, ConfigDict, Field


class StudentCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    attendance: float = Field(ge=0, le=100)
    assessment: float = Field(ge=0, le=100)
    participation: float = Field(ge=0, le=100)


class StudentResponse(StudentCreate):
    id: int

    model_config = ConfigDict(from_attributes=True)


class FeedbackCreate(BaseModel):
    rating: int = Field(ge=1, le=5)
    comment: str = Field(min_length=1, max_length=1000)


class FeedbackResponse(FeedbackCreate):
    id: int

    model_config = ConfigDict(from_attributes=True)