"""Seed the Arba Minch University academic structure."""
from sqlalchemy import select

from backend.db import SessionLocal
from backend.models import AcademicYear, Course, Department, Faculty, Semester, University
from backend.utils import build_search_text, slugify


AMU_STRUCTURE = [
    (
        "Arba Minch Institute of Technology",
        "AMiT",
        [
            "Civil Engineering",
            "Electrical and Computer Engineering",
            "Mechanical Engineering",
            "Architecture and Urban Planning",
            "Surveying Engineering",
            "Information Technology",
            "Computer Science",
            "Software Engineering",
        ],
    ),
    (
        "Arba Minch Water Technology Institute",
        "AWTI",
        [
            "Hydraulic and Water Resources Engineering",
            "Water Supply and Environmental Engineering",
            "Water Resources and Irrigation Engineering",
            "Meteorology and Hydrology",
        ],
    ),
    (
        "College of Natural and Computational Sciences",
        "CNCS",
        ["Biology", "Chemistry", "Physics", "Geology", "Mathematics", "Statistics", "Sport Science"],
    ),
    (
        "College of Medicine and Health Sciences",
        "CMHS",
        [
            "Medicine",
            "Public Health",
            "Environmental Health",
            "Health Informatics",
            "Radiology",
            "Midwifery",
            "Anesthesia",
            "Medical Laboratory Science",
            "Nursing",
            "Pharmacy",
        ],
    ),
    (
        "College of Agricultural Sciences",
        "CAS",
        [
            "Animal Science",
            "Plant Science",
            "Horticulture",
            "Rural Development and Agricultural Extension",
            "Natural Resource Management",
            "Agribusiness and Value Chain Management",
            "Animal Health",
            "Food Science and Post-Harvest Technology",
            "Agricultural Economics",
            "Fisheries, Wetland and Wildlife Management",
            "Forestry",
        ],
    ),
    (
        "College of Business and Economics",
        "CBE",
        ["Accounting and Finance", "Economics", "Management", "Tourism and Hotel Management"],
    ),
    (
        "College of Social Sciences and Humanities",
        "CSSH",
        [
            "Civics and Ethical Studies",
            "English Language and Literature",
            "Geography and Environmental Studies",
            "Ethiopian Languages and Literature (Amharic)",
            "History and Heritage Management",
            "Sociology and Social Anthropology",
            "Ethiopian Languages and Literature (Gamogna)",
        ],
    ),
    ("School of Law", "LAW", ["Law"]),
    (
        "School of Pedagogical and Behavioral Sciences",
        "SPBS",
        [
            "Psychology",
            "Lifelong Learning and Community Development",
            "Special Needs and Inclusive Education",
            "Pedagogical Science",
        ],
    ),
    (
        "Sawla Campus - College of Engineering and Agro-Industrial Technology",
        "SAWLA-CEAIT",
        ["Electromechanical Engineering", "Automotive Engineering", "Food Engineering"],
    ),
    (
        "Sawla Campus - College of Commerce and Business Administration",
        "SAWLA-CCBA",
        [
            "Logistics and Supply Chain Management",
            "Finance and Development Economics",
            "Cooperative Accounting and Auditing",
            "Business Administration and Information Systems",
            "Marketing Management",
        ],
    ),
    (
        "Sawla Campus - School of Communications and Media Studies",
        "SAWLA-SCMS",
        [
            "Communication and Media Studies",
            "Public Relations and Advertisement",
            "Ethiopian Languages and Literature (Gofigna)",
        ],
    ),
    (
        "University Academic Units",
        "UAU",
        ["School of Graduate Studies", "College of Continuing and Distance Education", "Sports Academy"],
    ),
]


