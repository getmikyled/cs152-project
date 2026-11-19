import { useEffect, useState } from "react";
import { getApiHome } from "./api";
import Home from "./views/Home";
import History from "./views/History";

export default function App() {
  const [view, setView] = useState("home");
  const [apiState, setApiState] = useState("checking");

  useEffect(() => {
    let cancelled = false;

    getApiHome()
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
    <div className="app">
      <header className="topbar">
        <h1 className="product-title">Personal Q&A Assistant</h1>
        <nav className="topnav">
          <button
            type="button"
            className={view === "home" ? "nav-link active" : "nav-link"}
            onClick={() => setView("home")}
          >
            Home
          </button>
          <button
            type="button"
            className={view === "history" ? "nav-link active" : "nav-link"}
            onClick={() => setView("history")}
          >
            History
          </button>
        </nav>
      </header>

      <main className="page">
        {apiState === "offline" && (
          <p className="banner">
            The API is not reachable. Start it with{" "}
            <code>python -m uvicorn src.api.app:app --host 127.0.0.1 --port 8001</code>
          </p>
        )}
        {view === "home" && <Home />}
        {view === "history" && <History />}
      </main>
    </div>
  );
}
