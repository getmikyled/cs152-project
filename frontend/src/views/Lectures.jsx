import { useEffect, useState } from "react";
import { getLecture, getLectures } from "../api";

const COLUMNS = [
  "document_id",
  "document_type",
  "course_code",
  "lecture_title",
  "instructor",
  "topics",
];

export default function Lectures() {
  const [records, setRecords] = useState([]);
  const [selected, setSelected] = useState(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    getLectures()
      .then((data) => setRecords(data.records || []))
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false));
  }, []);

  async function openLecture(documentId) {
    setError("");
    try {
      setSelected(await getLecture(documentId));
    } catch (err) {
      setSelected(null);
      setError(err.message);
    }
  }

  return (
    <section>
      <header className="page-header">
        <div>
          <h1>Lectures</h1>
          <p>Rows extracted from lecture slides and notes. Select a row to load the full record.</p>
        </div>
      </header>

      {error && <p className="error">{error}</p>}
      {loading && <p className="muted">Loading lectures...</p>}

      {!loading && records.length === 0 && !error && (
        <p className="muted">No lecture rows were returned.</p>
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
                  key={record.document_id}
                  onClick={() => openLecture(record.document_id)}
                  className={selected?.document_id === record.document_id ? "selected" : ""}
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
          <h2>{selected.document_id}</h2>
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
