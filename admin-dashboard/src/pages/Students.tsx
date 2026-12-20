import { useApiQuery } from "../hooks/useApiQuery";
import { api } from "../services/api";
import { useState } from "react";

interface Student {
  id: string;
  full_name: string | null;
  email: string | null;
  telegram_id: number | null;
  role: string;
  points: number;
  is_active: boolean;
  is_banned: boolean;
}

export default function Students() {
  const { data, error, loading, refresh } = useApiQuery<Student[]>("/api/v1/admin/students", []);
  const [message, setMessage] = useState("");

  async function updateStatus(student: Student, isBanned: boolean) {
    setMessage("");
    try {
      await api.patch(`/api/v1/admin/students/${student.id}`, {
        is_banned: isBanned,
        is_active: !isBanned,
      });
      const response = await api.get<Student[]>("/api/v1/admin/students");
      refresh(response.data);
      setMessage(isBanned ? "Student banned." : "Student unbanned.");
    } catch {
      setMessage("Could not update student status.");
    }
  }

  return (
    <section>
      <h1>Students</h1>
      {error && <p className="error">{error}</p>}
      {message && <p>{message}</p>}
      <div className="panel">
        {loading ? <p>Loading...</p> : (
          <table>
            <thead><tr><th>Name</th><th>Email</th><th>Telegram ID</th><th>Role</th><th>Points</th><th>Status</th><th>Action</th></tr></thead>
            <tbody>
              {data.map((s) => (
                <tr key={s.id}>
                  <td>{s.full_name || "-"}</td><td>{s.email || "-"}</td><td>{s.telegram_id || "-"}</td>
                  <td>{s.role}</td><td>{s.points}</td><td>{s.is_banned ? "Banned" : s.is_active ? "Active" : "Inactive"}</td>
                  <td>
                    <button onClick={() => void updateStatus(s, !s.is_banned)}>
                      {s.is_banned ? "Unban" : "Ban"}
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </section>
  );
}
