
import { useEffect, useState } from "react";
import Quiz from "./Quiz";
import Dashboard from "./Dashboard";

const api = (import.meta.env.VITE_API_BASE_URL?.trim() || "/api").replace(/\/+$/, "");

function App() {
  const [page, setPage] = useState("Generate");
  const [prompt, setPrompt] = useState("");
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [history, setHistory] = useState(null);
  const [historyError, setHistoryError] = useState("");
  const [revision, setRevision] = useState(0);

  useEffect(() => {
    const controller = new AbortController();
    fetch(api + "/history", { signal: controller.signal })
      .then(response => {
        if (!response.ok) throw new Error("Could not load history.");
        return response.json();
      })
      .then(items => {
        setHistory(items);
        setHistoryError("");
      })
      .catch(err => {
        if (!controller.signal.aborted) setHistoryError(err.message);
      });
    return () => controller.abort();
  }, [revision]);

  async function deleteGeneration(id) {
    if (!window.confirm("Delete this generation from history?")) return;
    try {
      const response = await fetch(api + "/history/" + id, { method: "DELETE" });
      if (!response.ok && response.status !== 404) throw new Error("Delete failed.");
      setHistory(items => items.filter(item => item.id !== id));
      setRevision(value => value + 1);
    } catch (err) {
      setHistoryError(err.message);
    }
  }

  async function generateResponse() {
    if (!prompt.trim()) return;

    setLoading(true);
    setError("");
    setResult(null);

    try {
      const response = await fetch(
        api + "/generate-structured",
        {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
          },
          body: JSON.stringify({ prompt }),
        }
      );

      const data = await response.json();

      if (!response.ok) {
        throw new Error(Array.isArray(data.detail) ? data.detail[0]?.msg : data.detail || "Request failed");
      }

      setResult(data);
      setRevision(value => value + 1);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  return (
    <div style={{
      maxWidth: page === "Dashboard" ? "1040px" : "750px",
      width: "100%",
      boxSizing: "border-box",
      margin: "50px auto",
      padding: "20px",
      fontFamily: "Arial"
    }}>
      <h1>AI Hackathon Playground</h1>
      <nav className="modes">
        {["Generate", "Quizzes", "Dashboard"].map(name => (
          <button key={name} aria-pressed={page === name} onClick={() => setPage(name)}>{name}</button>
        ))}
      </nav>
      <div hidden={page !== "Generate"}>

      <textarea
        rows="4"
        maxLength={10000}
        style={{ width: "100%", padding: "12px", boxSizing: "border-box" }}
        placeholder="Enter your topic..."
        value={prompt}
        onChange={(e) => setPrompt(e.target.value)}
      />

      <button
        onClick={generateResponse}
        disabled={loading || !prompt.trim()}
      >
        {loading ? "Generating..." : "Generate"}
      </button>

      {error && <p style={{ color: "red" }}>{error}</p>}

      {result && (
        <div style={{ marginTop: "25px" }}>
          <h2>{result.data.topic}</h2>

          <h3>Summary</h3>
          <p>{result.data.summary}</p>

          <h3>Key Points</h3>
          <ul>
            {result.data.key_points.map((point, index) => (
              <li key={index}>{point}</li>
            ))}
          </ul>

          <hr />

          <p>Provider: <strong>{result.provider}</strong></p>
          <p>
            Fallback used: {result.fallback_used ? "Yes" : "No"}
          </p>
        </div>
      )}
      <section style={{ marginTop: "40px", textAlign: "left", overflowWrap: "anywhere" }}>
        <h2>Generation history</h2>
        {historyError && <p role="alert">{historyError} <button onClick={() => setRevision(value => value + 1)}>Refresh</button></p>}
        {!historyError && !history && <p>Loading history…</p>}
        {history?.length === 0 && <p>No saved generations yet.</p>}
        {history?.map(item => (
          <details key={item.id} style={{ borderTop: "1px solid var(--border)", padding: "14px 0" }}>
            <summary style={{ cursor: "pointer" }}>
              <strong>{item.topic}</strong> · {item.provider}{item.fallback_used && " (fallback)"}
              <br />
              <small>{new Date(item.created_at).toLocaleString()}</small>
            </summary>
            <p style={{ margin: "12px 0" }}><strong>Prompt:</strong> {item.prompt}</p>
            <p>{item.summary}</p>
            <ul>{item.key_points.map((point, index) => <li key={index}>{point}</li>)}</ul>
            <button onClick={() => deleteGeneration(item.id)}>Delete</button>
          </details>
        ))}
      </section>
      </div>
      <div hidden={page !== "Quizzes"}><Quiz api={api} /></div>
      {page === "Dashboard" && <Dashboard api={api} />}
    </div>
  );
}

export default App;
