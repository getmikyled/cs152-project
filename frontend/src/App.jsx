import { useEffect, useState } from "react";
import { getPipelineStatus } from "./api";
import Overview from "./views/Overview";
import Ask from "./views/Ask";
import Lectures from "./views/Lectures";
import Audit from "./views/Audit";

const VIEWS = [
  { id: "overview", label: "Pipeline" },
  { id: "ask", label: "Ask" },
  { id: "lectures", label: "Lectures" },
  { id: "audit", label: "Audit trail" },
];

export default function App() {
  const [view, setView] = useState("overview");
  const [apiState, setApiState] = useState("checking");

  useEffect(() => {
    let cancelled = false;

    getPipelineStatus()
      .then(() => {
        if (!cancelled) {
          setApiState("online");
        }
      })
      .catch(() => {
        if (!cancelled) {
          setApiState("offline");
        }
      });

    return () => {
      cancelled = true;
    };
  }, [view]);

  return (
    <div className="shell">
      <aside className="nav">
        <div className="brand">
          <span className="brand-mark">DI</span>
          <div>
            <p className="brand-title">Document Intelligence</p>
            <p className="brand-subtitle">Lecture workspace</p>
          </div>
        </div>
        <nav>
          {VIEWS.map((item) => (
            <button
              key={item.id}
              className={view === item.id ? "nav-button active" : "nav-button"}
              onClick={() => setView(item.id)}
              type="button"
            >
              {item.label}
            </button>
          ))}
        </nav>
        <p className={apiState === "online" ? "status online" : "status"}>
          API {apiState === "checking" ? "checking" : apiState}
        </p>
      </aside>
      <main className="main">
        {apiState === "offline" && (
          <p className="banner">
            The API is not reachable. Start it with{" "}
            <code>python -m uvicorn src.api.app:app --host 127.0.0.1 --port 8001</code>
          </p>
        )}
        {view === "overview" && <Overview />}
        {view === "ask" && <Ask />}
        {view === "lectures" && <Lectures />}
        {view === "audit" && <Audit />}
      </main>
    </div>
  );
}