def seed_amu(session=None, _demo_admin_password: str | None = None) -> None:
    db = session or SessionLocal()
    own = session is None
    try:
        existing = db.execute(select(University).where(University.slug == "amu")).scalar_one_or_none()
        if existing:
            amu = existing
        else:
            amu = University(
                name="Arba Minch University",
                short_name="AMU",
                slug="amu",
                country="Ethiopia",
                city="Arba Minch",
                description="Arba Minch University",
                is_active=True,
            )
            db.add(amu)
            db.flush()

        for unit_name, unit_code, department_names in AMU_STRUCTURE:
            faculty = db.execute(
                select(Faculty).where(Faculty.university_id == amu.id, Faculty.code == unit_code)
            ).scalar_one_or_none()
            if faculty is None:
                faculty = Faculty(
                    university_id=amu.id,
                    name=unit_name,
                    code=unit_code,
                    slug=slugify(unit_code),
                    is_active=True,
                )
                db.add(faculty)
                db.flush()

            for department_name in department_names:
                department_slug = slugify(department_name)
                department = db.execute(
                    select(Department).where(
                        Department.university_id == amu.id,
                        Department.slug == department_slug,
                    )
                ).scalar_one_or_none()
                if department is None:
                    department = Department(
                        faculty_id=faculty.id,
                        university_id=amu.id,
                        name=department_name,
                        code=department_slug[:20].upper().replace("-", ""),
                        slug=department_slug,
                        is_active=True,
                    )
                    db.add(department)
                    db.flush()

                for level in range(1, 6):
                    year = db.execute(
                        select(AcademicYear).where(
                            AcademicYear.department_id == department.id,
                            AcademicYear.level == level,
                        )
                    ).scalar_one_or_none()
                    if year is None:
                        year = AcademicYear(
                            department_id=department.id,
                            university_id=amu.id,
                            year=level,
                            level=level,
                            label=f"Year {level}",
                            is_active=True,
                        )
                        db.add(year)
                        db.flush()

                    for sort_order in (1, 2):
                        semester = db.execute(
                            select(Semester).where(
                                Semester.academic_year_id == year.id,
                                Semester.sort_order == sort_order,
                            )
                        ).scalar_one_or_none()
                        if semester is None:
                            db.add(
                                Semester(
                                    academic_year_id=year.id,
                                    year_id=year.id,
                                    department_id=department.id,
                                    university_id=amu.id,
                                    name=f"Semester {sort_order}",
                                    sort_order=sort_order,
                                    is_active=True,
                                )
                            )

        software_department = db.execute(
            select(Department).where(
                Department.university_id == amu.id,
                Department.name == "Software Engineering",
            )
        ).scalars().first()
        if software_department:
            software_semester = db.execute(
                select(Semester).where(
                    Semester.department_id == software_department.id,
                    Semester.sort_order == 1,
                ).join(AcademicYear, Semester.academic_year_id == AcademicYear.id)
                .where(AcademicYear.level == 1)
            ).scalars().first()
            software_semester_2 = db.execute(
                select(Semester).where(
                    Semester.department_id == software_department.id,
                    Semester.sort_order == 2,
                ).join(AcademicYear, Semester.academic_year_id == AcademicYear.id)
                .where(AcademicYear.level == 1)
            ).scalars().first()
            if software_semester:
                baseline_courses = [
                    ("SWE101", "Introduction to Programming"),
                    ("SWE102", "Discrete Mathematics"),
                ]
                for code, name in baseline_courses:
                    if db.execute(select(Course).where(Course.code == code, Course.university_id == amu.id)).scalar_one_or_none() is None:
                        db.add(Course(
                            semester_id=software_semester.id,
                            department_id=software_department.id,
                            university_id=amu.id,
                            code=code,
                            name=name,
                            description="",
                            search_text=build_search_text(code, name),
                            is_active=True,
                        ))
            if software_semester_2:
                if db.execute(select(Course).where(Course.code == "SWE103", Course.university_id == amu.id)).scalar_one_or_none() is None:
                    db.add(Course(
                        semester_id=software_semester_2.id,
                        department_id=software_department.id,
                        university_id=amu.id,
                        code="SWE103",
                        name="Data Structures and Algorithms",
                        description="",
                        search_text=build_search_text("SWE103", "Data Structures and Algorithms"),
                        is_active=True,
                    ))

        # Reconcile every AMU department, including legacy or duplicate seed entries.
        for department in db.scalars(
            select(Department).where(Department.university_id == amu.id)
        ).all():
            for level in range(1, 6):
                year = db.execute(
                    select(AcademicYear).where(
                        AcademicYear.department_id == department.id,
                        AcademicYear.level == level,
                    )
                ).scalars().first()
                if year is None:
                    year = AcademicYear(
                        department_id=department.id,
                        university_id=amu.id,
                        year=level,
                        level=level,
                        label=f"Year {level}",
                        is_active=True,
                    )
                    db.add(year)
                    db.flush()
                for sort_order in (1, 2):
                    semester = db.execute(
                        select(Semester).where(
                            Semester.academic_year_id == year.id,
                            Semester.sort_order == sort_order,
                        )
                    ).scalars().first()
                    if semester is None:
                        db.add(
                            Semester(
                                academic_year_id=year.id,
                                year_id=year.id,
                                department_id=department.id,
                                university_id=amu.id,
                                name=f"Semester {sort_order}",
                                sort_order=sort_order,
                                is_active=True,
                            )
                        )

        if own:
            db.commit()
        else:
            db.flush()
        print("Seeded AMU baseline data.")
    except Exception:
        if own:
            db.rollback()
        raise
    finally:
        if own:
            db.close()


if __name__ == "__main__":
    seed_amu()
