import { useState } from "react";
import { askAgent, askRag } from "../api";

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

export default function Ask() {
  const [question, setQuestion] = useState(RAG_EXAMPLES[0]);
  const [topK, setTopK] = useState(3);
  const [useCache, setUseCache] = useState(true);
  const [mode, setMode] = useState("rag");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [result, setResult] = useState(null);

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

  const examples = mode === "rag" ? RAG_EXAMPLES : AGENT_EXAMPLES;

  return (
    <section>
      <header className="page-header">
        <div>
          <h1>Ask</h1>
          <p>
            RAG answers from retrieved lecture slides and notes. The agent picks a read-only tool, then answers from that tool result.
          </p>
        </div>
      </header>

      <div className="mode-switch">
        <button
          type="button"
          className={mode === "rag" ? "primary" : "secondary"}
          onClick={() => {
            setMode("rag");
            setResult(null);
          }}
        >
          RAG
        </button>
        <button
          type="button"
          className={mode === "agent" ? "primary" : "secondary"}
          onClick={() => {
            setMode("agent");
            setResult(null);
          }}
        >
          Agent
        </button>
      </div>

      <form className="ask-form" onSubmit={handleAsk}>
        <label>
          Question
          <textarea
            value={question}
            onChange={(event) => setQuestion(event.target.value)}
            rows={4}
            required
          />
        </label>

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

        <button className="primary" type="submit" disabled={loading || !question.trim()}>
          {loading ? "Working..." : mode === "rag" ? "Ask documents" : "Ask agent"}
        </button>
      </form>

      {error && <p className="error">{error}</p>}
      {result?.mode === "rag" && <RagResult response={result.response} />}
      {result?.mode === "agent" && <AgentResult response={result.response} />}
    </section>
  );
}

function RagResult({ response }) {
  const sources = response.sources || [];

  return (
    <article className="card block">
      <h2>Answer</h2>
      <p className="answer">{response.answer}</p>
      <h3>Sources</h3>
      {sources.length === 0 ? (
        <p className="muted">No source chunks were attached.</p>
      ) : (
        <ul className="source-list">
          {sources.map((source) => (
            <li key={`${source.source_number}-${source.chunk_id}`}>
              <strong>Source {source.source_number}</strong>
              <span>{source.chunk_id}</span>
              <span>Document {source.document_id ?? source.claim_id ?? "unknown"}</span>
              <span>Chunk {source.chunk_index ?? "unknown"}</span>
              <span>Distance {source.cosine_distance}</span>
            </li>
          ))}
        </ul>
      )}
    </article>
  );
}

function AgentResult({ response }) {
  const decision = response.tool_decision || {};

  return (
    <article className="card block">
      <h2>Answer</h2>
      <p className="answer">{response.final_answer}</p>
      <dl className="meta">
        <div>
          <dt>Tool</dt>
          <dd>{response.tool_used}</dd>
        </div>
        <div>
          <dt>Reason</dt>
          <dd>{decision.reason}</dd>
        </div>
      </dl>
      <h3>Tool result</h3>
      <pre>{JSON.stringify(response.result, null, 2)}</pre>
    </article>
  );
}
