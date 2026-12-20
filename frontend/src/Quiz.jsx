import { useEffect, useState } from "react";
import "./Quiz.css";

async function request(url, body, signal) {
  const response = await fetch(url, body ? {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  } : { signal });
  const data = await response.json();
  if (!response.ok) {
    throw new Error(typeof data.detail === "string" ? data.detail : "Check your quiz inputs.");
  }
  return data;
}

export default function Quiz({ api }) {
  const url = api + "/quizzes";
  const [quiz, setQuiz] = useState(null);
  const [index, setIndex] = useState(0);
  const [answers, setAnswers] = useState({});
  const [result, setResult] = useState(null);
  const [history, setHistory] = useState(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [refresh, setRefresh] = useState(0);
  const current = quiz?.questions[index];

  useEffect(() => {
    if (quiz) return;
    const controller = new AbortController();
    request(url, null, controller.signal).then(setHistory).catch(() => {
      if (!controller.signal.aborted) setHistory(false);
    });
    return () => controller.abort();
  }, [url, quiz, refresh]);

  function start(next) {
    setQuiz(next);
    setAnswers({});
    setIndex(0);
    setResult(null);
    setError("");
  }

  async function run(path, body, done) {
    setBusy(true);
    setError("");
    try {
      done(await request(url + path, body));
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  function create(event) {
    event.preventDefault();
    const fields = new FormData(event.currentTarget);
    run("/generate", {
      topic: fields.get("topic").trim(),
      difficulty: fields.get("difficulty"),
      question_count: Number(fields.get("count")),
    }, start);
  }

  function submit() {
    run(`/${quiz.id}/submit`, {
      answers: quiz.questions.map(q => ({ question_id: q.id, selected_index: answers[q.id] })),
    }, setResult);
  }

  return (
    <section className="quiz">
      {error && <p role="alert">{error}</p>}
      {!quiz ? <>
        <h2>Create a quiz</h2>
        <form onSubmit={create}>
          <label>Topic<input name="topic" required pattern=".*\S.*" maxLength={300} placeholder="e.g. Photosynthesis" /></label>
          <div className="row">
            <label>Difficulty<select name="difficulty">
              <option value="easy">Easy</option>
              <option value="medium">Medium</option>
              <option value="hard">Hard</option>
            </select></label>
            <label>Questions<select name="count">
              {[5,6,7,8,9,10].map(n => <option key={n}>{n}</option>)}
            </select></label>
          </div>
          <button className="primary" disabled={busy}>{busy ? "Please wait…" : "Create quiz"}</button>
        </form>
        <h2>Quiz history</h2>
        {history === null && <p>Loading quizzes…</p>}
        {history === false && <button onClick={() => setRefresh(refresh + 1)}>Retry loading quizzes</button>}
        {history?.length === 0 && <p>Your saved quizzes and scores will appear here.</p>}
        {history && history.map(item => (
          <article key={item.id}>
            <div className="row">
              <strong>{item.topic}</strong>
              <button disabled={busy} onClick={() => run("/" + item.id, null, start)}>
                {item.attempts.length ? "Retake" : "Start"}
              </button>
            </div>
            <small>{item.difficulty} · {item.question_count} questions · {new Date(item.created_at).toLocaleString()}</small>
            {item.attempts.length > 0 && <details>
              <summary>Latest score {item.attempts[0].score}/{item.question_count} · All attempts ({item.attempts.length})</summary>
              {item.attempts.map((attempt, i) => <p key={i}>
                {new Date(attempt.created_at).toLocaleString()} · {attempt.score}/{item.question_count}
              </p>)}
            </details>}
          </article>
        ))}
      </> : <>
        <div className="row">
          <h2>{quiz.topic}</h2>
          <button disabled={busy} onClick={() => {
            if (result || !Object.keys(answers).length || window.confirm("Leave and discard your answers?")) start(null);
          }}>Quiz history</button>
        </div>
        {result ? <>
          <h3 role="status">Score {result.score}/{result.total} · {result.percentage}%</h3>
          <button onClick={() => start(quiz)}>Try again</button>
          {result.review.map((item, i) => {
            const q = quiz.questions.find(q => q.id === item.question_id);
            const correct = item.selected_index === item.correct_index;
            return <article key={q.id}>
              <strong>{i + 1}. {q.question}</strong>
              <p>{correct ? "Correct" : "Incorrect"} · Your answer: {q.options[item.selected_index]}</p>
              {!correct && <p>Correct answer: {q.options[item.correct_index]}</p>}
              <p>{item.explanation}</p>
            </article>;
          })}
        </> : <>
          <p aria-live="polite">Question {index + 1} of {quiz.question_count} · {Object.keys(answers).length} answered</p>
          <fieldset disabled={busy} key={current.id}>
            <legend>{current.question}</legend>
            {current.options.map((option, i) => <label key={i}>
              <input type="radio" name="option" checked={answers[current.id] === i}
                onChange={() => setAnswers({ ...answers, [current.id]: i })} />
              {option}
            </label>)}
          </fieldset>
          <div className="row">
            <button disabled={busy || index === 0} onClick={() => setIndex(index - 1)}>Previous</button>
            {index + 1 < quiz.question_count
              ? <button className="primary" disabled={busy} onClick={() => setIndex(index + 1)}>Next</button>
              : <button className="primary" disabled={busy || Object.keys(answers).length !== quiz.question_count}
                  onClick={submit}>{busy ? "Scoring…" : "Submit answers"}</button>}
          </div>
        </>}
      </>}
    </section>
  );
}
