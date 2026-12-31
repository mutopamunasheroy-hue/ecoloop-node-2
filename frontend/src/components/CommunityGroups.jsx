import { useEffect, useRef, useState } from 'react'
import { supabase } from '../lib/supabase'
import './CommunityGroups.css'

const BUCKET = 'community-media'

const getMediaMimeType = file => {
  const reported = String(file?.type || '').split(';')[0].trim().toLowerCase()
  if (reported) return reported

  const ext = String(file?.name || '').split('.').pop().toLowerCase()
  const types = {
    jpg: 'image/jpeg', jpeg: 'image/jpeg', png: 'image/png',
    webp: 'image/webp', gif: 'image/gif',
    webm: 'audio/webm', m4a: 'audio/mp4',
    mp3: 'audio/mpeg', wav: 'audio/wav', ogg: 'audio/ogg',
    mp4: 'video/mp4', mov: 'video/quicktime'
  }
  return types[ext] || 'application/octet-stream'
}

export default function CommunityGroups({ user }) {
  const uid = user?.id
  const [tab, setTab] = useState('EcoLoop Connect')
  const [profile, setProfile] = useState(null)
  const [profileView, setProfileView] = useState(null)
  const [avatarFile, setAvatarFile] = useState(null)
  const [profileForm, setProfileForm] = useState({display_name:'',bio:'',location:'',interests:''})
  const [hideTarget, setHideTarget] = useState(null)
  const [search, setSearch] = useState('')
  const [members, setMembers] = useState([])
  const [chats, setChats] = useState([])
  const [chat, setChat] = useState(null)
  const [messages, setMessages] = useState([])
  const [messageAction, setMessageAction] = useState(null)
  const [message, setMessage] = useState('')
  const [attachment, setAttachment] = useState(null)
  const [recording, setRecording] = useState(false)
  const recorderRef = useRef(null)
  const streamRef = useRef(null)
  const [stories, setStories] = useState([])
  const [storyFile, setStoryFile] = useState(null)
  const [storyCaption, setStoryCaption] = useState('')
  const [storyUser, setStoryUser] = useState(null)
  const [notice, setNotice] = useState('')
  const [busy, setBusy] = useState(false)

  const name = p => p?.username ? `@${p.username}` : p?.display_name || 'Community member'

  async function getProfile(id) {
    const { data } = await supabase.from('member_profiles').select('*').eq('user_id', id).maybeSingle()
    return data
  }

  async function mediaUrl(path) {
  if (!path) return ''
  if (path.startsWith('http')) return path

  try {
    const { data, error } = await supabase.storage
      .from(BUCKET)
      .createSignedUrl(path, 3600)

    if (error || !data?.signedUrl) {
      console.warn('Message attachment unavailable:', path, error?.message || '')
      return ''
    }

    return data.signedUrl
  } catch (error) {
    console.warn('Message attachment unavailable:', path, error)
    return ''
  }
}

function StoryItem({ story, own, onDelete, onReply }) {
  const [url, setUrl] = useState('')
  const [reply, setReply] = useState('')
  const [views, setViews] = useState(0)
  useEffect(() => {
    let active = true
    supabase.storage.from(BUCKET).createSignedUrl(story.media_url, 3600)
      .then(({ data }) => { if (active) setUrl(data?.signedUrl || '') })
    if (own) supabase.from('story_views').select('viewer_id').eq('story_id', story.id)
      .then(({ data }) => { if (active) setViews(new Set((data || []).map(x => x.viewer_id)).size) })
    return () => { active = false }
  }, [story.id, own])
  return <article className="connect-story-card">
    {story.caption && <p className="connect-story-caption">{story.caption}</p>}
    {url && (story.media_type === 'video' ? <video controls src={url}/> : <img src={url} alt="Community story"/>)}
    <small>Posted {new Date(story.created_at).toLocaleString()}</small>
    {own ? <><p>👁️ Viewed by {views} people</p><button className="connect-danger" onClick={onDelete}>🗑️ Delete this Story</button></> :
      <div className="connect-reply"><input value={reply} onChange={e => setReply(e.target.value)} placeholder="Send a private reply..."/><button onClick={() => onReply(story, reply)}>Send Reply</button></div>}
  </article>
}


function MemberAvatar({ path, name = 'Community member', size = 44 }) {
  const [url, setUrl] = useState('')
  const initials = String(name).replace(/^@/, '').trim().split(/\s+/)
    .filter(Boolean).slice(0, 2).map(x => x[0]).join('').toUpperCase() || 'EC'

  useEffect(() => {
    let active = true
    if (!path) {
      setUrl('')
      return () => { active = false }
    }
    if (/^https?:\/\//i.test(path)) {
      setUrl(path)
      return () => { active = false }
    }
    const { data } = supabase.storage.from(BUCKET).getPublicUrl(path)
    if (active) setUrl(data?.publicUrl || '')
    return () => { active = false }
  }, [path])

  const style = {
    width:size, height:size, minWidth:size, borderRadius:'50%',
    objectFit:'cover', flex:'0 0 auto'
  }

  return url
    ? <img src={url} alt={`${name} profile picture`} style={style}/>
    : <span aria-label={`${name} initials`} style={{
        ...style, background:'#DDEBE5', color:'#075E54',
        display:'inline-flex', alignItems:'center',
        justifyContent:'center', fontWeight:800
      }}>{initials}</span>
}
