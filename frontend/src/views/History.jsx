import { useEffect, useState } from "react";
import { getAuditTrail } from "../api";

export default function History() {
  const [entries, setEntries] = useState([]);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    getAuditTrail()
      .then((data) => setEntries(data.entries || []))
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false));
  }, []);

  return (
    <section className="history-page">
      <h1>History</h1>
      <p className="lede">Questions asked through the agent, including the tool it used.</p>

      {error && <p className="error">{error}</p>}
      {loading && <p className="muted">Loading history...</p>}
      {!loading && entries.length === 0 && !error && (
        <p className="muted">No questions have been recorded yet.</p>
      )}

      <div className="stack">
        {[...entries].reverse().map((entry) => (
          <article key={entry.request_id || entry.timestamp} className="history-card">
            <div className="history-top">
              <h2>{entry.user_request}</h2>
              <p className={entry.safety_status === "blocked" ? "pill missing" : "pill ok"}>
                {entry.safety_status}
              </p>
            </div>
            <p className="answer">{entry.final_answer}</p>
            <dl className="meta">
              <div>
                <dt>Tool</dt>
                <dd>{entry.tool_used}</dd>
              </div>
              <div>
                <dt>Rows</dt>
                <dd>{entry.row_count ?? "—"}</dd>
              </div>
              <div>
                <dt>Time</dt>
                <dd>{formatTime(entry.timestamp)}</dd>
              </div>
            </dl>
            {entry.errors?.length > 0 && <p className="error">{entry.errors.join(" ")}</p>}
          </article>
        ))}
      </div>
    </section>
  );
}

function formatTime(timestamp) {
  if (!timestamp) {
    return "—";
  }
  const parsed = new Date(timestamp);
  if (Number.isNaN(parsed.getTime())) {
    return timestamp;
  }
  return parsed.toLocaleString();
}
