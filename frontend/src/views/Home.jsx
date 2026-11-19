import { useEffect, useRef, useState } from "react";
import { askAgent, askRag, deleteDocument, getDocuments, uploadDocument } from "../api";

const RAG_EXAMPLES = [
  "What is this lecture about?",
  "Who is the instructor?",
  "What topics are covered?",
];

const AGENT_EXAMPLES = [
  "What is the data quality status?",
  "Summarize the pipeline outputs",
  "Show slide documents",
];

const PLACEHOLDERS = {
  rag: "RAG answers from retrieved lecture slides and notes.",
  agent: "The agent picks a read-only tool, then answers from that tool result.",
};

export default function Home() {
  const [question, setQuestion] = useState("");
  const [topK, setTopK] = useState(3);
  const [useCache, setUseCache] = useState(true);
  const [mode, setMode] = useState("rag");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [result, setResult] = useState(null);
  const [documents, setDocuments] = useState([]);
  const [documentsError, setDocumentsError] = useState("");
  const [processing, setProcessing] = useState(null);
  const fileInputRef = useRef(null);

  useEffect(() => {
    loadDocuments();
  }, []);

  async function loadDocuments() {
    try {
      const data = await getDocuments();
      setDocuments(data.documents || []);
      setDocumentsError("");
    } catch (err) {
      setDocumentsError(err.message);
    }
  }

  async function handleAsk(event) {
    event.preventDefault();
    setLoading(true);
    setError("");
    setResult(null);

    try {
      const response =
        mode === "rag"
          ? await askRag(question, Number(topK), useCache)
          : await askAgent(question);
      setResult({ mode, response });
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  async function handleUpload(event) {
    const file = event.target.files?.[0];
    event.target.value = "";
    if (!file) {
      return;
    }

    setProcessing({ name: file.name, action: "upload" });
    setDocumentsError("");
    try {
      await uploadDocument(file);
      await loadDocuments();
    } catch (err) {
      setDocumentsError(err.message);
    } finally {
      setProcessing(null);
    }
  }

  async function handleDelete(filename) {
    const confirmed = window.confirm(`Delete ${filename}? The lecture pipeline will run again.`);
    if (!confirmed) {
      return;
    }

    setProcessing({ name: filename, action: "delete" });
    setDocumentsError("");
    try {
      await deleteDocument(filename);
      await loadDocuments();
    } catch (err) {
      setDocumentsError(err.message);
    } finally {
      setProcessing(null);
    }
  }

  const examples = mode === "rag" ? RAG_EXAMPLES : AGENT_EXAMPLES;
  const answer = answerText(result, loading);
  const visibleDocuments = documentsForDisplay(documents, processing);

  return (
    <section className="workspace">
      <div className="ask-panel">
        <h1>Ask a Question!</h1>
        <div className="mode-switch">
          <button
            type="button"
            className={mode === "rag" ? "mode-button selected" : "mode-button"}
            aria-pressed={mode === "rag"}
            onClick={() => {
              setMode("rag");
              setResult(null);
            }}
          >
            RAG
          </button>
          <button
            type="button"
            className={mode === "agent" ? "mode-button selected" : "mode-button"}
            aria-pressed={mode === "agent"}
            onClick={() => {
              setMode("agent");
              setResult(null);
            }}
          >
            Agent
          </button>
        </div>

        <form className="ask-form" onSubmit={handleAsk}>
          <textarea
            value={question}
            onChange={(event) => setQuestion(event.target.value)}
            placeholder={PLACEHOLDERS[mode]}
            rows={7}
            required
          />

          <div className="example-row">
            {examples.map((example) => (
              <button
                key={example}
                type="button"
                className="chip"
                onClick={() => setQuestion(example)}
              >
                {example}
              </button>
            ))}
          </div>

          {mode === "rag" && (
            <div className="rag-options">
              <label>
                Top chunks
                <input
                  type="number"
                  min="1"
                  max="5"
                  value={topK}
                  onChange={(event) => setTopK(event.target.value)}
                />
              </label>
              <label className="check">
                <input
                  type="checkbox"
                  checked={useCache}
                  onChange={(event) => setUseCache(event.target.checked)}
                />
                Use saved answer when this exact question was asked before
              </label>
            </div>
          )}

          <button className="ask-submit" type="submit" disabled={loading || !question.trim()}>
            {loading ? "Working..." : "Ask"}
          </button>
        </form>

        {error && <p className="error">{error}</p>}

        <article className="answer-panel">
          <p className={answer ? "answer" : "answer empty"}>{answer || "ANSWER GOES HERE!"}</p>
          {result?.mode === "rag" && <RagSources response={result.response} />}
          {result?.mode === "agent" && <AgentMeta response={result.response} />}
        </article>
      </div>

      <aside className="documents-panel">
        <div className="documents-header">
          <h2>Documents</h2>
          <button
            type="button"
            className="icon-button"
            aria-label="Add a lecture PDF"
            disabled={Boolean(processing)}
            onClick={() => fileInputRef.current?.click()}
          >
            +
          </button>
          <input
            ref={fileInputRef}
            type="file"
            accept="application/pdf,.pdf"
            hidden
            onChange={handleUpload}
          />
        </div>

        {processing && (
          <p className="processing-banner" role="status">
            <span className="spinner" aria-hidden="true" />
            {processing.action === "upload"
              ? "Processing this lecture. Questions can use it when this finishes."
              : "Removing this lecture and updating the documents."}
          </p>
        )}
        {documentsError && <p className="error">{documentsError}</p>}
        {visibleDocuments.length === 0 && !documentsError && (
          <p className="muted">No lecture PDFs yet.</p>
        )}

        <ul className="document-list">
          {visibleDocuments.map((document) => (
            <li key={document.name} className={document.pending ? "pending" : ""}>
              <div className="document-copy">
                <span className="document-name">{displayName(document.name)}</span>
                <DocumentStatus document={document} />
              </div>
              {document.pending ? null : (
                <button
                  type="button"
                  className="icon-button danger"
                  aria-label={`Delete ${document.name}`}
                  disabled={Boolean(processing)}
                  onClick={() => handleDelete(document.name)}
                >
                  <TrashIcon />
                </button>
              )}
            </li>
          ))}
        </ul>
      </aside>
    </section>
  );
}

function displayName(filename) {
  return filename.replace(/\.pdf$/i, "");
}

function DocumentStatus({ document }) {
  if (document.pending) {
    return (
      <span className="processing-label">
        <span className="spinner" aria-hidden="true" />
        Processing
      </span>
    );
  }

  if (document.success) {
    return <span className="status-ready">Processed</span>;
  }

  const missed = document.missed || [];
  const notes = document.notes || [];
  if (missed.length === 0) {
    return <span className="status-missed">Status unavailable</span>;
  }

  return (
    <span className="status-missed">
      <span>Missed: {missed.join(", ")}</span>
      {notes.map((note) => (
        <span key={note} className="status-note">{note}</span>
      ))}
    </span>
  );
}

function documentsForDisplay(documents, processing) {
  if (!processing) {
    return documents;
  }

  return documents.map((document) =>
    document.name === processing.name ? { ...document, pending: true } : document,
  ).concat(
    processing.action === "upload" && !documents.some((document) => document.name === processing.name)
      ? [{ name: processing.name, pending: true }]
      : [],
  );
}

function answerText(result, loading) {
  if (loading) {
    return "Working on your question...";
  }
  if (!result) {
    return "";
  }
  if (result.mode === "rag") {
    return result.response.answer || "";
  }
  return result.response.final_answer || "";
}

function RagSources({ response }) {
  const sources = response.sources || [];
  if (sources.length === 0) {
    return null;
  }

  return (
    <ul className="source-list">
      {sources.map((source) => (
        <li key={`${source.source_number}-${source.chunk_id}`}>
          Source {source.source_number}: {source.document_id ?? source.claim_id ?? "document"}{" "}
          chunk {source.chunk_index ?? "?"}
        </li>
      ))}
    </ul>
  );
}

function AgentMeta({ response }) {
  if (!response.tool_used) {
    return null;
  }
  return <p className="tool-note">Tool: {response.tool_used}</p>;
}

function TrashIcon() {
  return (
    <svg viewBox="0 0 24 24" aria-hidden="true">
      <path
        d="M9 3h6l1 2h4v2H4V5h4l1-2zm1 6h2v9h-2V9zm4 0h2v9h-2V9zM7 9h2v9H7V9z"
        fill="currentColor"
      />
    </svg>
  );
}
