import { useEffect, useState, type FormEvent } from "react";
import { api } from "../services/api";
import { useApiQuery } from "../hooks/useApiQuery";

interface University {
  id: string;
  name: string;
  short_name: string;
  slug: string;
  city: string;
  country: string;
  is_active: boolean;
}

interface NamedItem {
  id: string;
  name: string;
  code?: string;
  label?: string;
  level?: number;
  sort_order?: number;
}

export default function AcademicStructure() {
  const universitiesQuery = useApiQuery<University[]>("/api/v1/universities?active_only=false", []);
  const [universityId, setUniversityId] = useState("");
  const [faculties, setFaculties] = useState<NamedItem[]>([]);
  const [facultyId, setFacultyId] = useState("");
  const [departments, setDepartments] = useState<NamedItem[]>([]);
  const [departmentId, setDepartmentId] = useState("");
  const [years, setYears] = useState<NamedItem[]>([]);
  const [yearId, setYearId] = useState("");
  const [message, setMessage] = useState("");

  const [universityName, setUniversityName] = useState("");
  const [shortName, setShortName] = useState("");
  const [city, setCity] = useState("");
  const [facultyName, setFacultyName] = useState("");
  const [facultyCode, setFacultyCode] = useState("");
  const [departmentName, setDepartmentName] = useState("");
  const [departmentCode, setDepartmentCode] = useState("");
  const [yearLabel, setYearLabel] = useState("");
  const [yearLevel, setYearLevel] = useState("1");
  const [semesterName, setSemesterName] = useState("");
  const [semesterOrder, setSemesterOrder] = useState("1");

  async function loadFaculties(id: string) {
    if (!id) {
      setFaculties([]);
      return;
    }
    const response = await api.get<NamedItem[]>(`/api/v1/universities/${id}/faculties?active_only=false`);
    setFaculties(response.data);
  }

  async function loadDepartments(id: string) {
    setDepartments([]);
    setDepartmentId("");
    setYears([]);
    setYearId("");
    if (!id) return;
    const response = await api.get<NamedItem[]>(`/api/v1/faculties/${id}/departments?active_only=false`);
    setDepartments(response.data);
  }

  async function loadYears(id: string) {
    setYears([]);
    setYearId("");
    if (!id) return;
    const response = await api.get<NamedItem[]>(`/api/v1/departments/${id}/years?active_only=false`);
    setYears(response.data);
  }

  useEffect(() => {
    if (!universityId) return;
    void loadFaculties(universityId);
  }, [universityId]);

  async function createUniversity(event: FormEvent) {
    event.preventDefault();
    setMessage("");
    try {
      const response = await api.post<{ id: string }>("/api/v1/universities", {
        name: universityName,
        short_name: shortName,
        country: "Ethiopia",
        city,
      });
      setUniversityId(response.data.id);
      setUniversityName("");
      setShortName("");
      setCity("");
      const next = await api.get<University[]>("/api/v1/universities?active_only=false");
      universitiesQuery.refresh(next.data);
      setMessage("University created.");
    } catch {
      setMessage("Could not create university.");
    }
  }

  async function createFaculty(event: FormEvent) {
    event.preventDefault();
    setMessage("");
    try {
      await api.post("/api/v1/faculties", {
        university_id: universityId,
        name: facultyName,
        code: facultyCode,
      });
      await loadFaculties(universityId);
      setFacultyName("");
      setFacultyCode("");
      setMessage("Faculty/college created.");
    } catch {
      setMessage("Could not create faculty or college.");
    }
  }

  async function createDepartment(event: FormEvent) {
    event.preventDefault();
    setMessage("");
    try {
      await api.post("/api/v1/departments", {
        faculty_id: facultyId,
        name: departmentName,
        code: departmentCode,
      });
      await loadDepartments(facultyId);
      setDepartmentName("");
      setDepartmentCode("");
      setMessage("Department created.");
    } catch {
      setMessage("Could not create department.");
    }
  }

  async function createYear(event: FormEvent) {
    event.preventDefault();
    setMessage("");
    try {
      await api.post("/api/v1/years", {
        department_id: departmentId,
        label: yearLabel,
        level: Number(yearLevel),
      });
      await loadYears(departmentId);
      setYearLabel("");
      setMessage("Academic year created.");
    } catch {
      setMessage("Could not create academic year.");
    }
  }

  async function createSemester(event: FormEvent) {
    event.preventDefault();
    setMessage("");
    try {
      await api.post("/api/v1/semesters", {
        academic_year_id: yearId,
        name: semesterName,
        sort_order: Number(semesterOrder),
      });
      setSemesterName("");
      setMessage("Semester created.");
    } catch {
      setMessage("Could not create semester.");
    }
  }

  return (
    <section>
      <h1>Academic structure</h1>
      {universitiesQuery.error && <p className="error">{universitiesQuery.error}</p>}
      {message && <p>{message}</p>}

      <div className="panel">
        <h2>Select university</h2>
        <select value={universityId} onChange={(event) => setUniversityId(event.target.value)}>
          <option value="">Choose a university</option>
          {universitiesQuery.data.map((university) => (
            <option key={university.id} value={university.id}>
              {university.name}
            </option>
          ))}
        </select>
      </div>

      <form className="panel" onSubmit={createUniversity}>
        <h2>New university</h2>
        <input placeholder="Name" value={universityName} onChange={(event) => setUniversityName(event.target.value)} required />
        <input placeholder="Short name" value={shortName} onChange={(event) => setShortName(event.target.value)} required />
        <input placeholder="City" value={city} onChange={(event) => setCity(event.target.value)} />
        <button type="submit">Create</button>
      </form>

      <form className="panel" onSubmit={createFaculty}>
        <h2>New faculty or college</h2>
        <input placeholder="Faculty/college name" value={facultyName} onChange={(event) => setFacultyName(event.target.value)} required />
        <input placeholder="Code" value={facultyCode} onChange={(event) => setFacultyCode(event.target.value)} required disabled={!universityId} />
        <button type="submit" disabled={!universityId}>Create faculty/college</button>
      </form>

      <div className="panel">
        <h2>Faculty or college</h2>
        <select value={facultyId} onChange={(event) => {
          setFacultyId(event.target.value);
          void loadDepartments(event.target.value);
        }}>
          <option value="">Choose a faculty or college</option>
          {faculties.map((faculty) => (
            <option key={faculty.id} value={faculty.id}>{faculty.name}</option>
          ))}
        </select>
      </div>

      <form className="panel" onSubmit={createDepartment}>
        <h2>New department</h2>
        <input placeholder="Department name" value={departmentName} onChange={(event) => setDepartmentName(event.target.value)} required />
        <input placeholder="Department code" value={departmentCode} onChange={(event) => setDepartmentCode(event.target.value)} required />
        <button type="submit" disabled={!facultyId}>Create department</button>
      </form>

      <div className="panel">
        <h2>Department</h2>
        <select value={departmentId} onChange={(event) => {
          setDepartmentId(event.target.value);
          void loadYears(event.target.value);
        }}>
          <option value="">Choose a department</option>
          {departments.map((department) => (
            <option key={department.id} value={department.id}>{department.name}</option>
          ))}
        </select>
      </div>

      <form className="panel" onSubmit={createYear}>
        <h2>New academic year</h2>
        <input placeholder="Year label" value={yearLabel} onChange={(event) => setYearLabel(event.target.value)} required />
        <input type="number" min="1" max="10" value={yearLevel} onChange={(event) => setYearLevel(event.target.value)} required />
        <button type="submit" disabled={!departmentId}>Create academic year</button>
      </form>

      <div className="panel">
        <h2>Academic year</h2>
        <select value={yearId} onChange={(event) => setYearId(event.target.value)}>
          <option value="">Choose an academic year</option>
          {years.map((year) => (
            <option key={year.id} value={year.id}>{year.label}</option>
          ))}
        </select>
      </div>

      <form className="panel" onSubmit={createSemester}>
        <h2>New semester</h2>
        <input placeholder="Semester name" value={semesterName} onChange={(event) => setSemesterName(event.target.value)} required />
        <input type="number" min="1" max="10" value={semesterOrder} onChange={(event) => setSemesterOrder(event.target.value)} required />
        <button type="submit" disabled={!yearId}>Create semester</button>
      </form>

      <div className="panel">
        <h2>Universities</h2>
        {universitiesQuery.loading ? <p>Loading...</p> : (
          <table>
            <thead><tr><th>Name</th><th>Short name</th><th>City</th><th>Status</th></tr></thead>
            <tbody>
              {universitiesQuery.data.map((university) => (
                <tr key={university.id}>
                  <td>{university.name}</td>
                  <td>{university.short_name}</td>
                  <td>{university.city || "-"}</td>
                  <td>{university.is_active ? "Active" : "Archived"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </section>
  );
}
