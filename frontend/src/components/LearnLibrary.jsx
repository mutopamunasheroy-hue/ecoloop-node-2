import { useEffect, useMemo, useState } from 'react'
import { supabase } from '../lib/supabase'
import { learningData } from '../data/learningLessons'
import exploreQuizQuestions from '../data/exploreQuizQuestions.json'
import './LearnLibrary.css'

const pillarEmoji = {
  'Climate Action & Environment': '🌍',
  'Governance & Civic Education': '🏛️',
  'Business & Entrepreneurship': '💡',
  'Technology, Innovation, Media & Arts': '💻'
};
const pillarLabel = (name) => `${pillarEmoji[name] || '📚'} ${name}`;


const lessons = learningData.READING_TOPICS.map((item, index) => {
  const [title, category, description, originalContent, action] = item
  const details = learningData.LESSON_DETAILS[title] || []
  return {
    id: `eco_${String(index + 1).padStart(3, '0')}`,
    title, category, description, action,
    minutes: 4,
    content: [
      ['Understanding the topic', [originalContent, details[0]].filter(Boolean).join('\n\n')],
      ['Why it matters', details[1] || description],
      ['Putting it into practice', details[2] || action]
    ]
  }
})

const pillars = learningData.PILLARS

export default function LearnLibrary({ user, role }) {
  const [tab, setTab] = useState('discover')
  const [quizAnswers, setQuizAnswers] = useState({})
  const [quizSubmitted, setQuizSubmitted] = useState(false)
  const [quizScore, setQuizScore] = useState(null)
  const [category, setCategory] = useState('All categories')
  const [search, setSearch] = useState('')
  const [page, setPage] = useState(1)
  const [selected, setSelected] = useState(null)
  const [groups, setGroups] = useState([])
  const [groupId, setGroupId] = useState('')
  const [completed, setCompleted] = useState([])
  const [comments, setComments] = useState([])
  const [comment, setComment] = useState('')
  const [resources, setResources] = useState([])
  const [pending, setPending] = useState([])
  const [message, setMessage] = useState('')
  const [busy, setBusy] = useState(false)
  const [resourceTitle, setResourceTitle] = useState('')
  const [resourceDescription, setResourceDescription] = useState('')
  const [resourceCategory, setResourceCategory] = useState(pillars[0])
  const [licence, setLicence] = useState('')
  const [resourceUrl, setResourceUrl] = useState('')
  const [resourceFile, setResourceFile] = useState(null)

  const userId = user?.id
  const name = user?.user_metadata?.full_name || user?.full_name || user?.email || 'EcoLoop Member'
  const coordinator = ['coordinator', 'admin', 'super_admin', 'super admin'].includes(
    String(role || user?.role || user?.user_metadata?.role || '').toLowerCase()
  )

  const filtered = useMemo(() => lessons.filter(item => {
    const matchesCategory = category === 'All categories' || item.category === category
    const term = search.trim().toLowerCase()
    return matchesCategory && `${item.title} ${item.description} ${pillarLabel(item.category)}`.toLowerCase().includes(term)
  }), [category, search])

  const pageCount = Math.max(1, Math.ceil(filtered.length / 10))
  const visible = filtered.slice((page - 1) * 10, page * 10)

  async function loadProgress() {
    if (!userId) return
    const { data } = await supabase.from('learning_completions')
      .select('lesson_id').eq('user_id', userId)
      .is('group_id', groupId || null)
    setCompleted((data || []).map(item => item.lesson_id))
  }

  async function loadGroups() {
    if (!userId) return
    const { data: memberships } = await supabase.from('group_memberships')
      .select('group_id').eq('user_id', userId).eq('status', 'approved')
    const ids = (memberships || []).map(item => item.group_id).filter(Boolean)
    if (!ids.length) return
    const { data } = await supabase.from('community_groups')
      .select('*').in('id', ids)
    setGroups(data || [])
  }

  async function loadResources() {
    const { data, error } = await supabase.from('learning_resources')
      .select('*').eq('status', 'approved').order('created_at', { ascending: false })
    if (!error) setResources(data || [])
  }

  async function loadPending() {
    if (!coordinator) return
    const { data, error } = await supabase.from('learning_resources')
      .select('*').eq('status', 'pending').order('created_at', { ascending: false })
    if (!error) setPending(data || [])
  }

  async function loadComments(lessonId) {
    const { data } = await supabase.from('learning_comments').select('*')
      .eq('content_type', 'lesson').eq('content_id', lessonId)
      .order('created_at', { ascending: true })
    setComments(data || [])
  }

  useEffect(() => {
    loadGroups()
    loadResources()
    loadPending()
  }, [userId, coordinator])

  useEffect(() => {
    loadProgress()
  }, [userId, groupId])

  useEffect(() => {
    if (selected) loadComments(selected.id)
  }, [selected?.id])

  async function markComplete() {
    if (!userId || !selected || busy) return
    setBusy(true)
    setMessage('')
    let query = supabase.from('learning_completions').select('id')
      .eq('user_id', userId).eq('lesson_id', selected.id)
    query = groupId ? query.eq('group_id', groupId) : query.is('group_id', null)
    const { data, error } = await query.limit(1)

    if (error) setMessage(error.message)
    else if (data?.length) setMessage('This lesson is already completed for this activity.')
    else {
      const result = await supabase.from('learning_completions').insert({
        user_id: userId, group_id: groupId || null, lesson_id: selected.id
      })
      if (result.error) setMessage(result.error.message)
      else {
        setCompleted(old => [...old, selected.id])
        setMessage('Lesson completion recorded!')
      }
    }
    setBusy(false)
  }

  async function postComment(event) {
    event.preventDefault()
    if (!userId || !selected || !comment.trim() || busy) return
    setBusy(true)
    const payload = {
      user_id: userId, full_name: name, content_type: 'lesson',
      content_id: selected.id, comment: comment.trim()
    }
    const group = groups.find(item => item.id === groupId)
    if (group) payload.group_name = group.group_name || group.name

    let result = await supabase.from('learning_comments').insert(payload).select().single()
    if (result.error && payload.group_name) {
      delete payload.group_name
      result = await supabase.from('learning_comments').insert(payload).select().single()
    }
    if (result.error) setMessage(result.error.message)
    else {
      setComments(old => [...old, result.data])
      setComment('')
      setMessage('Your comment has been shared!')
    }
    setBusy(false)
  }

  async function submitResource(event) {
    event.preventDefault()
    if (!userId || busy) return
    if (!resourceTitle.trim() || !resourceDescription.trim() || !licence.trim()) {
      setMessage('Please complete the title, description and copyright/licence information.')
      return
    }
    if (!resourceUrl.trim() && !resourceFile) {
      setMessage('Please provide a resource link or upload a PDF.')
      return
    }
    if (resourceFile && resourceFile.type !== 'application/pdf') {
      setMessage('Only PDF files can be uploaded.')
      return
    }

    setBusy(true)
    setMessage('')
    let filePath = null
    try {
      if (resourceFile) {
        filePath = `${userId}/${crypto.randomUUID()}_${resourceFile.name}`
        const { error } = await supabase.storage.from('learning-resources')
          .upload(filePath, resourceFile, { contentType: 'application/pdf' })
        if (error) throw error
      }

      const { error } = await supabase.from('learning_resources').insert({
        title: resourceTitle.trim(),
        description: resourceDescription.trim(),
        category: resourceCategory,
        licence: licence.trim(),
        resource_url: resourceUrl.trim() || null,
        file_path: filePath,
        submitted_by: userId,
        status: 'pending'
      })
      if (error) throw error

      setMessage('Resource submitted for coordinator approval!')
      setResourceTitle('')
      setResourceDescription('')
      setLicence('')
      setResourceUrl('')
      setResourceFile(null)
      await loadPending()
    } catch (error) {
      setMessage(`Resource submission failed: ${error.message}`)
    }
    setBusy(false)
  }

  async function reviewResource(resource, status) {
    if (!coordinator || busy) return
    setBusy(true)
    const { error } = await supabase.from('learning_resources')
      .update({ status }).eq('id', resource.id)
    if (error) setMessage(error.message)
    else {
      setMessage(`Resource ${status}.`)
      await loadPending()
      await loadResources()
    }
    setBusy(false)
  }

  async function downloadResource(resource) {
    if (!userId) {
      setMessage('Please sign in to download this resource.')
      return
    }
    const { data, error } = await supabase.storage.from('learning-resources')
      .download(resource.file_path)
    if (error) setMessage(error.message)
    else {
      const url = URL.createObjectURL(data)
      const link = document.createElement('a')
      link.href = url
      link.download = `${resource.title.replace(/[\\/:*?"<>|]/g, '-')}.pdf`
      link.click()
      URL.revokeObjectURL(url)
    }
  }

  return (
    <main className="eco-learn">
      <header className="eco-learn-intro">
        <div className="eco-learn-eyebrow">ECOLOOP · LEARNING & DEVELOPMENT</div>
        <h2>📚 Explore & Learn</h2>
        <p>Learn something useful. Understand why it matters. Do something with that knowledge.</p>
        <div className="eco-learn-banner">
          🌱 Explore knowledge, discover new ideas, build practical skills and share what you know.
        </div>
      </header>

      <nav className="eco-learn-tabs">
        <button className={tab === 'discover' ? 'active' : ''} onClick={() => { setTab('discover'); setSelected(null) }}>
          📚 Discover
        </button>
        <button className={tab === 'resources' ? 'active' : ''} onClick={() => { setTab('resources'); setSelected(null) }}>
          🌍 Resource Library
        </button>
        <button className={tab === 'quiz' ? 'active' : ''} onClick={() => { setTab('quiz'); setSelected(null); setMessage('') }}>
          🧠 Knowledge Challenge
        </button>
      </nav>

      {message && <p className="eco-learn-message" role="status">{message}</p>}

      {tab === 'discover' && (
        selected ? (
          <section className="eco-learn-detail">
            <button className="eco-learn-back" onClick={() => { setSelected(null); setMessage('') }}>
              ← Back to learning library
            </button>
            <div className="eco-learn-card">
              <h2>{selected.title}</h2>
              <div className="eco-learn-meta">{selected.category} · {selected.minutes} minute read</div>
              {selected.content.map(([heading, paragraph]) => (
                <section className="eco-learn-content" key={heading}>
                  <h3>{heading}</h3>
                  <p>{paragraph}</p>
                </section>
              ))}
              <div className="eco-learn-action">
                <strong>🌱 Your action:</strong> {selected.action}
              </div>
              <button className="eco-learn-primary" onClick={markComplete}
                disabled={!userId || busy || completed.includes(selected.id)}>
                {completed.includes(selected.id) ? '✓ Lesson completed' : '✅ Mark lesson as completed'}
              </button>
              {!userId && <p>Sign in to record your learning progress.</p>}
            </div>

            <section className="eco-learn-discussion">
              <h3>💬 Community discussion</h3>
              {comments.length ? comments.map(item => (
                <article className="eco-learn-comment" key={item.id}>
                  <strong>{item.full_name || 'EcoLoop Member'}</strong>
                  {item.group_name && <small> · {item.group_name}</small>}
                  <p>{item.comment}</p>
                  <small>{item.created_at ? new Date(item.created_at).toLocaleString() : ''}</small>
                </article>
              )) : <p className="eco-learn-muted">No comments yet. Start the conversation!</p>}
              {userId && (
                <form onSubmit={postComment}>
                  <textarea value={comment} onChange={e => setComment(e.target.value)}
                    placeholder="Share your thoughts" maxLength={1000} />
                  <button className="eco-learn-primary" disabled={busy || !comment.trim()}>Post comment</button>
                </form>
              )}
            </section>
          </section>
        ) : (
          <section>
            <h3>📚 Discover & Learn</h3>
            <p>Explore 50 learning materials across all four NGIH pillars. Build knowledge, connect ideas to community challenges and take practical action.</p>

            {userId && (
              <label className="eco-learn-group">
                Where should this activity count?
                <select value={groupId} onChange={e => setGroupId(e.target.value)}>
                  <option value=""> {name} (Individual)</option>
                  {groups.map(group => <option key={group.id} value={group.id}>{group.group_name || group.name || group.title || 'Community Group'}</option>)}
                </select>
              </label>
            )}

            <div className="eco-learn-filters">
              <label>
                Explore a learning area
                <select value={pillarLabel(category)} onChange={e => { setCategory(e.target.value); setPage(1) }}>
                  <option>All categories</option>
                  {pillars.map(item => <option key={item}>{item}</option>)}
                </select>
              </label>
              <label>
                Search learning materials
                <input value={search} onChange={e => { setSearch(e.target.value); setPage(1) }}
                  placeholder="Search by topic..." />
              </label>
            </div>

            <p className="eco-learn-muted">{filtered.length} learning materials available</p>
            <div className="eco-learn-list">
              {visible.map(item => (
                <article className="eco-learn-card" key={item.id}>
                  <h3>{item.title}</h3>
                  <div className="eco-learn-meta">{pillarLabel(item.category)} · {item.minutes} minute read</div>
                  <p>{item.description}</p>
                  <button className="eco-learn-primary" onClick={() => { setSelected(item); setMessage('') }}>
                    Read lesson
                  </button>
                </article>
              ))}
            </div>
            {!visible.length && <p>No learning materials match your search.</p>}
            {filtered.length > 0 && (
              <div className="eco-learn-pagination">
                <button disabled={page <= 1} onClick={() => setPage(p => p - 1)}>← Previous</button>
                <span>Page {page} of {pageCount} · Showing {(page - 1) * 10 + 1}–{Math.min(page * 10, filtered.length)} of {filtered.length}</span>
                <button disabled={page >= pageCount} onClick={() => setPage(p => p + 1)}>Next →</button>
              </div>
            )}
          </section>
        )
      )}

      {tab === 'quiz' && (
        <section className="eco-learn-resources">
          <h3>🧠 NGIH Knowledge Challenge</h3>
          <p>Test your knowledge across all four NGIH pillars.</p>
          <p><strong>{exploreQuizQuestions.length} questions · 1 point for each correct answer</strong></p>
          {userId && (
            <label className="eco-learn-group">
              Where should this activity count?
              <select value={groupId} disabled={quizSubmitted}
                onChange={e => setGroupId(e.target.value)}>
                <option value="">{name} (Individual)</option>
                {groups.map(group => (
                  <option key={group.id} value={group.id}>
                    {group.group_name || group.name || group.title || 'Community Group'}
                  </option>
                ))}
              </select>
            </label>
          )}
          {exploreQuizQuestions.map((question, index) => (
            <article className="eco-learn-card" key={index}>
              <h4>Question {index + 1} of {exploreQuizQuestions.length}</h4>
              <small>{question.category} · {question.difficulty}</small>
              <p><strong>{question.question}</strong></p>
              {question.options.map((option, optionIndex) => (
                <label key={optionIndex} style={{display:'block', margin:'8px 0'}}>
                  <input type="radio" name={`knowledge-question-${index}`}
                    value={optionIndex}
                    checked={quizAnswers[index] === optionIndex}
                    disabled={quizSubmitted}
                    onChange={() => setQuizAnswers(old => ({...old, [index]: optionIndex}))}/>
                  {' '}{option}
                </label>
              ))}
              {quizSubmitted && (
                <p className={quizAnswers[index] === question.answer ? 'eco-learn-message' : 'eco-learn-muted'}>
                  {quizAnswers[index] === question.answer ? 'Correct! ' : 'Not quite. '}
                  {question.explanation}
                </p>
              )}
            </article>
          ))}
          {!quizSubmitted ? (
            <button className="eco-learn-primary" disabled={busy}
              onClick={async () => {
                if (Object.keys(quizAnswers).length !== exploreQuizQuestions.length) {
                  setMessage('Please answer all 50 questions before submitting.')
                  return
                }
                const score = exploreQuizQuestions.reduce(
                  (total, question, index) => total + (quizAnswers[index] === question.answer ? 1 : 0), 0
                )
                setQuizScore(score)
                setQuizSubmitted(true)
                setMessage('')
                if (userId) {
                  setBusy(true)
                  const { error } = await supabase.from('quiz_attempts').insert({
                    user_id: userId,
                    quiz_id: 'explore_learn_50',
                    group_id: groupId || null,
                    score,
                    total_questions: exploreQuizQuestions.length,
                    completed_at: new Date().toISOString()
                  })
                  setMessage(error
                    ? `Your result is calculated, but the attempt could not be saved: ${error.message}`
                    : 'Your Knowledge Challenge attempt has been saved.')
                  setBusy(false)
                } else {
                  setMessage('Sign in to save your result and record your points.')
                }
              }}>
              Submit my answers
            </button>
          ) : (
            <div className="eco-learn-card">
              <h3>Your results</h3>
              <h2>{quizScore} / {exploreQuizQuestions.length}</h2>
              <p>Points earned: {userId ? quizScore : 0}</p>
              <p>{quizScore === 50 ? 'Outstanding! You got every question right.'
                : quizScore >= 30 ? 'Excellent work! Keep building your knowledge.'
                : quizScore >= 20 ? 'Good work! Keep learning.'
                : 'Keep learning. You can improve with practice.'}</p>
              <button className="eco-learn-primary" onClick={() => {
                setQuizAnswers({})
                setQuizSubmitted(false)
                setQuizScore(null)
                setMessage('')
              }}>Try the quiz again</button>
            </div>
          )}
        </section>
      )}

      {tab === 'resources' && (
        <section className="eco-learn-resources">
          <h3>🌍 Reading & Resource Library</h3>
          <p>Explore approved learning materials shared by the EcoLoop community.</p>

          {resources.length ? resources.map(resource => (
            <article className="eco-learn-card" key={resource.id}>
              <h3>📖 {resource.title}</h3>
              <div className="eco-learn-meta">{resource.category || 'General'}</div>
              <p>{resource.description}</p>
              {resource.file_path && userId && (
                <button onClick={() => downloadResource(resource)}>⬇️ Download PDF</button>
              )}
              {resource.file_path && !userId && <p>Please sign in to download this resource.</p>}
              {resource.resource_url && <p><a href={resource.resource_url} target="_blank" rel="noreferrer">🔗 Open online resource</a></p>}
              {resource.licence && <small>Licence: {resource.licence}</small>}
            </article>
          )) : <p className="eco-learn-muted">The approved resource library is currently growing.</p>}

          <div className="eco-learn-submit">
            <h3>📤 Contribute a learning resource</h3>
            <p>Share a useful resource with the EcoLoop community. Submissions require coordinator approval.</p>
            {userId ? (
              <form onSubmit={submitResource}>
                <label>Resource title<input value={resourceTitle} onChange={e => setResourceTitle(e.target.value)} required /></label>
                <label>What will people learn?<textarea value={resourceDescription} onChange={e => setResourceDescription(e.target.value)} required /></label>
                <label>Learning category
                  <select value={resourceCategory} onChange={e => setResourceCategory(e.target.value)}>
                    {pillars.map(item => <option key={item}>{item}</option>)}
                  </select>
                </label>
                <label>Copyright / licence information<input value={licence} onChange={e => setLicence(e.target.value)} required /></label>
                <label>Resource link (optional)<input type="url" value={resourceUrl} onChange={e => setResourceUrl(e.target.value)} placeholder="https://" /></label>
                <label>Upload a PDF (optional)<input type="file" accept="application/pdf,.pdf" onChange={e => setResourceFile(e.target.files?.[0] || null)} /></label>
                <button className="eco-learn-primary" disabled={busy}>Submit for coordinator approval</button>
              </form>
            ) : <p>Please sign in before submitting a resource.</p>}
          </div>

          {coordinator && (
            <div className="eco-learn-approval">
              <h3>🛡️ Resource Approval Centre</h3>
              {!pending.length && <p>There are no resources waiting for approval.</p>}
              {pending.map(resource => (
                <article className="eco-learn-card" key={resource.id}>
                  <h3>{resource.title}</h3>
                  <p>{resource.description}</p>
                  <small>{pillarLabel(resource.category)} · Licence: {resource.licence}</small>
                  {resource.resource_url && <p><a href={resource.resource_url} target="_blank" rel="noreferrer">Review resource</a></p>}
                  {resource.file_path && <button onClick={() => downloadResource(resource)}>Download submitted PDF for review</button>}
                  <div className="eco-learn-review-actions">
                    <button className="eco-learn-primary" disabled={busy} onClick={() => reviewResource(resource, 'approved')}>Approve</button>
                    <button disabled={busy} onClick={() => reviewResource(resource, 'rejected')}>Reject</button>
                  </div>
                </article>
              ))}
            </div>
          )}
        </section>
      )}

      <footer className="eco-learn-footer">
        <strong>Explore & Learn | EcoLoop</strong>
        <small>Powered by Next Gen Impact Hub (NGIH)</small>
      </footer>
    </main>
  )
}
