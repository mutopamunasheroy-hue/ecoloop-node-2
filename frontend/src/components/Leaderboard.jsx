import { useEffect, useState } from 'react'
import { supabase } from '../lib/supabase'
import './Leaderboard.css'

export default function Leaderboard({ onBack }) {
  const [individuals, setIndividuals] = useState([])
  const [groups, setGroups] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    async function load() {
      setLoading(true)
      setError('')
      const [people, communities] = await Promise.all([
        supabase.from('individual_leaderboard').select('*').order('universal_rank'),
        supabase.from('group_leaderboard').select('*').order('universal_rank')
      ])
      if (people.error) setError(`Individual rankings: ${people.error.message}`)
      else setIndividuals(people.data || [])
      if (communities.error) setError(old => [old, `Group rankings: ${communities.error.message}`].filter(Boolean).join(' | '))
      else setGroups(communities.data || [])
      setLoading(false)
    }
    load()
  }, [])

  const medals = ['🥇', '🥈', '🥉']

  return (
    <div className="eco-leaderboard">
      <button className="lb-back" onClick={onBack}>← Back to Community</button>
      <header className="lb-hero">
        <h2>🏆 Community Leaderboard</h2>
        <p>Recognising individuals and communities making an impact through environmental action, learning and participation.</p>
      </header>

      {error && <p className="lb-error" role="alert">{error}</p>}
      {loading ? <p>Loading community rankings...</p> : (
        <>
          <h2 className="lb-heading">🌟 Individual Rankings</h2>
          {individuals.length ? (
            <>
              <div className="lb-top">
                {individuals.slice(0, 3).map((member, index) => (
                  <article className="lb-card" key={member.user_id || member.id || index}>
                    <div className="lb-rank">{medals[index]} Rank {member.universal_rank}</div>
                    <div className="lb-name">{member.full_name || 'EcoLoop Member'}</div>
                    <div className="lb-points">{member.total_points || 0} Universal Points</div>
                  </article>
                ))}
              </div>
              <div className="lb-table-wrap">
                <table>
                  <thead><tr><th>Rank</th><th>Member</th><th>Universal Points</th></tr></thead>
                  <tbody>
                    {individuals.map((member, index) => (
                      <tr key={member.user_id || member.id || index}>
                        <td>{member.universal_rank ?? index + 1}</td>
                        <td>{member.full_name || 'EcoLoop Member'}</td>
                        <td>{member.total_points || 0}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </>
          ) : <p className="lb-empty">Individual rankings will appear as members join EcoLoop.</p>}

          <hr className="lb-divider" />
          <h2 className="lb-heading">🤝 Community Group Rankings</h2>
          <p className="lb-caption">Groups earn points through activities recorded directly against their group accounts.</p>
          {groups.length ? (
            <div className="lb-table-wrap">
              <table>
                <thead><tr><th>Rank</th><th>Community Group</th><th>Universal Points</th></tr></thead>
                <tbody>
                  {groups.map((group, index) => (
                    <tr key={group.group_id || group.id || index}>
                      <td>{group.universal_rank ?? index + 1}</td>
                      <td>{group.group_name || 'Community Group'}</td>
                      <td>{group.total_points || 0}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ) : <p className="lb-empty">Community group rankings will appear as groups earn points.</p>}
        </>
      )}

      <hr className="lb-divider" />
      <aside className="lb-recognition">
        <h3>🌍 One community. Many ways to make an impact.</h3>
        <p>Every verified contribution, completed quiz, learning activity, environmental action and approved challenge can contribute to universal points.</p>
      </aside>
    </div>
  )
}
