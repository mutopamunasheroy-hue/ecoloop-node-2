import { useEffect, useState } from 'react'
import { supabase } from '../lib/supabase'
import './AdSlot.css'

const REPORT_REASONS = [
  ['Inappropriate content', 'inappropriate'],
  ['Misleading information', 'misleading'],
  ['Broken destination', 'broken_destination'],
  ['Copyright concern', 'copyright_concern'],
  ['Spam', 'spam'],
  ['Other', 'other'],
]

function readSession(key) {
  try {
    return JSON.parse(sessionStorage.getItem(key) || '[]')
  } catch {
    return []
  }
}

function stableHash(value) {
  let hash = 0
  for (let i = 0; i < value.length; i += 1) {
    hash = ((hash << 5) - hash) + value.charCodeAt(i)
    hash |= 0
  }
  return Math.abs(hash)
}

export default function AdSlot({
  placement,
  user,
  onNavigate,
  showFallback = false,
}) {
  const userKey = String(user?.id || 'public')
  const dismissedKey = `ecoloop_ads_dismissed_${userKey}_${placement}`
  const fallbackKey = `ecoloop_ad_fallback_dismissed_${userKey}`

  const [dismissed, setDismissed] = useState(() => readSession(dismissedKey))
  const [seen, setSeen] = useState([])
  const [advertisement, setAdvertisement] = useState(null)
  const [fallbackDismissed, setFallbackDismissed] = useState(
    () => sessionStorage.getItem(fallbackKey) === '1'
  )
  const [reason, setReason] = useState('inappropriate')
  const [message, setMessage] = useState('')
  const [skipAvailable, setSkipAvailable] = useState(false)
  const [refresh, setRefresh] = useState(0)

  useEffect(() => {
    let active = true

    async function loadAdvertisement() {
      try {
        const now = new Date().toISOString()

        const { data, error } = await supabase
          .from('advertisements')
          .select('*')
          .eq('approval_status', 'approved')
          .eq('status', 'active')
          .contains('placements', [placement])
          .lte('starts_at', now)

        if (error) throw error

        const excluded = new Set([
          ...dismissed.map(String),
          ...seen.map(String),
        ])

        const eligible = (data || [])
          .filter(ad => ad.id && !excluded.has(String(ad.id)))
          .filter(ad => !ad.starts_at || new Date(ad.starts_at) <= new Date())
          .filter(ad => {
            const format = String(ad.format || ad.creative_format || 'image').toLowerCase()
            return Boolean(ad.media_url) && ['image', 'video'].includes(format)
          })

        const seed = [
          userKey,
          placement,
          new Date().toISOString().slice(0, 10),
          [...excluded].sort().join(','),
        ].join(':')

        const selected = eligible.length
          ? eligible[stableHash(seed) % eligible.length]
          : null

        if (active) setAdvertisement(selected)
      } catch (error) {
        console.error(`EcoLoop ${placement} advertisement failed to load:`, error)
        if (active) setAdvertisement(null)
      }
    }

    loadAdvertisement()
    return () => { active = false }
  }, [placement, userKey, dismissed, seen, refresh])

  useEffect(() => {
    if (!advertisement || !user?.id) return

    const key = `ecoloop_ad_impression_${user.id}_${placement}_${advertisement.id}`
    if (sessionStorage.getItem(key)) return

    supabase
      .from('advertisement_impressions')
      .insert({
        advertisement_id: advertisement.id,
        user_id: String(user.id),
        placement,
        created_at: new Date().toISOString(),
      })
      .then(({ error }) => {
        if (!error) sessionStorage.setItem(key, '1')
        else console.error('Advertisement impression failed:', error)
      })
  }, [advertisement, placement, user?.id])

  useEffect(() => {
    if (!advertisement) return
    const format = String(advertisement.format || advertisement.creative_format || 'image').toLowerCase()

    if (format !== 'image') return

    const timer = setTimeout(() => {
      setSeen(current => [...current, String(advertisement.id)])
      setAdvertisement(null)
      setRefresh(value => value + 1)
    }, 5000)

    return () => clearTimeout(timer)
  }, [advertisement])

  function dismissAdvertisement() {
    if (!advertisement) return

    const next = [...dismissed, String(advertisement.id)]
    setDismissed(next)
    sessionStorage.setItem(dismissedKey, JSON.stringify(next))
    setAdvertisement(null)
    setRefresh(value => value + 1)
  }

  function finishVideo() {
    if (!advertisement) return
    setSeen(current => [...current, String(advertisement.id)])
    setAdvertisement(null)
    setRefresh(value => value + 1)
  }

  function visitAdvertiser() {
    if (!advertisement?.destination_url) return

    const destination = advertisement.destination_url
    window.open(destination, '_blank', 'noopener,noreferrer')

    if (user?.id) {
      supabase.from('advertisement_clicks').insert({
        advertisement_id: advertisement.id,
        user_id: String(user.id),
        placement,
        created_at: new Date().toISOString(),
      }).then(({ error }) => {
        if (error) console.error('Advertisement click failed:', error)
      })
    }
  }

  async function reportAdvertisement() {
    if (!user?.id) {
      setMessage('Sign in to report this advertisement.')
      return
    }

    setMessage('')

    const { data: existing, error: lookupError } = await supabase
      .from('advertisement_reports')
      .select('id')
      .eq('advertisement_id', advertisement.id)
      .eq('user_id', String(user.id))
      .limit(1)

    if (lookupError) {
      setMessage('Your report could not be checked. Please try again.')
      return
    }

    if (existing?.length) {
      setMessage('You have already reported this advertisement.')
      return
    }

    const { error } = await supabase
      .from('advertisement_reports')
      .insert({
        advertisement_id: advertisement.id,
        user_id: String(user.id),
        reason,
        status: 'pending',
        created_at: new Date().toISOString(),
        updated_at: new Date().toISOString(),
      })

    if (error) {
      setMessage('Your report could not be submitted. Please try again.')
      return
    }

    const { count, error: countError } = await supabase
      .from('advertisement_reports')
      .select('id', { count: 'exact', head: true })
      .eq('advertisement_id', advertisement.id)

    if (!countError && count >= 5) {
      await supabase
        .from('advertisements')
        .update({
          status: 'paused',
          pause_reason: 'report_threshold_reached',
          updated_at: new Date().toISOString(),
        })
        .eq('id', advertisement.id)
    }

    setMessage('Thank you. Your report has been submitted.')
  }

  if (!advertisement) {
    if (placement !== 'home' || !showFallback || fallbackDismissed) {
      return null
    }

    return (
      <section className="eco-ad-slot eco-ad-fallback">
        <span className="eco-ad-slot-label">📢 ADVERTISE WITH ECOLOOP</span>
        <h2>Have something worth sharing?</h2>
        <p>
          Promote your business, creative work, product, event or campaign
          through EcoLoop.
        </p>
        <div className="eco-ad-slot-controls">
          <button onClick={() => onNavigate?.('EcoLoop Assistant')}>
            Ask EcoLoop Assistant →
          </button>
          <button
            className="eco-ad-muted-button"
            onClick={() => {
              sessionStorage.setItem(fallbackKey, '1')
              setFallbackDismissed(true)
            }}
          >
            Dismiss
          </button>
        </div>
      </section>
    )
  }

  const format = String(
    advertisement.format || advertisement.creative_format || 'image'
  ).toLowerCase()

  const label = String(
    advertisement.label || advertisement.promotion_label || 'ADVERTISEMENT'
  ).toUpperCase()

  const headline = advertisement.headline || advertisement.title || 'Featured EcoLoop Promotion'
  const description = advertisement.description || advertisement.message || ''

  return (
    <section className="eco-ad-slot">
      <span className="eco-ad-slot-label">📢 {label}</span>
      <h2>{headline}</h2>

      {description && <p>{description}</p>}

      {format === 'video' ? (
        <div className="eco-ad-slot-media">
          <video
            src={advertisement.media_url}
            controls
            autoPlay
            muted
            playsInline
            onTimeUpdate={event => {
              const current = event.currentTarget.currentTime
              const limit = Number(advertisement.video_duration_seconds || 30)

              if (current >= 10) setSkipAvailable(true)
              if (current >= limit) finishVideo()
            }}
            onEnded={finishVideo}
          />
        </div>
      ) : (
        <div className="eco-ad-slot-media">
          <img src={advertisement.media_url} alt={headline} />
        </div>
      )}

      {advertisement.destination_url && (
        <button className="eco-ad-visit" onClick={visitAdvertiser}>
          Visit Advertiser →
        </button>
      )}

      <div className="eco-ad-slot-controls">
        <button className="eco-ad-muted-button" onClick={dismissAdvertisement}>
          Dismiss
        </button>

        {format === 'video' && skipAvailable && (
          <button onClick={finishVideo}>Skip Advertisement →</button>
        )}

        {user?.id && (
          <div className="eco-ad-report">
            <select
              aria-label="Advertisement report reason"
              value={reason}
              onChange={event => setReason(event.target.value)}
            >
              {REPORT_REASONS.map(([labelText, value]) => (
                <option value={value} key={value}>{labelText}</option>
              ))}
            </select>
            <button className="eco-ad-muted-button" onClick={reportAdvertisement}>
              Report
            </button>
          </div>
        )}
      </div>

      {message && <p className="eco-ad-message" role="status">{message}</p>}
    </section>
  )
}
