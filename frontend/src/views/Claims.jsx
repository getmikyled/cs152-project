import { useEffect, useState } from "react";
import { getClaim, getClaims } from "../api";

const COLUMNS = [
  "claim_id",
  "patient_name",
  "claim_status",
  "diagnosis",
  "total_claim_amount",
];

export default function Claims() {
  const [records, setRecords] = useState([]);
  const [selected, setSelected] = useState(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    getClaims()
      .then((data) => setRecords(data.records || []))
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false));
  }, []);

  async function openClaim(claimId) {
    setError("");
    try {
      setSelected(await getClaim(claimId));
    } catch (err) {
      setSelected(null);
      setError(err.message);
    }
  }

  return (
    <section>
      <header className="page-header">
        <div>
          <h1>Claims</h1>
          <p>Rows from claim_dataset.csv. Select a claim to load its full record.</p>
        </div>
      </header>

      {error && <p className="error">{error}</p>}
      {loading && <p className="muted">Loading claims...</p>}

      {!loading && records.length === 0 && !error && (
        <p className="muted">No claim rows were returned.</p>
      )}

      {records.length > 0 && (
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                {COLUMNS.map((column) => (
                  <th key={column}>{column.replaceAll("_", " ")}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {records.map((record) => (
                <tr
                  key={record.claim_id}
                  onClick={() => openClaim(record.claim_id)}
                  className={selected?.claim_id === record.claim_id ? "selected" : ""}
                >
                  {COLUMNS.map((column) => (
                    <td key={column}>{formatCell(record[column])}</td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {selected && (
        <article className="card block">
          <h2>{selected.claim_id}</h2>
          <dl className="record-grid">
            {Object.entries(selected).map(([key, value]) => (
              <div key={key}>
                <dt>{key.replaceAll("_", " ")}</dt>
                <dd>{formatCell(value)}</dd>
              </div>
            ))}
          </dl>
        </article>
      )}
    </section>
  );
}

function formatCell(value) {
  if (value === null || value === undefined || value === "") {
    return "—";
  }
  return String(value);
}
