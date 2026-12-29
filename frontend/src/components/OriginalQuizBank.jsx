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
  const role = String(user?.role || user?.user_metadata?.role ||
    user?.app_metadata?.role || '').toLowerCase()

  if (role !== 'super_admin') return null

  async function importBank() {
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
          .from('quizzes').select('id').eq('title', title).maybeSingle()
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
          .select('id').single()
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
          .from('quiz_questions').insert(rows).select('id')
        if (questionError) throw questionError

        const answers = bank.map((q, i) => ({
          question_id: inserted[i].id,
          correct_option: ['A', 'B', 'C', 'D'][q.answer],
          explanation: q.explanation
        }))

        const { error: answerError } = await supabase
          .from('quiz_answer_keys').insert(answers)
        if (answerError) throw answerError

        imported += bank.length
      }

      setMessage(`Imported ${imported} questions. Skipped ${skipped} existing collections.`)
    } catch (error) {
      setMessage(`Import failed: ${error.message}`)
    } finally {
      setBusy(false)
    }
  }

  return (
    <details>
      <summary>⚙️ Original NGIH Quiz Bank</summary>
      <p>Load the original {questionBank.length} questions into the four NGIH pillar collections.</p>
      <button type="button" disabled={busy} onClick={importBank}>
        {busy ? 'Importing...' : 'Import Original 50 Quizzes'}
      </button>
      {message && <p role="status">{message}</p>}
    </details>
  )
}
