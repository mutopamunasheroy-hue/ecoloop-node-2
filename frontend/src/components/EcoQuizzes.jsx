import { useEffect, useState } from 'react';
import { supabase } from '../lib/supabase';
import OriginalQuizBank from './OriginalQuizBank';
import QuizSubmissions from './QuizSubmissions';

const pillars = [
  'Climate Action & Environment',
  'Governance & Civic Education',
  'Business & Entrepreneurship',
  'Technology, Innovation, Media & Arts'
];

export default function EcoQuizzes({ user }) {
  const [quizzes, setQuizzes] = useState([]);
  const [tab, setTab] = useState('Quiz Centre');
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

  const pillarIcons = {
    'Climate Action & Environment': '🌍',
    'Governance & Civic Education': '🏛️',
    'Business & Entrepreneurship': '💼',
    'Technology, Innovation, Media & Arts': '💡'
  };

  const grouped = pillars.map(pillar => ({
    pillar,
    items: visible.filter(quiz => quiz.category === pillar)
  }));

  const otherQuizzes = visible.filter(
    quiz => !pillars.includes(quiz.category)
  );

  if (loading) return <p>Loading Eco Quizzes...</p>;

  return (
    <section className="eco-feature-page eco-quiz-page">
      <OriginalQuizBank user={user} />
      <h2>🧠 Eco Quizzes</h2>
      <p>Learn, test your knowledge, challenge yourself and contribute to environmental awareness.</p>
      <nav className="eco-quiz-tabs" aria-label="Eco Quizzes sections">
        {['Quiz Centre', 'Create a Quiz', 'My Submissions', ...(String(user?.role || '').toLowerCase() === 'super_admin' ? ['Admin Review'] : [])].map(label => (
          <button key={label} type="button" className={tab === label ? 'active' : ''} onClick={() => { setTab(label); setActive(null); setResults(null); }}>
            {label}
          </button>
        ))}
      </nav>
      {error && <p role="alert">{error}</p>}

      {tab !== 'Quiz Centre' ? (
        <QuizSubmissions
          user={user}
          view={tab === 'Create a Quiz' ? 'Create Quiz' : tab === 'Admin Review' ? 'Review Submissions' : tab}
          onViewChange={setTab}
        />
      ) : active ? (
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
              <button className="eco-quiz-primary" type="button" disabled={busy} onClick={submitQuiz}>{busy ? 'Submitting...' : 'Submit Quiz'}</button>
            </>
          )}
        </>
      ) : (
        <>
            <div className="eco-quiz-filters">
            <label>Filter by difficulty
              <select value={difficulty} onChange={e => setDifficulty(e.target.value)}>
                <option>All</option>
                <option>Easy</option>
                <option>Medium</option>
                <option>Hard</option>
              </select>
            </label>

            <label>Filter by NGIH pillar
              <select value={filter} onChange={e => setFilter(e.target.value)}>
                <option>All</option>
                {pillars.map(p => <option key={p}>{p}</option>)}
              </select>
            </label>
          </div>

          {visible.length ? (
        <div className="eco-quiz-collections">
          {grouped.filter(group => group.items.length).map(group => (
            <section className="eco-quiz-pillar" key={group.pillar}>
              <div className="eco-quiz-pillar-heading">
                <h3>{pillarIcons[group.pillar]} {group.pillar}</h3>
                <span>{group.items.length} quiz collection(s)</span>
              </div>
              <div className="eco-quiz-card-grid">
                {group.items.map(q => (
                  <article className="eco-quiz-card" key={q.id}>
                    <span className="eco-quiz-difficulty">
                      {q.difficulty || 'Easy'}
                    </span>
                    <h4>{q.title}</h4>
                    <p>{q.description || 'No description available.'}</p>
                    <button
                      className="eco-quiz-primary"
                      type="button"
                      disabled={busy || !user?.id}
                      onClick={() => startQuiz(q)}
                    >
                      Start Quiz
                    </button>
                  </article>
                ))}
              </div>
            </section>
          ))}

          {otherQuizzes.length > 0 && (
            <section className="eco-quiz-pillar">
              <div className="eco-quiz-pillar-heading">
                <h3>📚 Other Quizzes</h3>
                <span>{otherQuizzes.length} quiz collection(s)</span>
              </div>
              <div className="eco-quiz-card-grid">
                {otherQuizzes.map(q => (
                  <article className="eco-quiz-card" key={q.id}>
                    <span className="eco-quiz-difficulty">
                      {q.difficulty || 'Easy'}
                    </span>
                    <h4>{q.title}</h4>
                    <p>{q.description || 'No description available.'}</p>
                    <button
                      className="eco-quiz-primary"
                      type="button"
                      disabled={busy || !user?.id}
                      onClick={() => startQuiz(q)}
                    >
                      Start Quiz
                    </button>
                  </article>
                ))}
              </div>
            </section>
          )}
        </div>
      ) : (
        <p className="eco-quiz-empty">
          No published quizzes match the filters.
        </p>
      )}

      {!user?.id && (
            <p className="eco-quiz-empty">Sign in to take quizzes.</p>
          )}
        </>
      )}
    </section>
  );
}
