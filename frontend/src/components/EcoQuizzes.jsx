import { useEffect, useState } from 'react';
import { supabase } from '../lib/supabase';
import OriginalQuizBank from './OriginalQuizBank'

const pillars = [
  'Climate Action & Environment',
  'Governance & Civic Education',
  'Business & Entrepreneurship',
  'Technology, Innovation, Media & Arts'
];

export default function EcoQuizzes({ user }) {
  const [quizzes, setQuizzes] = useState([]);
  const [active, setActive] = useState(null);
  const [questions, setQuestions] = useState([]);
  const [answers, setAnswers] = useState({});
  const [results, setResults] = useState(null);
  const [filter, setFilter] = useState('All');
  const [difficulty, setDifficulty] = useState('All');
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');

  async function load() {
    setLoading(true);
    const { data, error: err } = await supabase.from('quizzes')
      .select('*').eq('is_active', true).order('created_at', { ascending: false });
    if (err) setError(err.message);
    else setQuizzes(data || []);
    setLoading(false);
  }

  useEffect(() => { load(); }, []);

  async function startQuiz(quiz) {
    setBusy(true);
    setError('');
    const { data, error: err } = await supabase.from('quiz_questions')
      .select('*').eq('quiz_id', quiz.id).order('question_order');
    if (err) setError(err.message);
    else if (!data?.length) setError('This quiz has no questions yet.');
    else {
      setActive(quiz);
      setQuestions(data);
      setAnswers({});
      setResults(null);
    }
    setBusy(false);
  }

  async function submitQuiz() {
    if (!user?.id) return setError('Please sign in to take quizzes.');
    if (questions.some(q => !answers[q.id])) return setError('Please answer every question.');
    setBusy(true);
    setError('');
    try {
      const { data, error: err } = await supabase.rpc('grade_eco_quiz', {
        p_quiz_id: active.id,
        p_answers: answers
      });
      if (err) throw err;
      const result = Array.isArray(data) ? data[0] : data;
      if (!result?.results) throw new Error('Unexpected grading response.');
      setResults(result);
    } catch (e) {
      setError(e.message || 'Could not submit quiz.');
    } finally {
      setBusy(false);
    }
  }

  const visible = quizzes.filter(q =>
    (filter === 'All' || q.category === filter) &&
    (difficulty === 'All' || String(q.difficulty || '').toLowerCase() === difficulty.toLowerCase())
  );

  if (loading) return <p>Loading Eco Quizzes...</p>;

  return (
    <section className="eco-feature-page">
      <OriginalQuizBank user={user} />
      <h2>🧠 Eco Quizzes</h2>
      <p>Learn, test your knowledge and explore all four NGIH pillars.</p>
      {error && <p role="alert">{error}</p>}

      {active ? (
        <>
          <button type="button" onClick={() => { setActive(null); setResults(null); }}>← Back to Quiz Centre</button>
          <h3>{active.title}</h3>
          <p>{active.description}</p>
          {results ? (
            <>
              <h3>Quiz completed!</h3>
              <p>Your score: {results.score} / {results.results.length}</p>
              <p>Performance: {((results.score / results.results.length) * 100).toFixed(1)}%</p>
              {results.results.map((r, i) => (
                <article key={i}>
                  <strong>Question {i + 1}: {r.correct ? 'Correct' : 'Incorrect'}</strong>
                  <p>{r.question}</p>
                  <p>Your answer: {r.selected || 'Not answered'}</p>
                  <p>Correct answer: {r.correct_answer}</p>
                  <p>{r.explanation}</p>
                </article>
              ))}
              <button type="button" onClick={() => { setActive(null); setResults(null); }}>Return to Quiz Centre</button>
            </>
          ) : (
            <>
              {questions.map((q, i) => (
                <article key={q.id}>
                  <h4>Question {i + 1}</h4>
                  <p>{q.question_text}</p>
                  {['A', 'B', 'C', 'D'].map(letter => (
                    <label key={letter} style={{ display: 'block', margin: '8px 0' }}>
                      <input type="radio" name={`question-${q.id}`} checked={answers[q.id] === letter} onChange={() => setAnswers(old => ({ ...old, [q.id]: letter }))} />
                      {' '}{letter}. {q[`option_${letter.toLowerCase()}`]}
                    </label>
                  ))}
                </article>
              ))}
              <button type="button" disabled={busy} onClick={submitQuiz}>{busy ? 'Submitting...' : 'Submit Quiz'}</button>
            </>
          )}
        </>
      ) : (
        <>
          <label>NGIH pillar
            <select value={filter} onChange={e => setFilter(e.target.value)}>
              <option>All</option>{pillars.map(p => <option key={p}>{p}</option>)}
            </select>
          </label>
          <label>Difficulty
            <select value={difficulty} onChange={e => setDifficulty(e.target.value)}>
              <option>All</option><option>Easy</option><option>Medium</option><option>Hard</option>
            </select>
          </label>
          {visible.length ? visible.map(q => (
            <article key={q.id}>
              <h3>{q.title}</h3>
              <p>{q.description}</p>
              <p>{q.category} · {q.difficulty}</p>
              <button type="button" disabled={busy || !user?.id} onClick={() => startQuiz(q)}>Start Quiz</button>
            </article>
          )) : <p>No published quizzes match these filters.</p>}
          {!user?.id && <p>Sign in to take quizzes.</p>}
        </>
      )}
    </section>
  );
}
