import { useEffect, useState } from "react";
import { getAuditTrail } from "../api";

export default function Audit() {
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
    <section>
      <header className="page-header">
        <div>
          <h1>Audit trail</h1>
          <p>Each lecture question is stored with the tool it used and the final answer.</p>
        </div>
      </header>

      {error && <p className="error">{error}</p>}
      {loading && <p className="muted">Loading audit trail...</p>}
      {!loading && entries.length === 0 && !error && (
        <p className="muted">No agent requests have been recorded yet.</p>
      )}

      <div className="stack">
        {[...entries].reverse().map((entry) => (
          <article key={entry.request_id || entry.timestamp} className="card">
            <div className="audit-top">
              <p className="label">{entry.user_request}</p>
              <p className={entry.safety_status === "blocked" ? "pill missing" : "pill ok"}>
                {entry.safety_status}
              </p>
            </div>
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
                <dd>{entry.timestamp}</dd>
              </div>
            </dl>
            <p className="answer">{entry.final_answer}</p>
            {entry.errors?.length > 0 && <p className="error">{entry.errors.join(" ")}</p>}
          </article>
        ))}
      </div>
    </section>
  );
}
