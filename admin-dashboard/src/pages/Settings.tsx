import { useEffect, useState } from "react";
import { api } from "../services/api";
import { currentUser } from "../services/auth";

interface SettingsData {
  announcement: string;
  uploads_enabled: boolean;
  points_per_approval: number;
  university_id: string | null;
}

export default function Settings() {
  const [data, setData] = useState<SettingsData | null>(null);
  const [message, setMessage] = useState("");
  const [loading, setLoading] = useState(true);
  const isSuperAdmin = currentUser()?.role === "super_admin";

  useEffect(() => {
    api
      .get<SettingsData>("/api/v1/settings")
      .then((r) => setData(r.data))
      .catch(() => setMessage("Could not load settings."))
      .finally(() => setLoading(false));
  }, []);

  async function save() {
    if (!data) return;
    setMessage("");
    try {
      const payload: Partial<SettingsData> = {
        announcement: data.announcement,
        uploads_enabled: data.uploads_enabled,
        university_id: data.university_id,
      };
      if (isSuperAdmin) {
        payload.points_per_approval = Number.isFinite(data.points_per_approval) ? data.points_per_approval : 0;
      }
      const { data: saved } = await api.patch<SettingsData>("/api/v1/settings", payload);
      setData(saved);
      setMessage("Saved.");
    } catch {
      setMessage("Could not save settings.");
    }
  }

  if (loading) return <section><h1>Settings</h1><p>Loading...</p></section>;
  if (!data) return <section><h1>Settings</h1><p className="error">{message || "Could not load settings."}</p></section>;

  return (
    <section>
      <h1>Settings</h1>
      <div className="panel">
        <label>Announcement</label>
        <textarea value={data.announcement} onChange={(e) => setData({ ...data, announcement: e.target.value })} />
        <label>
          <input type="checkbox" checked={data.uploads_enabled} onChange={(e) => setData({ ...data, uploads_enabled: e.target.checked })} />
          Uploads enabled
        </label>
        <label>Points per approval</label>
        <input
          type="number"
          value={data.points_per_approval}
          onChange={(e) => setData({ ...data, points_per_approval: Number(e.target.value) })}
          disabled={!isSuperAdmin}
        />
        <button onClick={save}>Save</button>
        {message && <p>{message}</p>}
      </div>
    </section>
  );
}
