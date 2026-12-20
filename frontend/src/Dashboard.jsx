import { useEffect, useState } from "react";
import "./Dashboard.css";

const percent = value => value == null ? "—" : value + "%";
const date = value => new Date(value).toLocaleString(undefined, {
  month: "short", day: "numeric", hour: "numeric", minute: "2-digit",
});

function Breakdown({ title, rows, providers = false }) {
  return <section>
    <h3>{title}</h3>
    <div className="stats-scroll">
      {rows.map(row => {
        const value = providers ? row.percentage : row.average;
        return <div className="stats-bar" key={row.name}>
          <div className="stats-line">
            <strong>{row.name}</strong>
            <span>{providers ? row.count : row.attempts} · {percent(value)}</span>
          </div>
          <div className="stats-track" aria-hidden="true">
            <div style={{ width: percent(value) }} />
          </div>
        </div>;
      })}
    </div>
  </section>;
}

function Recent({ rows, quizzes = false }) {
  return <section>
    <h3>{quizzes ? "Recent attempts" : "Recent generations"}</h3>
    {rows.map(row => <div className="stats-line stats-entry" key={row.id}>
      <div>
        <strong>{row.topic}</strong>
        <small>{quizzes && row.difficulty + " · "}{date(row.created_at)}</small>
      </div>
      <span>{quizzes ? <>{row.score}/{row.question_count} · {percent(row.percentage)}</> : row.provider}</span>
    </div>)}
  </section>;
}

export default function Dashboard({ api }) {
  const [data, setData] = useState(null);
  const [failed, setFailed] = useState(false);
  const [revision, setRevision] = useState(0);

  useEffect(() => {
    const controller = new AbortController();
    fetch(api + "/analytics/dashboard", { signal: controller.signal })
      .then(response => {
        if (!response.ok) throw new Error();
        return response.json();
      })
      .then(result => {
        if (!controller.signal.aborted) setData(result);
      })
      .catch(() => {
        if (!controller.signal.aborted) setFailed(true);
      });
    return () => controller.abort();
  }, [api, revision]);

  function refresh() {
    setFailed(false);
    setData(null);
    setRevision(n => n + 1);
  }

  if (failed) return <div role="alert">Couldn’t load performance data. <button onClick={refresh}>Retry</button></div>;
  if (!data) return <p role="status">Loading performance data…</p>;

  const stats = data.overview;
  const cards = [
    ["AI generations", stats.generations, "Saved responses"],
    ["Quizzes attempted", stats.quizzes_attempted, "Total attempts · " + stats.attempts],
    ["Average score", percent(stats.average), "All attempts"],
    ["Best score", percent(stats.best), "Single attempt"],
  ];

  return <div className="dashboard">
    <header className="stats-line">
      <h2>Performance dashboard</h2>
      <button onClick={refresh}>Refresh</button>
    </header>
    <div className="stats-cards">
      {cards.map(([label, value, note]) => <section key={label}>
        {label}<strong>{value}</strong><small>{note}</small>
      </section>)}
    </div>
    <h2>Quiz performance</h2>
    {stats.attempts ? <>
      <p>Bars show average scores. Each attempt counts equally, including retakes.</p>
      <div className="stats-grid">
        <Recent rows={data.recent_attempts} quizzes />
        <div className="stats-stack">
          <Breakdown title="By difficulty · attempts and average" rows={data.difficulties} />
          <Breakdown title="By topic · attempts and average" rows={data.topics} />
        </div>
      </div>
    </> : <section>Submit a quiz in Quizzes to see your scores here.</section>}
    <h2>AI generations</h2>
    {stats.generations ? <div className="stats-grid">
      <Breakdown title="Provider · count and share" rows={data.providers} providers />
      <Recent rows={data.recent_generations} />
    </div> : <section>Save your first response using Generate to see provider usage.</section>}
  </div>;
}
