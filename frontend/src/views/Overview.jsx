import { useEffect, useState } from "react";
import { getPipelineStatus, runPipeline } from "../api";

export default function Overview() {
  const [status, setStatus] = useState(null);
  const [error, setError] = useState("");
  const [running, setRunning] = useState(false);
  const [message, setMessage] = useState("");

  async function loadStatus() {
    setError("");
    try {
      setStatus(await getPipelineStatus());
    } catch (err) {
      setError(err.message);
    }
  }

  useEffect(() => {
    loadStatus();
  }, []);

  async function handleRun() {
    const confirmed = window.confirm(
      "Run the full pipeline? This reads the PDFs, rebuilds outputs, and can call the model."
    );
    if (!confirmed) {
      return;
    }

    setRunning(true);
    setMessage("");
    setError("");
    try {
      const result = await runPipeline();
      setMessage(result.message);
      await loadStatus();
    } catch (err) {
      setError(err.message);
    } finally {
      setRunning(false);
    }
  }

  const files = status?.output_files || {};
  const summary = status?.processing_summary;

  return (
    <section>
      <header className="page-header">
        <div>
          <h1>Pipeline</h1>
          <p>Output files produced by the document intelligence pipeline.</p>
        </div>
        <button className="primary" type="button" onClick={handleRun} disabled={running}>
          {running ? "Running pipeline..." : "Run pipeline"}
        </button>
      </header>

      {error && <p className="error">{error}</p>}
      {message && <p className="success">{message}</p>}

      <div className="file-grid">
        {Object.entries(files).map(([name, file]) => (
          <article key={name} className="card">
            <p className="label">{name.replaceAll("_", " ")}</p>
            <p className={file.exists ? "pill ok" : "pill missing"}>
              {file.exists ? "Ready" : "Missing"}
            </p>
            <p className="path">{file.path}</p>
          </article>
        ))}
      </div>

      <article className="card block">
        <h2>Processing summary</h2>
        {summary ? (
          <pre>{JSON.stringify(summary, null, 2)}</pre>
        ) : (
          <p className="muted">No processing summary has been saved yet.</p>
        )}
      </article>
    </section>
  );
}
