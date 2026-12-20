"""Academic hierarchy models: University, Faculty, Department, Year, Semester, Course, Chapter."""

from sqlalchemy import Boolean, Column, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from backend.models.base import Base, TimestampMixin, UUIDMixin


class University(Base, UUIDMixin, TimestampMixin):
    """University institution."""

    __tablename__ = "universities"

    name = Column(String(255), nullable=False)
    short_name = Column(String(50), nullable=True)
    slug = Column(String(100), unique=True, nullable=False, index=True)
    country = Column(String(100), nullable=True)
    city = Column(String(100), nullable=True)
    description = Column(Text, nullable=True)
    logo_url = Column(String(500), nullable=True)
    is_active = Column(Boolean, default=True, nullable=False)

    users = relationship("User", back_populates="university")
    faculties = relationship("Faculty", back_populates="university", cascade="all, delete-orphan")
    resources = relationship("Resource", back_populates="university")


class Faculty(Base, UUIDMixin, TimestampMixin):
    """Faculty within a university."""

    __tablename__ = "faculties"

    name = Column(String(255), nullable=False)
    slug = Column(String(100), nullable=False, index=True, default="")
    code = Column(String(50), nullable=False, default="")
    university_id = Column(UUID(as_uuid=True), ForeignKey("universities.id"), nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)

    university = relationship("University", back_populates="faculties")
    departments = relationship("Department", back_populates="faculty", cascade="all, delete-orphan")


class Department(Base, UUIDMixin, TimestampMixin):
    """Department within a faculty."""

    __tablename__ = "departments"

    name = Column(String(255), nullable=False)
    slug = Column(String(100), nullable=False, index=True, default="")
    code = Column(String(50), nullable=False, default="")
    faculty_id = Column(UUID(as_uuid=True), ForeignKey("faculties.id"), nullable=False)
    university_id = Column(UUID(as_uuid=True), ForeignKey("universities.id"), nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)

    faculty = relationship("Faculty", back_populates="departments")
    university = relationship("University")
    years = relationship("AcademicYear", back_populates="department", cascade="all, delete-orphan")


class AcademicYear(Base, UUIDMixin, TimestampMixin):
    """Academic year within a department."""

    __tablename__ = "academic_years"

    year = Column(Integer, nullable=True)
    label = Column(String(100), nullable=True)
    level = Column(Integer, nullable=True)
    department_id = Column(UUID(as_uuid=True), ForeignKey("departments.id"), nullable=False)
    university_id = Column(UUID(as_uuid=True), ForeignKey("universities.id"), nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)

    department = relationship("Department", back_populates="years")
    university = relationship("University")
    semesters = relationship("Semester", foreign_keys="Semester.year_id", back_populates="year", cascade="all, delete-orphan")


class Semester(Base, UUIDMixin, TimestampMixin):
    """Semester within an academic year."""

    __tablename__ = "semesters"

    name = Column(String(50), nullable=False)
    year_id = Column(UUID(as_uuid=True), ForeignKey("academic_years.id"), nullable=True)
    academic_year_id = Column(UUID(as_uuid=True), ForeignKey("academic_years.id"), nullable=True)
    department_id = Column(UUID(as_uuid=True), ForeignKey("departments.id"), nullable=True)
    sort_order = Column(Integer, default=1, nullable=False)
    university_id = Column(UUID(as_uuid=True), ForeignKey("universities.id"), nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)

    year = relationship("AcademicYear", foreign_keys="[Semester.year_id]", back_populates="semesters")
    academic_year = relationship("AcademicYear", foreign_keys="[Semester.academic_year_id]")
    university = relationship("University")
    courses = relationship("Course", back_populates="semester", cascade="all, delete-orphan")


class Course(Base, UUIDMixin, TimestampMixin):
    """Course within a semester."""

    __tablename__ = "courses"

    code = Column(String(50), nullable=False)
    name = Column(String(255), nullable=False)
    semester_id = Column(UUID(as_uuid=True), ForeignKey("semesters.id"), nullable=False)
    department_id = Column(UUID(as_uuid=True), ForeignKey("departments.id"), nullable=False)
    description = Column(Text, nullable=True)
    credit_hours = Column(Integer, nullable=True)
    university_id = Column(UUID(as_uuid=True), ForeignKey("universities.id"), nullable=False)
    search_text = Column(Text, nullable=True)
    is_active = Column(Boolean, default=True, nullable=False)

    semester = relationship("Semester", back_populates="courses")
    department = relationship("Department")
    university = relationship("University")
    chapters = relationship("Chapter", back_populates="course", cascade="all, delete-orphan")
    resources = relationship("Resource", back_populates="course")


class Chapter(Base, UUIDMixin, TimestampMixin):
    """Chapter within a course."""

    __tablename__ = "chapters"

    title = Column(String(255), nullable=False)
    order = Column(Integer, default=0)
    description = Column(Text, nullable=True)
    sort_order = Column(Integer, default=1, nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    course_id = Column(UUID(as_uuid=True), ForeignKey("courses.id"), nullable=False)
    university_id = Column(UUID(as_uuid=True), ForeignKey("universities.id"), nullable=False)

    course = relationship("Course", back_populates="chapters")
    university = relationship("University")
