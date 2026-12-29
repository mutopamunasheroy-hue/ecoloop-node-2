import { useEffect, useState } from 'react';
import { supabase } from '../lib/supabase';

const PILLARS = [
  'Governance & Civic Education',
  'Climate Action & Environment',
  'Business & Entrepreneurship',
  'Technology, Innovation, Media & Arts'
];
const DIFFICULTIES = ['Easy', 'Medium', 'Hard'];
const blankQuestion = () => ({
  question_text: '', option_a: '', option_b: '',
  option_c: '', option_d: '', correct_option: 'A',
  explanation: '', question_order: 1, points: 1
});

export default function QuizSubmissions({ user }) {
  const role = user?.role || user?.user_metadata?.role || user?.app_metadata?.role;
  const isSuperAdmin = role === 'super_admin';
  const userId = user?.id;
  const [tab, setTab] = useState('Create Quiz');
  const [items, setItems] = useState([]);
  const [title, setTitle] = useState('');
  const [description, setDescription] = useState('');
  const [category, setCategory] = useState(PILLARS[0]);
  const [difficulty, setDifficulty] = useState('Easy');
  const [questions, setQuestions] = useState([blankQuestion()]);
  const [editing, setEditing] = useState(null);
  const [feedback, setFeedback] = useState({});
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState('');

  async function load() {
    let query = supabase.from('quiz_submissions').select('*').order('created_at', { ascending: false });
    if (!isSuperAdmin) query = query.eq('user_id', userId);
    const { data, error } = await query;
    if (error) setMessage(error.message);
    else setItems(data || []);
  }

  useEffect(() => { if (userId) load(); }, [userId, isSuperAdmin]);

  function updateQuestion(index, key, value) {
    setQuestions(old => old.map((q, i) => i === index ? { ...q, [key]: value } : q));
  }

  function resetForm() {
    setEditing(null);
    setTitle('');
    setDescription('');
    setCategory(PILLARS[0]);
    setDifficulty('Easy');
    setQuestions([blankQuestion()]);
  }

  async function submitQuiz(e) {
    e.preventDefault();
    if (!title.trim() || !description.trim() ||
        questions.some(q => !q.question_text.trim() ||
          !q.option_a.trim() || !q.option_b.trim() ||
          !q.option_c.trim() || !q.option_d.trim() ||
          !q.explanation.trim())) {
      setMessage('Complete the title, description, every question, all four options and each explanation.');
      return;
    }
    setBusy(true);
    setMessage('');
    const payload = {
      title: title.trim(),
      description: description.trim(),
      category,
      difficulty,
      questions: questions.map((q, i) => ({ ...q, question_order: i + 1 })),
      status: 'pending'
    };
    const result = editing
      ? await supabase.from('quiz_submissions').update({
          ...payload, admin_feedback: null, reviewed_by: null, reviewed_at: null
        }).eq('id', editing).eq('user_id', userId)
      : await supabase.from('quiz_submissions').insert({ ...payload, user_id: userId });
    setBusy(false);
    if (result.error) setMessage(result.error.message);
    else {
      setMessage(editing ? 'Quiz resubmitted for review.' : 'Quiz submitted for Super Admin review.');
      resetForm();
      setTab('My Submissions');
      load();
    }
  }

  function editSubmission(item) {
    setEditing(item.id);
    setTitle(item.title || '');
    setDescription(item.description || '');
    setCategory(PILLARS.includes(item.category) ? item.category : PILLARS[0]);
    setDifficulty(DIFFICULTIES.includes(item.difficulty) ? item.difficulty : 'Easy');
    setQuestions((item.questions?.length ? item.questions : [blankQuestion()]).map(q => ({ ...q })));
    setTab('Create Quiz');
  }

  async function review(item, approve) {
    setBusy(true);
    setMessage('');
    let result;
    if (approve) {
      const { error } = await supabase.rpc('publish_quiz_submission', {
        p_submission_id: item.id
      });
      result = { error };
    } else {
      const note = feedback[item.id]?.trim();
      if (!note) {
        setBusy(false);
        setMessage('Feedback is required when rejecting a quiz.');
        return;
      }
      result = await supabase.from('quiz_submissions').update({
        status: 'rejected',
        admin_feedback: note,
        reviewed_by: userId,
        reviewed_at: new Date().toISOString(),
        updated_at: new Date().toISOString()
      }).eq('id', item.id);
    }
    setBusy(false);
    if (result.error) setMessage(result.error.message);
    else {
      setMessage(approve ? 'Quiz published.' : 'Quiz rejected. The creator can edit and resubmit.');
      load();
    }
  }

  return (
    <section className="eco-quiz-submissions">
      <h2>Quiz Contributions</h2>
      <p>Create quizzes for the EcoLoop community. Submissions require Super Admin review before publication.</p>
      <div className="eco-quiz-tabs">
        <button onClick={() => setTab('Create Quiz')}>Create Quiz</button>
        <button onClick={() => setTab('My Submissions')}>My Submissions</button>
        {isSuperAdmin && <button onClick={() => setTab('Review Submissions')}>Review Submissions</button>}
      </div>
      {message && <p role="status">{message}</p>}

      {tab === 'Create Quiz' && (
        <form onSubmit={submitQuiz}>
          <h3>{editing ? 'Edit and Resubmit Quiz' : 'Create a Quiz'}</h3>
          <label>Quiz title<input value={title} onChange={e => setTitle(e.target.value)} required /></label>
          <label>Description<textarea value={description} onChange={e => setDescription(e.target.value)} required /></label>
          <label>NGIH pillar<select value={category} onChange={e => setCategory(e.target.value)}>{PILLARS.map(p => <option key={p}>{p}</option>)}</select></label>
          <label>Difficulty<select value={difficulty} onChange={e => setDifficulty(e.target.value)}>{DIFFICULTIES.map(d => <option key={d}>{d}</option>)}</select></label>
          {questions.map((q, i) => (
            <fieldset key={i}>
              <legend>Question {i + 1}</legend>
              <label>Question<textarea value={q.question_text} onChange={e => updateQuestion(i, 'question_text', e.target.value)} required /></label>
              {['a', 'b', 'c', 'd'].map(letter => (
                <label key={letter}>Option {letter.toUpperCase()}
                  <input value={q[`option_${letter}`]} onChange={e => updateQuestion(i, `option_${letter}`, e.target.value)} required />
                </label>
              ))}
              <label>Correct answer<select value={q.correct_option} onChange={e => updateQuestion(i, 'correct_option', e.target.value)}>{['A', 'B', 'C', 'D'].map(x => <option key={x}>{x}</option>)}</select></label>
              <label>Explanation<textarea value={q.explanation} onChange={e => updateQuestion(i, 'explanation', e.target.value)} required /></label>
              {questions.length > 1 && <button type="button" onClick={() => setQuestions(old => old.filter((_, n) => n !== i))}>Remove question</button>}
            </fieldset>
          ))}
          {questions.length < 30 && <button type="button" onClick={() => setQuestions(old => [...old, blankQuestion()])}>Add question</button>}
          <button type="submit" disabled={busy}>{busy ? 'Submitting…' : editing ? 'Save Changes and Resubmit' : 'Submit Quiz for Review'}</button>
          {editing && <button type="button" onClick={resetForm}>Cancel editing</button>}
        </form>
      )}

      {tab === 'My Submissions' && (
        <div>
          {items.filter(x => x.user_id === userId).map(item => (
            <article key={item.id}>
              <h3>{item.title}</h3>
              <p>Status: {item.status}</p>
              <p>{item.category} · {item.difficulty}</p>
              {item.admin_feedback && <p>Admin feedback: {item.admin_feedback}</p>}
              {(item.status === 'pending' || item.status === 'rejected') &&
                <button onClick={() => editSubmission(item)}>Edit and Resubmit</button>}
            </article>
          ))}
          {!items.some(x => x.user_id === userId) && <p>You have not submitted any quizzes yet.</p>}
        </div>
      )}

      {tab === 'Review Submissions' && isSuperAdmin && (
        <div>
          {items.filter(x => x.status === 'pending').map(item => (
            <article key={item.id}>
              <h3>{item.title}</h3>
              <p>{item.description}</p>
              <p>{item.category} · {item.difficulty}</p>
              {(item.questions || []).map((q, i) => (
                <div key={i}>
                  <strong>{i + 1}. {q.question_text}</strong>
                  <p>A. {q.option_a} · B. {q.option_b}</p>
                  <p>C. {q.option_c} · D. {q.option_d}</p>
                  <p>Correct: {q.correct_option}</p>
                  <p>{q.explanation}</p>
                </div>
              ))}
              <textarea placeholder="Feedback required if rejecting" value={feedback[item.id] || ''} onChange={e => setFeedback(old => ({ ...old, [item.id]: e.target.value }))} />
              <button disabled={busy} onClick={() => review(item, true)}>Approve and Publish</button>
              <button disabled={busy} onClick={() => review(item, false)}>Reject Submission</button>
            </article>
          ))}
          {!items.some(x => x.status === 'pending') && <p>No pending quiz submissions.</p>}
        </div>
      )}
    </section>
  );
}
