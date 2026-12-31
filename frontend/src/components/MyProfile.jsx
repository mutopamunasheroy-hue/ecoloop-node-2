import { useEffect, useState } from 'react'
import { supabase } from '../lib/supabase'
import './MyProfile.css'

const BUCKET = 'community-media'
const fields = {
  display_name: 'Display name',
  username: 'Username',
  bio: 'Bio',
  location: 'Current location',
  country_of_origin: 'Country of origin',
  interests: 'Interests',
  instagram_handle: 'Instagram username',
  facebook_handle: 'Facebook profile',
  tiktok_handle: 'TikTok username',
  linkedin_handle: 'LinkedIn profile'
}
const blank = Object.fromEntries(Object.keys(fields).map(k => [k, '']))

function socialUrl(field, value) {
  const raw = String(value || '').trim()
  if (!raw) return ''
  if (/^https?:\/\//i.test(raw)) return raw
  if (/^(www\.|instagram\.com\/|tiktok\.com\/|facebook\.com\/|linkedin\.com\/)/i.test(raw)) {
    return `https://${raw.replace(/^\/+/, '')}`
  }

  const handle = raw.replace(/^@/, '').replace(/^\/+|\/+$/g, '')
  if (field === 'instagram_handle') return `https://www.instagram.com/${handle}/`
  if (field === 'tiktok_handle') return `https://www.tiktok.com/@${handle}`
  if (field === 'facebook_handle') return `https://www.facebook.com/${handle}`
  if (field === 'linkedin_handle') {
    return `https://www.linkedin.com/${handle.startsWith('in/') ? handle : `in/${handle}`}`
  }
  return ''
}

export default function MyProfile({ user, onSignOut }) {
  const uid = user?.id
  const [tab, setTab] = useState('My Profile')
  const [profile, setProfile] = useState({})
  const [form, setForm] = useState(blank)
  const [avatar, setAvatar] = useState('')
  const [avatarOpen, setAvatarOpen] = useState(false)
  const [photo, setPhoto] = useState(null)
  const [preview, setPreview] = useState('')
  const [busy, setBusy] = useState(false)
  const [notice, setNotice] = useState('')
  const [error, setError] = useState('')

  async function load() {
    const { data, error: e } = await supabase
      .from('member_profiles').select('*').eq('user_id', uid).maybeSingle()
    if (e) throw e
    const p = data || {}
    setProfile(p)
    setForm(Object.fromEntries(Object.keys(fields).map(k => [k, p[k] || ''])))

    if (!p.avatar_url) {
      setAvatar('')
    } else if (p.avatar_url.startsWith('http')) {
      setAvatar(p.avatar_url)
    } else {
      const { data: publicData } = supabase.storage
        .from(BUCKET).getPublicUrl(p.avatar_url)
      setAvatar(publicData?.publicUrl || '')
    }
  }

  useEffect(() => {
    if (uid) load().catch(e => setError(e.message))
  }, [uid])

  useEffect(() => {
    if (!photo) {
      setPreview('')
      return
    }
    const url = URL.createObjectURL(photo)
    setPreview(url)
    return () => URL.revokeObjectURL(url)
  }, [photo])

  function update(key, value) {
    setForm(current => ({ ...current, [key]: value }))
  }

  async function save(e) {
    e.preventDefault()
    setBusy(true)
    setError('')
    setNotice('')

    try {
      const display_name = form.display_name.trim()
      const username = form.username.trim().toLowerCase().replace(/^@/, '')

      if (!display_name) throw new Error('Please enter your display name.')
      if (username.length < 3 || username.length > 25 ||
          !/^[a-z0-9_.]+$/.test(username)) {
        throw new Error('Username must contain 3–25 characters and use lowercase letters, numbers, underscores or full stops.')
      }

      const { data: matches, error: checkError } = await supabase
        .from('member_profiles').select('user_id').eq('username', username)
      if (checkError) throw checkError
      if ((matches || []).some(x => String(x.user_id) !== String(uid))) {
        throw new Error('That username is already taken.')
      }

      let avatar_url = profile.avatar_url || null
      let permanentAvatar = avatar

      if (photo) {
        const ext = photo.name.split('.').pop().toLowerCase()
        if (!['jpg', 'jpeg', 'png', 'webp'].includes(ext)) {
          throw new Error('Choose a JPG, JPEG, PNG or WEBP image.')
        }
        if (photo.size > 5 * 1024 * 1024) {
          throw new Error('Choose an image smaller than 5 MB.')
        }

        const requestedPath = `profiles/${uid}/${crypto.randomUUID()}.${ext}`
        const { data: uploaded, error: uploadError } = await supabase.storage
          .from(BUCKET).upload(requestedPath, photo, {
            contentType: photo.type || 'application/octet-stream',
            upsert: false
          })
        if (uploadError) throw uploadError

        if (!uploaded?.path) {
          throw new Error('Supabase uploaded the picture but did not return its stored file path.')
        }

        avatar_url = uploaded.path

        const { data: publicData } = supabase.storage
          .from(BUCKET).getPublicUrl(uploaded.path)

        if (!publicData?.publicUrl) {
          throw new Error('Picture uploaded, but Supabase did not return its public URL.')
        }

        permanentAvatar = publicData.publicUrl
      }

      const { error: saveError } = await supabase
        .from('member_profiles')
        .upsert({
          ...form,
          display_name,
          username,
          user_id: String(uid),
          avatar_url,
          updated_at: new Date().toISOString()
        }, { onConflict: 'user_id' })

      if (saveError) throw saveError

      setProfile(current => ({
        ...current,
        ...form,
        display_name,
        username,
        user_id: String(uid),
        avatar_url
      }))
      setAvatar(permanentAvatar || '')
      setPhoto(null)
      setTab('My Profile')
      setNotice('Your profile and picture have been saved successfully!')
    } catch (e) {
      setError(e.message || 'Could not save your profile.')
    } finally {
      setBusy(false)
    }
  }

  if (!uid) return <div className="my-profile-page">Please log in to view your profile.</div>

  const name = profile.display_name ||
    user?.user_metadata?.full_name || 'EcoLoop Member'
  const shownAvatar = preview || avatar
  const socials = [
    ['Instagram', 'instagram_handle'],
    ['Facebook', 'facebook_handle'],
    ['TikTok', 'tiktok_handle'],
    ['LinkedIn', 'linkedin_handle']
  ]

  return (
    <div className="my-profile-page">
      <header>
        <h2>My EcoLoop Profile</h2>
        <p>Manage your identity and connections in EcoLoop Node.</p>
      </header>

      {notice && <p className="mp-success">{notice}</p>}
      {error && <p className="mp-error">{error}</p>}

      <nav className="mp-tabs">
        <button className={tab === 'My Profile' ? 'active' : ''}
          onClick={() => setTab('My Profile')}>My Profile</button>
        <button className={tab === 'Edit Profile' ? 'active' : ''}
          onClick={() => setTab('Edit Profile')}>Edit Profile</button>
      </nav>

      {tab === 'My Profile' ? (
        <section className="mp-card">
          {avatar
            ? <img
                className="mp-avatar mp-clickable-avatar"
                src={avatar}
                alt="Your profile picture"
                role="button"
                tabIndex={0}
                title="Tap to view full picture"
                onClick={() => setAvatarOpen(true)}
                onKeyDown={e => {
                  if (e.key === 'Enter' || e.key === ' ') {
                    e.preventDefault()
                    setAvatarOpen(true)
                  }
                }}
              />
            : <div className="mp-avatar mp-initials">
                {name.split(/\s+/).slice(0, 2).map(x => x[0]).join('').toUpperCase() || '👤'}
              </div>}
          <h2>{name}</h2>
          {profile.username && <strong className="mp-username">@{profile.username}</strong>}
          {profile.location && <p>📍 {profile.location}</p>}
          {profile.country_of_origin && <p>🌍 From {profile.country_of_origin}</p>}

          <div className="mp-detail">
            <h3>About</h3>
            <p>{profile.bio || 'Tell the community a little about yourself.'}</p>
          </div>
          <div className="mp-detail">
            <h3>Interests</h3>
            <p>{profile.interests || 'No interests added yet.'}</p>
          </div>
          <div className="mp-detail">
            <h3>Social links</h3>
            {socials.some(([, key]) => profile[key])
              ? socials.filter(([, key]) => profile[key]).map(([label, key]) =>
                  <p key={key}>
                    <b>{label}:</b>{' '}
                    <a className="mp-social-link"
                      href={socialUrl(key, profile[key])}
                      target="_blank"
                      rel="noopener noreferrer">
                      {profile[key]}
                    </a>
                  </p>)
              : <p>No social links added.</p>}
          </div>
          <button className="mp-save" onClick={() => setTab('Edit Profile')}>
            Edit your profile
          </button>

          <div className="mp-detail">
            <h3>Account session</h3>
            <p>Sign out of EcoLoop on this device. Your account, profile, points and activity records will remain safe and unchanged.</p>
            <button
              type="button"
              className="mp-save"
              onClick={async () => {
                setError('')
                try {
                  await onSignOut?.()
                } catch (e) {
                  setError(e.message || 'Could not sign out. Please try again.')
                }
              }}
            >
              Log Out
            </button>
          </div>
        </section>
      ) : (
        <form className="mp-card" onSubmit={save}>
          <h3>Edit your profile</h3>
          <p>Your public identity in the EcoLoop community.</p>

          {shownAvatar
            ? <img className="mp-avatar mp-edit-avatar" src={shownAvatar} alt="Profile picture preview" />
            : <div className="mp-avatar mp-initials mp-edit-avatar">👤</div>}

          <label className="mp-field">
            Profile picture
            <input type="file" accept="image/jpeg,image/png,image/webp"
              onChange={e => setPhoto(e.target.files?.[0] || null)} />
          </label>

          {Object.entries(fields).map(([key, label]) => (
            <label className="mp-field" key={key}>
              {label}
              {key === 'bio'
                ? <textarea rows="4" maxLength={300} value={form[key]}
                    onChange={e => update(key, e.target.value)} />
                : <input value={form[key]}
                    onChange={e => update(key, e.target.value)} />}
            </label>
          ))}

          <button className="mp-save" disabled={busy}>
            {busy ? 'Saving...' : 'Save Profile'}
          </button>
        </form>
      )}

      {avatarOpen && avatar && (
        <div className="mp-image-viewer" onClick={() => setAvatarOpen(false)}>
          <button
            type="button"
            className="mp-image-close"
            aria-label="Close picture"
            onClick={() => setAvatarOpen(false)}
          >
            ×
          </button>
          <img
            src={avatar}
            alt="Full-size profile picture"
            onClick={e => e.stopPropagation()}
          />
          <p>Tap outside the picture to close</p>
        </div>
      )}
    </div>
  )
}
