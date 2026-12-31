import { useEffect, useState } from 'react'
import { supabase } from '../lib/supabase'
import AdSlot from './AdSlot'
import './HomeDashboard.css'

const REPORT_REASONS = [
  ['Inappropriate content', 'inappropriate'],
  ['Misleading information', 'misleading'],
  ['Broken destination', 'broken_destination'],
  ['Copyright concern', 'copyright_concern'],
  ['Spam', 'spam'],
  ['Other', 'other'],
]

function formatDate(value) {
  if (!value) return '—'
  const date = new Date(value)
  return Number.isNaN(date.getTime()) ? String(value) : date.toLocaleDateString()
}

function CommunityLeaderboard({ navigateTo }) {
  const [members, setMembers] = useState([])
  const [failed, setFailed] = useState(false)

  useEffect(() => {
    let active = true
    supabase
      .from('individual_leaderboard')
      .select('universal_rank, full_name, total_points')
      .order('universal_rank')
      .limit(3)
      .then(({ data, error }) => {
        if (!active) return
        if (error) setFailed(true)
        else setMembers(data || [])
      })
    return () => { active = false }
  }, [])

  return (
    <section className="eco-home-leaderboard">
      <h2>🏆 Community Leaderboard</h2>
      <p>Celebrating members making an impact across EcoLoop.</p>
      {failed ? (
        <p>Leaderboard rankings are temporarily unavailable.</p>
      ) : members.length ? (
        <div className="eco-leaderboard-grid">
          {members.map((member, index) => (
            <article key={`${member.universal_rank}-${member.full_name}`}>
              <strong>{['🥇', '🥈', '🥉'][index] || '🏅'}</strong>
              <small>RANK {member.universal_rank || index + 1}</small>
              <b>{member.full_name || 'EcoLoop Member'}</b>
              <span>{Number(member.total_points || 0).toLocaleString()} Points</span>
            </article>
          ))}
        </div>
      ) : (
        <p>Individual rankings will appear here as members earn universal points.</p>
      )}
      <button onClick={() => navigateTo('Leaderboard')}>View Full Leaderboard →</button>
    </section>
  )
}

