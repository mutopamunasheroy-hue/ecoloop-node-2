import { useEffect, useState } from 'react'
import { supabase } from '../lib/supabase'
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

function HomeAdvertisement({ user, navigateTo }) {
  const [advertisement, setAdvertisement] = useState(null)
  const [dismissed, setDismissed] = useState(() => {
    try {
      return JSON.parse(sessionStorage.getItem('ecoloop_dismissed_home_ads') || '[]')
    } catch {
      return []
    }
  })
  const [fallbackDismissed, setFallbackDismissed] = useState(false)
  const [reason, setReason] = useState('inappropriate')
  const [reportMessage, setReportMessage] = useState('')
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    let active = true

    async function loadAdvertisement() {
      setLoading(true)
      try {
        const now = new Date().toISOString()
        const { data, error } = await supabase
          .from('advertisements')
          .select('*')
          .eq('approval_status', 'approved')
          .eq('status', 'active')
          .contains('placements', ['home'])
          .lte('starts_at', now)

        if (error) throw error

        const eligible = (data || [])
          .filter(ad => !dismissed.includes(String(ad.id)))
          .filter(ad => ad.starts_at && new Date(ad.starts_at) <= new Date())
          .sort((a, b) => String(a.id).localeCompare(String(b.id)))

        if (active) setAdvertisement(eligible[0] || null)
      } catch (error) {
        console.error('Home advertisement could not be loaded:', error)
        if (active) setAdvertisement(null)
      } finally {
        if (active) setLoading(false)
      }
    }

    loadAdvertisement()
    return () => { active = false }
  }, [dismissed])

  useEffect(() => {
    if (!advertisement || !user?.id) return
    const key = `ecoloop_home_impression_${user.id}_${advertisement.id}`
    if (sessionStorage.getItem(key)) return

    supabase.from('advertisement_impressions').insert({
      advertisement_id: advertisement.id,
      user_id: String(user.id),
      placement: 'home',
      created_at: new Date().toISOString(),
    }).then(({ error }) => {
      if (!error) sessionStorage.setItem(key, '1')
      else console.error('Advertisement impression was not recorded:', error)
    })
  }, [advertisement, user?.id])

  function dismissAdvertisement() {
    const next = [...dismissed, String(advertisement.id)]
    setDismissed(next)
    sessionStorage.setItem('ecoloop_dismissed_home_ads', JSON.stringify(next))
    setAdvertisement(null)
  }

  async function reportAdvertisement() {
    if (!user?.id) {
      setReportMessage('Sign in to report this advertisement.')
      return
    }

    setReportMessage('')
    const { data: existing, error: existingError } = await supabase
      .from('advertisement_reports')
      .select('id')
      .eq('advertisement_id', advertisement.id)
      .eq('user_id', String(user.id))
      .limit(1)

    if (existingError) {
      setReportMessage('Your report could not be submitted. Please try again later.')
      return
    }
    if (existing?.length) {
      setReportMessage('You have already reported this advertisement.')
      return
    }

    const { error } = await supabase.from('advertisement_reports').insert({
      advertisement_id: advertisement.id,
      user_id: String(user.id),
      reason,
      status: 'pending',
      created_at: new Date().toISOString(),
      updated_at: new Date().toISOString(),
    })

    if (error) {
      setReportMessage('Your report could not be submitted. Please try again later.')
      return
    }

    const { count, error: countError } = await supabase
      .from('advertisement_reports')
      .select('id', { count: 'exact', head: true })
      .eq('advertisement_id', advertisement.id)

    if (!countError && count >= 5) {
      await supabase.from('advertisements').update({
        status: 'paused',
        pause_reason: 'report_threshold_reached',
        updated_at: new Date().toISOString(),
      }).eq('id', advertisement.id)
    }

    setReportMessage('Thank you. Your report has been submitted for review.')
  }

  async function visitAdvertiser() {
    if (!advertisement?.destination_url) return

    if (user?.id) {
      const { error } = await supabase.from('advertisement_clicks').insert({
        advertisement_id: advertisement.id,
        user_id: String(user.id),
        placement: 'home',
        created_at: new Date().toISOString(),
      })
      if (error) console.error('Advertisement click was not recorded:', error)
    }

    window.open(advertisement.destination_url, '_blank', 'noopener,noreferrer')
  }

  if (loading) return <div className="eco-home-ad-loading">Loading featured content…</div>

  if (!advertisement) {
    if (fallbackDismissed) return null
    return (
      <section className="eco-home-ad eco-home-ad-fallback">
        <span className="eco-ad-label">📢 ADVERTISE WITH ECOLOOP</span>
        <h2>Have something worth sharing?</h2>
        <p>Promote your business, music, creative work, product, event or campaign through EcoLoop.</p>
        <div className="eco-ad-controls">
          <button onClick={() => navigateTo('EcoLoop Assistant')}>Ask EcoLoop Assistant →</button>
          <button className="eco-ad-secondary" onClick={() => setFallbackDismissed(true)}>✕ Dismiss</button>
        </div>
      </section>
    )
  }

  const label = String(advertisement.label || advertisement.promotion_label || 'ADVERTISEMENT').toUpperCase()
  const headline = advertisement.headline || advertisement.title || 'Featured EcoLoop Promotion'
  const description = advertisement.description || advertisement.message || ''
  const format = String(advertisement.format || advertisement.creative_format || 'image').toLowerCase()

  return (
    <section className="eco-home-ad">
      <span className="eco-ad-label">📢 {label}</span>
      <h2>{headline}</h2>
      {description && <p>{description}</p>}
      {advertisement.media_url && (
        <div className="eco-ad-media">
          {format === 'video'
            ? <video src={advertisement.media_url} controls playsInline />
            : <img src={advertisement.media_url} alt={headline} />}
        </div>
      )}
      {advertisement.destination_url && (
        <button className="eco-ad-visit" onClick={visitAdvertiser}>Visit Advertiser →</button>
      )}
      <div className="eco-ad-controls">
        <button className="eco-ad-secondary" onClick={dismissAdvertisement}>✕ Dismiss</button>
        {user?.id && (
          <div className="eco-ad-report">
            <select aria-label="Advertisement report reason" value={reason} onChange={event => setReason(event.target.value)}>
              {REPORT_REASONS.map(([labelText, value]) => <option value={value} key={value}>{labelText}</option>)}
            </select>
            <button className="eco-ad-secondary" onClick={reportAdvertisement}>Report Advertisement</button>
          </div>
        )}
      </div>
      {reportMessage && <p className="eco-ad-report-message" role="status">{reportMessage}</p>}
    </section>
  )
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

export default function HomeDashboard({ user, navigateTo }) {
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
        <HomeAdvertisement user={null} navigateTo={navigateTo} />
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
      <HomeAdvertisement user={user} navigateTo={navigateTo} />
      <CommunityLeaderboard navigateTo={navigateTo} />

      <section className="eco-home-welcome">
        <span>YOUR ECOLOOP JOURNEY</span>
        <h2>Welcome back, {displayName}!</h2>
        <p>Your environmental journey, all in one place.</p>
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
