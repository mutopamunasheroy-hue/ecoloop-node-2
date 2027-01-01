import { useState } from 'react'
import { supabase } from '../lib/supabase'
import questionBank from '../data/originalQuizQuestions.json'

const pillars = [
  'Climate Action & Environment',
  'Governance & Civic Education',
  'Business & Entrepreneurship',
  'Technology, Innovation, Media & Arts'
]

export default function OriginalQuizBank({ user }) {
  const [busy, setBusy] = useState(false)
  const [message, setMessage] = useState('')
  const [selected, setSelected] = useState('All')

  const role = String(
    user?.role || user?.user_metadata?.role ||
    user?.app_metadata?.role || ''
  ).toLowerCase()

  const isAdmin = role === 'super_admin'
  const visible = selected === 'All'
    ? questionBank
    : questionBank.filter(q => q.category === selected)

  function downloadBank() {
    const blob = new Blob(
      [JSON.stringify(questionBank, null, 2)],
      { type: 'application/json' }
    )
    const url = URL.createObjectURL(blob)
    const link = document.createElement('a')
    link.href = url
    link.download = 'NGIH-Original-Quiz-Bank.json'
    link.click()
    URL.revokeObjectURL(url)
  }

  function downloadBank() {
    const blob = new Blob(
      [JSON.stringify(questionBank, null, 2)],
      { type: 'application/json' }
    )
    const url = URL.createObjectURL(blob)
    const link = document.createElement('a')
    link.href = url
    link.download = 'NGIH-Original-Quiz-Bank.json'
    document.body.appendChild(link)
    link.click()
    link.remove()
    URL.revokeObjectURL(url)
  }

  async function importBank() {
    if (!isAdmin) return

    setBusy(true)
    setMessage('')
    let imported = 0
    let skipped = 0

    try {
      for (const pillar of pillars) {
        const bank = questionBank.filter(q => q.category === pillar)
        if (!bank.length) continue

        const title = `NGIH Original 50 — ${pillar}`

        const { data: existing, error: checkError } = await supabase
          .from('quizzes')
          .select('id')
          .eq('title', title)
          .maybeSingle()

        if (checkError) throw checkError
        if (existing) {
          skipped++
          continue
        }

        const { data: quiz, error: quizError } = await supabase
          .from('quizzes')
          .insert({
            title,
            description: `Original NGIH quiz collection covering ${pillar}. Includes ${bank.length} questions.`,
            category: pillar,
            difficulty: 'Mixed',
            is_active: true
          })
          .select('id')
          .single()

        if (quizError) throw quizError

        const rows = bank.map((q, i) => ({
          id: crypto.randomUUID(),
          quiz_id: quiz.id,
          question_text: q.question,
          option_a: q.options[0],
          option_b: q.options[1],
          option_c: q.options[2],
          option_d: q.options[3],
          question_order: i + 1,
          points: 1
        }))

        const { data: inserted, error: questionError } = await supabase
          .from('quiz_questions')
          .insert(rows)
          .select('id')

        if (questionError) throw questionError

        const answers = bank.map((q, i) => ({
          question_id: inserted[i].id,
          correct_option: ['A', 'B', 'C', 'D'][q.answer],
          explanation: q.explanation
        }))

        const { error: answerError } = await supabase
          .from('quiz_answer_keys')
          .insert(answers)

        if (answerError) throw answerError

        imported += bank.length
      }

      setMessage(
        `Imported ${imported} questions. Skipped ${skipped} existing collections.`
      )
    } catch (error) {
      setMessage(`Import failed: ${error.message}`)
    } finally {
      setBusy(false)
    }
  }

  return (
    <section className="original-quiz-bank">
      <details>
        <summary>📚 Original NGIH Quiz Bank</summary>

        <p>
          Access the original NGIH question collection.
          All EcoLoop members can view and download these questions.
        </p>

        <h3>{questionBank.length} Original Questions</h3>

        <button type="button" onClick={downloadBank}>
          Download Original Question Bank
        </button>

        <div className="quiz-bank-filters">
          <label htmlFor="original-bank-pillar">Filter by pillar</label>
          <select
            id="original-bank-pillar"
            value={selected}
            onChange={e => setSelected(e.target.value)}
          >
            <option value="All">All pillars</option>
            {pillars.map(p => (
              <option key={p} value={p}>{p}</option>
            ))}
          </select>
        </div>

        {pillars.filter(p =>
          selected === 'All' || selected === p
        ).map(pillar => {
          const questions = visible.filter(q => q.category === pillar)
          if (!questions.length) return null

          return (
            <div key={pillar}>
              <h3>{pillar} ({questions.length})</h3>
              {questions.map((q, i) => (
                <details key={`${pillar}-${i}`}>
                  <summary>{i + 1}. {q.question}</summary>
                  <ol type="A">
                    {q.options.map((option, index) => (
                      <li key={index}>{option}</li>
                    ))}
                  </ol>
                  <p><strong>Correct answer:</strong> {q.options[q.answer]}</p>
                  <p><strong>Explanation:</strong> {q.explanation}</p>
                </details>
              ))}
            </div>
          )
        })}

        {isAdmin && (
          <div>
            <h3>Administration</h3>
            <p>Import the original questions into the EcoLoop quiz database.</p>
            <button
              type="button"
              disabled={busy}
              onClick={importBank}
            >
              {busy ? 'Importing...' : 'Import Original 50 Quizzes'}
            </button>
          </div>
        )}

        {message && <p role="status">{message}</p>}
      </details>
    </section>
  )
}