export default function HomeDashboard({ user, navigateTo, onSignOut }) {
  const [signOutError, setSignOutError] = useState('')
  const [profile, setProfile] = useState(null)
  const [contributions, setContributions] = useState([])
  const [points, setPoints] = useState(0)
  const [contributionError, setContributionError] = useState(false)

  useEffect(() => {
    if (!user?.id) return
    let active = true

    async function loadDashboard() {
      const [profileResult, contributionsResult, pointsResult] = await Promise.all([
        supabase.from('profiles').select('full_name').eq('id', user.id).maybeSingle(),
        supabase.from('waste_contributions')
          .select('id, material_type, weight, verification_status, submitted_at, points')
          .eq('user_id', user.id)
          .order('submitted_at', { ascending: false }),
        supabase.from('point_transactions').select('points').eq('user_id', user.id),
      ])

      if (!active) return

      if (!profileResult.error) setProfile(profileResult.data || null)
      if (contributionsResult.error) setContributionError(true)
      else setContributions(contributionsResult.data || [])
      if (!pointsResult.error) {
        setPoints((pointsResult.data || []).reduce((total, item) => total + Number(item.points || 0), 0))
      }
    }

    loadDashboard()
    return () => { active = false }
  }, [user?.id])

  const displayName = profile?.full_name || user?.user_metadata?.full_name || 'EcoLoop Member'
  const verified = contributions.filter(item => item.verification_status === 'verified')
  const verifiedWeight = verified.reduce((total, item) => total + Number(item.weight || 0), 0)
  const pending = contributions.filter(item => item.verification_status === 'pending').length

  if (!user) {
    return (
      <div className="eco-home-dashboard">
      <AdSlot placement="home" user={user} onNavigate={navigateTo} />
        <CommunityLeaderboard navigateTo={navigateTo} />
        <h2 className="eco-home-section-heading">Small actions. Measurable impact.</h2>
        <p className="eco-home-subtitle">Discover what you can do with EcoLoop.</p>
        <div className="eco-guest-feature-grid">
          <article><strong>♻️</strong><h3>Record your environmental action</h3><p>Contribute recyclable waste and help build a cleaner, more sustainable community.</p></article>
          <article><strong>🌍</strong><h3>Connect with your community</h3><p>Join environmental groups, take part in challenges and learn from other members.</p></article>
          <article><strong>📊</strong><h3>Track environmental progress</h3><p>Follow verified contributions and discover how community action creates measurable impact.</p></article>
        </div>
        <h2 className="eco-home-section-heading">Get started</h2>
        <div className="eco-home-actions">
          <button onClick={() => navigateTo('Register')}>Create an Account</button>
          <button onClick={() => navigateTo('Login')}>Log In</button>
        </div>
        <h2 className="eco-home-section-heading">About EcoLoop</h2>
        <p>EcoLoop is a community-focused environmental technology platform developed under Next Gen Impact Hub (NGIH). It encourages responsible waste management, environmental learning and community participation.</p>
      </div>
    )
  }

  return (
    <div className="eco-home-dashboard">
      <AdSlot placement="home" user={user} onNavigate={navigateTo} />
      <CommunityLeaderboard navigateTo={navigateTo} />

      <section className="eco-home-welcome">
        <span>YOUR ECOLOOP JOURNEY</span>
        <h2>Welcome back, {displayName}!</h2>
        <p>Your environmental journey, all in one place.</p>
        <button
          type="button"
          className="eco-home-signout"
          onClick={async () => {
            setSignOutError('')
            try {
              await onSignOut?.()
            } catch (error) {
              setSignOutError(error?.message || 'Could not sign out. Please try again.')
            }
          }}
        >
          Log Out
        </button>
        {signOutError && <p role="alert">{signOutError}</p>}
      </section>

      <section className="eco-home-overview">
        <h2>EcoLoop Overview</h2>
        <p>A snapshot of your environmental contributions and progress.</p>
        <div className="eco-home-metrics">
          <article><span>Total Contributions</span><strong>{contributions.length}</strong></article>
          <article><span>Verified Waste</span><strong>{verifiedWeight.toFixed(1)} kg</strong></article>
          <article><span>Pending Contributions</span><strong>{pending}</strong></article>
          <article><span>Universal Points</span><strong>{points.toLocaleString()}</strong></article>
        </div>
      </section>

      <section className="eco-home-recent">
        <h2>Recent Contributions</h2>
        <p>Your latest recorded environmental contributions.</p>
        {contributionError ? (
          <p>Your contribution summary could not be loaded.</p>
        ) : contributions.length ? (
          <div className="eco-recent-table-wrap">
            <table>
              <thead><tr><th>Material</th><th>Weight (kg)</th><th>Status</th><th>Date</th></tr></thead>
              <tbody>
                {contributions.slice(0, 5).map(item => (
                  <tr key={item.id}>
                    <td>{item.material_type || 'Unknown'}</td>
                    <td>{item.weight ?? 0}</td>
                    <td>{String(item.verification_status || 'Unknown').replace(/^./, value => value.toUpperCase())}</td>
                    <td>{formatDate(item.submitted_at)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <p>You have not recorded any waste contributions yet. Your first contribution can start your EcoLoop journey.</p>
        )}
      </section>

      <h2 className="eco-home-section-heading">Quick Actions</h2>
      <div className="eco-home-actions">
        <button onClick={() => navigateTo('Record Waste')}>♻️ Record Waste</button>
        <button onClick={() => navigateTo('Environmental Impact')}>📊 View Impact</button>
        <button onClick={() => navigateTo('Leaderboard')}>🏆 Leaderboard</button>
      </div>

      <section className="eco-home-assistant">
        <h2>🤖 EcoLoop Assistant</h2>
        <p>Get help exploring EcoLoop and understanding environmental action.</p>
        <button onClick={() => navigateTo('EcoLoop Assistant')}>Open EcoLoop Assistant →</button>
      </section>

      <section className="eco-home-every-contribution">
        <span>🌱</span>
        <h2>Every contribution counts</h2>
        <p>Your verified environmental actions contribute to a wider community effort towards responsible waste management and environmental protection.</p>
      </section>
    </div>
  )
}
