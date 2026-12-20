from pydantic import BaseModel, Field


class UniversityCreate(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    short_name: str = Field(min_length=1, max_length=50)
    slug: str | None = None
    country: str = "Ethiopia"
    city: str = ""


class UniversityUpdate(BaseModel):
    name: str | None = None
    short_name: str | None = None
    country: str | None = None
    city: str | None = None
    is_active: bool | None = None


class FacultyCreate(BaseModel):
    university_id: str | None = None
    name: str
    code: str


class NamedUpdate(BaseModel):
    name: str | None = None
    is_active: bool | None = None


class DepartmentCreate(BaseModel):
    faculty_id: str
    name: str
    code: str


class YearCreate(BaseModel):
    department_id: str
    label: str
    level: int = Field(ge=1, le=10)


class SemesterCreate(BaseModel):
    academic_year_id: str
    name: str
    sort_order: int = Field(ge=1, le=10)


class CourseCreate(BaseModel):
    semester_id: str
    code: str
    name: str
    description: str | None = None
    credit_hours: int | None = None


class CourseUpdate(BaseModel):
    name: str | None = None
    description: str | None = None
    credit_hours: int | None = None
    is_active: bool | None = None


class ChapterCreate(BaseModel):
    course_id: str
    title: str
    description: str | None = None
    sort_order: int = Field(ge=1, le=200)


class CategoryCreate(BaseModel):
    university_id: str | None = None
    name: str
    slug: str | None = None
    description: str | None = None
