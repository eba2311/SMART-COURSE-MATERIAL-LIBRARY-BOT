import { useState } from "react";
import { api } from "../services/api";
import { useApiQuery } from "../hooks/useApiQuery";

interface Upload {
  id: string;
  title: string;
  course_code: string;
  original_filename: string;
  status: string;
  contributor_id: string;
}

export default function Moderation() {
  const { data, error, loading, refresh } = useApiQuery<Upload[]>("/api/v1/moderation/queue", []);
  const [reason, setReason] = useState("");
  const [message, setMessage] = useState("");

  async function decide(id: string, action: "approve" | "reject") {
    setMessage("");
    if (action === "reject" && reason.trim().length < 3) {
      setMessage("Enter a rejection reason first.");
      return;
    }
    try {
      if (action === "approve") {
        await api.post(`/api/v1/moderation/uploads/${id}/approve`);
      } else {
        await api.post(`/api/v1/moderation/uploads/${id}/reject`, { reason });
      }
      refresh((await api.get<Upload[]>("/api/v1/moderation/queue")).data);
    } catch {
      setMessage("Action failed.");
    }
  }

  return (
    <section>
      <h1>Moderation queue</h1>
      {error && <p className="error">{error}</p>}
      {message && <p className="error">{message}</p>}
      <div className="panel">
        <input placeholder="Rejection reason" value={reason} onChange={(e) => setReason(e.target.value)} />
        {loading ? <p>Loading...</p> : (
          <table>
            <thead><tr><th>Title</th><th>Course</th><th>File</th><th>Actions</th></tr></thead>
            <tbody>
              {data.map((u) => (
                <tr key={u.id}>
                  <td>{u.title}</td>
                  <td>{u.course_code}</td>
                  <td>{u.original_filename}</td>
                  <td>
                    <button onClick={() => decide(u.id, "approve")}>Approve</button>
                    <button onClick={() => decide(u.id, "reject")}>Reject</button>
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
