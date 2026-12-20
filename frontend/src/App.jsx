
import { useEffect, useState } from "react";

function App() {
  const [data, setData] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    fetch("http://localhost:8000/health")
      .then((response) => {
        if (!response.ok) {
          throw new Error("Backend request failed");
        }
        return response.json();
      })
      .then((result) => setData(result))
      .catch((err) => setError(err.message));
  }, []);

  return (
    <div style={{
      fontFamily: "Arial",
      textAlign: "center",
      padding: "60px"
    }}>
      <h1>Microland Hackathon Practice</h1>
      <h2>Frontend + Backend Integration</h2>

      {data && (
        <div>
          <h3>Backend Connected!</h3>
          <p>Status: {data.status}</p>
          <p>Backend: {data.backend}</p>
          <p>Version: {data.version}</p>
        </div>
      )}

      {error && <p style={{ color: "red" }}>{error}</p>}

      {!data && !error && <p>Connecting to backend...</p>}
    </div>
  );
}

export default App;
