from pydantic import BaseModel, Field


class ResourceRequestCreate(BaseModel):
    course_id: str
    chapter_id: str | None = None
    category_id: str | None = None
    title: str = Field(min_length=3, max_length=255)
    details: str | None = Field(default=None, max_length=2000)


class UploadDecisionRequest(BaseModel):
    reason: str = Field(default="", max_length=1000)
