import { useApiQuery } from "../hooks/useApiQuery";

interface OverviewData {
  students: number;
  published_resources: number;
  pending_uploads: number;
  open_requests: number;
  downloads_today: number;
  open_reports: number;
}

export default function Overview() {
  const { data, error, loading } = useApiQuery<OverviewData>("/api/v1/analytics/overview", {
    students: 0,
    published_resources: 0,
    pending_uploads: 0,
    open_requests: 0,
    downloads_today: 0,
    open_reports: 0,
  });

  const cards: [string, number][] = [
    ["Students", data.students],
    ["Published resources", data.published_resources],
    ["Pending uploads", data.pending_uploads],
    ["Open requests", data.open_requests],
    ["Downloads today", data.downloads_today],
    ["Open reports", data.open_reports],
  ];

  return (
    <section>
      <h1>Overview</h1>
      {error && <p className="error">{error}</p>}
      {loading ? <p>Loading...</p> : (
        <div className="card-grid">
          {cards.map(([label, value]) => (
            <article className="card" key={label}>
              <span>{label}</span>
              <strong>{value}</strong>
            </article>
          ))}
        </div>
      )}
    </section>
  );
}
