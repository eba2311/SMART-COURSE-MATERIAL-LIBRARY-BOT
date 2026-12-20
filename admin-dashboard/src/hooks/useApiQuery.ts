import { useEffect, useState } from "react";
import { api } from "../services/api";

export function useApiQuery<T>(url: string, fallback: T) {
  const [data, setData] = useState<T>(fallback);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let active = true;
    setLoading(true);
    setError("");
    api
      .get<T>(url)
      .then((response) => {
        if (active) setData(response.data);
      })
      .catch(() => {
        if (active) setError("Could not load data.");
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [url]);

  return { data, error, loading, refresh: (next: T) => setData(next) };
}
