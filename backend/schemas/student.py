from pydantic import BaseModel, Field


class StudentRegisterRequest(BaseModel):
    telegram_id: int
    full_name: str = Field(min_length=1, max_length=200)
    university_id: str
    department_id: str
    academic_year_id: str
    semester_id: str


class StudentUpdateRequest(BaseModel):
    full_name: str | None = Field(default=None, min_length=2, max_length=200)
    semester_id: str | None = None
    notify_uploads: bool | None = None
    notify_requests: bool | None = None
    notify_moderation: bool | None = None
