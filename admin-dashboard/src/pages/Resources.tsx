import { useEffect, useState, type FormEvent } from "react";
import { useApiQuery } from "../hooks/useApiQuery";
import { api } from "../services/api";

interface Resource {
  id: string;
  title: string;
  university_name: string;
  course_code: string;
  category_name: string;
  status: string;
  rating_average: number | null;
}

interface NamedItem {
  id: string;
  name?: string;
  title?: string;
  code?: string;
  label?: string;
  level?: number;
  sort_order?: number;
}

export default function Resources() {
  const { data, error, loading, refresh } = useApiQuery<{ resources: Resource[]; courses: unknown[] }>(
    "/api/v1/search?q=",
    { resources: [], courses: [] },
  );

  const [universities, setUniversities] = useState<NamedItem[]>([]);
  const [faculties, setFaculties] = useState<NamedItem[]>([]);
  const [departments, setDepartments] = useState<NamedItem[]>([]);
  const [years, setYears] = useState<NamedItem[]>([]);
  const [semesters, setSemesters] = useState<NamedItem[]>([]);
  const [courses, setCourses] = useState<NamedItem[]>([]);
  const [categories, setCategories] = useState<NamedItem[]>([]);
  const [chapters, setChapters] = useState<NamedItem[]>([]);

  const [universityId, setUniversityId] = useState("");
  const [facultyId, setFacultyId] = useState("");
  const [departmentId, setDepartmentId] = useState("");
  const [yearId, setYearId] = useState("");
  const [semesterId, setSemesterId] = useState("");
  const [courseId, setCourseId] = useState("");
  const [chapterId, setChapterId] = useState("");
  const [categoryId, setCategoryId] = useState("");
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [file, setFile] = useState<File | null>(null);
  const [copyrightAttestation, setCopyrightAttestation] = useState(false);
  const [message, setMessage] = useState("");

  const [courseCode, setCourseCode] = useState("");
  const [courseName, setCourseName] = useState("");
  const [courseCreditHours, setCourseCreditHours] = useState("");
  const [chapterTitle, setChapterTitle] = useState("");
  const [chapterOrder, setChapterOrder] = useState("1");

  useEffect(() => {
    api
      .get<NamedItem[]>("/api/v1/universities?active_only=false")
      .then((response) => setUniversities(response.data))
      .catch(() => setMessage("Could not load universities."));
  }, []);

  async function loadFaculties(id: string) {
    setFaculties([]);
    setDepartments([]);
    setYears([]);
    setSemesters([]);
    setCourses([]);
    setUniversityId(id);
    if (!id) return;
    const response = await api.get<NamedItem[]>(`/api/v1/universities/${id}/faculties?active_only=false`);
    setFaculties(response.data);
    const categoryResponse = await api.get<NamedItem[]>(`/api/v1/universities/${id}/categories`);
    setCategories(categoryResponse.data);
  }

  async function loadDepartments(id: string) {
    setFacultyId(id);
    setDepartments([]);
    setYears([]);
    setSemesters([]);
    setCourses([]);
    if (!id) return;
    const response = await api.get<NamedItem[]>(`/api/v1/faculties/${id}/departments?active_only=false`);
    setDepartments(response.data);
  }

  async function loadYears(id: string) {
    setDepartmentId(id);
    setYears([]);
    setSemesters([]);
    setCourses([]);
    if (!id) return;
    const response = await api.get<NamedItem[]>(`/api/v1/departments/${id}/years?active_only=false`);
    setYears(response.data);
  }

  async function loadSemesters(id: string) {
    setYearId(id);
    setSemesters([]);
    setCourses([]);
    if (!id) return;
    const response = await api.get<NamedItem[]>(`/api/v1/years/${id}/semesters?active_only=false`);
    setSemesters(response.data);
  }

  async function loadCourses(id: string) {
    setSemesterId(id);
    setCourses([]);
    setCourseId("");
    setChapters([]);
    setChapterId("");
    if (!id) return;
    const response = await api.get<NamedItem[]>(`/api/v1/courses?semester_id=${id}&active_only=false`);
    setCourses(response.data);
  }

  async function loadChapters(id: string) {
    setCourseId(id);
    setChapters([]);
    setChapterId("");
    if (!id) return;
    const response = await api.get<NamedItem[]>(`/api/v1/courses/${id}/chapters?active_only=false`);
    setChapters(response.data);
  }

  async function createCourse(event: FormEvent) {
    event.preventDefault();
    setMessage("");
    try {
      await api.post("/api/v1/courses", {
        semester_id: semesterId,
        code: courseCode,
        name: courseName,
        credit_hours: courseCreditHours ? Number(courseCreditHours) : null,
      });
      await loadCourses(semesterId);
      setCourseCode("");
      setCourseName("");
      setCourseCreditHours("");
      setMessage("Course created.");
    } catch {
      setMessage("Could not create course.");
    }
  }

  async function createChapter(event: FormEvent) {
    event.preventDefault();
    setMessage("");
    try {
      await api.post("/api/v1/chapters", {
        course_id: courseId,
        title: chapterTitle,
        sort_order: Number(chapterOrder),
      });
      await loadChapters(courseId);
      setChapterTitle("");
      setChapterOrder("1");
      setMessage("Chapter created.");
    } catch {
      setMessage("Could not create chapter.");
    }
  }

  async function uploadResource() {
    setMessage("");
    if (!courseId || !categoryId || !file) {
      setMessage("Select a course and category, then choose a file.");
      return;
    }
    if (!copyrightAttestation) {
      setMessage("Copyright attestation is required.");
      return;
    }
    const form = new FormData();
    form.append("course_id", courseId);
    form.append("category_id", categoryId);
    form.append("title", title);
    form.append("description", description);
    form.append("topic", "");
    if (chapterId) form.append("chapter_id", chapterId);
    form.append("copyright_attestation", "true");
    form.append("file", file);
    try {
      await api.post("/api/v1/uploads", form);
      setTitle("");
      setDescription("");
      setFile(null);
      setCopyrightAttestation(false);
      setMessage("Resource uploaded and sent for moderation.");
      const next = await api.get<{ resources: Resource[]; courses: unknown[] }>("/api/v1/search?q=");
      refresh(next.data);
    } catch (uploadError: unknown) {
      const responseMessage = (uploadError as { response?: { data?: { detail?: string } } }).response?.data?.detail;
      setMessage(responseMessage || "Could not upload resource.");
    }
  }

  async function archive(id: string) {
    await api.post(`/api/v1/resources/${id}/archive`).catch(() => undefined);
    refresh((await api.get<{ resources: Resource[]; courses: unknown[] }>("/api/v1/search?q=")).data);
  }

  return (
    <section>
      <h1>Resources</h1>
      {error && <p className="error">{error}</p>}
      {message && <p>{message}</p>}

      <div className="panel">
        <h2>Upload resource</h2>
        <label>University
          <select value={universityId} onChange={(event) => void loadFaculties(event.target.value)}>
            <option value="">Choose a university</option>
            {universities.map((university) => (
              <option key={university.id} value={university.id}>{university.name}</option>
            ))}
          </select>
        </label>
        <label>Faculty or college
          <select value={facultyId} onChange={(event) => void loadDepartments(event.target.value)}>
            <option value="">Choose a faculty or college</option>
            {faculties.map((faculty) => (
              <option key={faculty.id} value={faculty.id}>{faculty.name}</option>
            ))}
          </select>
        </label>
        <label>Department
          <select value={departmentId} onChange={(event) => void loadYears(event.target.value)}>
            <option value="">Choose a department</option>
            {departments.map((department) => (
              <option key={department.id} value={department.id}>{department.name}</option>
            ))}
          </select>
        </label>
        <label>Academic year
          <select value={yearId} onChange={(event) => void loadSemesters(event.target.value)}>
            <option value="">Choose an academic year</option>
            {years.map((year) => (
              <option key={year.id} value={year.id}>{year.label}</option>
            ))}
          </select>
        </label>
        <label>Semester
          <select value={semesterId} onChange={(event) => void loadCourses(event.target.value)}>
            <option value="">Choose a semester</option>
            {semesters.map((semester) => (
              <option key={semester.id} value={semester.id}>{semester.name}</option>
            ))}
          </select>
        </label>

        <form onSubmit={createCourse}>
          <h3>Create course</h3>
          <input placeholder="Course code" value={courseCode} onChange={(event) => setCourseCode(event.target.value)} required />
          <input placeholder="Course name" value={courseName} onChange={(event) => setCourseName(event.target.value)} required />
          <input type="number" min="1" placeholder="Credit hours" value={courseCreditHours} onChange={(event) => setCourseCreditHours(event.target.value)} />
          <button type="submit" disabled={!semesterId}>Create course</button>
        </form>

        <div>
          <h3>Add resource</h3>
          <label>Course
            <select value={courseId} onChange={(event) => void loadChapters(event.target.value)}>
              <option value="">Choose a course</option>
              {courses.map((course) => (
                <option key={course.id} value={course.id}>{course.code} - {course.name}</option>
              ))}
            </select>
          </label>

          <form onSubmit={createChapter}>
            <h3>Create chapter</h3>
            <input placeholder="Chapter title" value={chapterTitle} onChange={(event) => setChapterTitle(event.target.value)} required />
            <input type="number" min="1" max="200" placeholder="Sort order" value={chapterOrder} onChange={(event) => setChapterOrder(event.target.value)} required />
            <button type="submit" disabled={!courseId}>Create chapter</button>
          </form>

          <label>Chapter
            <select value={chapterId} onChange={(event) => setChapterId(event.target.value)}>
              <option value="">No chapter</option>
              {chapters.map((chapter) => (
                <option key={chapter.id} value={chapter.id}>{chapter.title}</option>
              ))}
            </select>
          </label>
          <label>Category
            <select value={categoryId} onChange={(event) => setCategoryId(event.target.value)}>
              <option value="">Choose a category</option>
              {categories.map((category) => (
                <option key={category.id} value={category.id}>{category.name}</option>
              ))}
            </select>
          </label>
          <input placeholder="Resource title" value={title} onChange={(event) => setTitle(event.target.value)} required />
          <textarea placeholder="Description" value={description} onChange={(event) => setDescription(event.target.value)} />
          <input type="file" accept=".pdf,.doc,.docx,.ppt,.pptx,.txt,.zip,.xlsx" onChange={(event) => setFile(event.target.files?.[0] ?? null)} />
          <label>
            <input type="checkbox" checked={copyrightAttestation} onChange={(event) => setCopyrightAttestation(event.target.checked)} />
            {" "}I confirm that I own this material or may legally share it.
          </label>
          <button type="button" disabled={!courseId || !categoryId || !file} onClick={() => void uploadResource()}>Upload resource</button>
        </div>
      </div>

      <div className="panel">
        <h2>Resource library</h2>
        {loading ? <p>Loading...</p> : (
          <table>
            <thead><tr><th>Title</th><th>University</th><th>Course</th><th>Category</th><th>Rating</th><th /></tr></thead>
            <tbody>
              {(data.resources ?? []).map((resource) => (
                <tr key={resource.id}>
                  <td>{resource.title}</td>
                  <td>{resource.university_name}</td>
                  <td>{resource.course_code}</td>
                  <td>{resource.category_name}</td>
                  <td>{resource.rating_average ?? "-"}</td>
                  <td><button onClick={() => void archive(resource.id)}>Archive</button></td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </section>
  );
}
