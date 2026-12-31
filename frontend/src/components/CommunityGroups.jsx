import { useEffect, useRef, useState } from 'react'
import { supabase } from '../lib/supabase'
import './CommunityGroups.css'

const BUCKET = 'community-media'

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
  const [message, setMessage] = useState('')
  const [attachment, setAttachment] = useState(null)
  const [stories, setStories] = useState([])
  const [storyFile, setStoryFile] = useState(null)
  const [storyCaption, setStoryCaption] = useState('')
  const [storyUser, setStoryUser] = useState(null)
  const [notice, setNotice] = useState('')
  const [busy, setBusy] = useState(false)
  const [recording, setRecording] = useState(false)
  const recorderRef = useRef(null)
  const streamRef = useRef(null)
  const attachmentInputRef = useRef(null)

  const name = p => p?.username ? `@${p.username}` : p?.display_name || 'Community member'

  async function getProfile(id) {
    const { data } = await supabase.from('member_profiles').select('*').eq('user_id', id).maybeSingle()
    return data
  }

  async function mediaUrl(path) {
    if (!path) return ''
    if (path.startsWith('http')) return path
    const { data } = await supabase.storage.from(BUCKET).createSignedUrl(path, 3600)
    return data?.signedUrl || ''
  }

  async function loadChats() {
    const { data: conversations, error } = await supabase.from('direct_conversations')
      .select('*').or(`user_one_id.eq.${uid},user_two_id.eq.${uid}`)
    if (error) throw error
    const { data: hidden } = await supabase.from('hidden_conversations')
      .select('conversation_id').eq('user_id', uid)
    const hiddenIds = new Set((hidden || []).map(x => x.conversation_id))
    const rows = await Promise.all((conversations || []).filter(c => !hiddenIds.has(c.id)).map(async c => {
      const other = c.user_one_id === uid ? c.user_two_id : c.user_one_id
      const [p, latest] = await Promise.all([
        getProfile(other),
        supabase.from('direct_messages').select('message_text,created_at,attachment_path')
          .eq('conversation_id', c.id).order('created_at', { ascending: false }).limit(1)
      ])
      return { ...c, other, profile: p, latest: latest.data?.[0] }
    }))
    rows.sort((a, b) => (b.latest?.created_at || b.created_at || '').localeCompare(a.latest?.created_at || a.created_at || ''))
    setChats(rows)
  }

  async function loadStories() {
    const { data, error } = await supabase.from('stories').select('*').order('created_at', { ascending: false }).limit(100)
    if (error) throw error
    const now = Date.now()
    const active = (data || []).filter(s => new Date(s.expires_at).getTime() > now)
    const owners = [...new Set(active.map(s => s.user_id))]
    const profiles = await Promise.all(owners.map(async id => [id, await getProfile(id)]))
    const map = Object.fromEntries(profiles)
    setStories(active.map(s => ({ ...s, profile: map[s.user_id] })))
  }

  async function loadMessages(conversation) {
    const { data, error } = await supabase.from('direct_messages').select('*')
      .eq('conversation_id', conversation.id).order('created_at')
    if (error) throw error
    const senderIds = [...new Set((data || []).map(m => m.sender_id).filter(Boolean))]
    const profiles = await Promise.all(senderIds.map(async id => [id, await getProfile(id)]))
    const profileMap = Object.fromEntries(profiles)
    const rows = await Promise.all((data || []).map(async m => ({
      ...m,
      profile: profileMap[m.sender_id] || null,
      url: m.attachment_path ? await mediaUrl(m.attachment_path) : ''
    })))
    setMessages(rows)
  }

  useEffect(() => {
    if (!uid) return
    let active = true
    Promise.all([getProfile(uid), loadChats(), loadStories()])
      .then(([p]) => { if (active) setProfile(p) })
      .catch(e => { if (active) setNotice(e.message) })
    return () => { active = false }
  }, [uid])

  useEffect(() => {
    if (chat) loadMessages(chat).catch(e => setNotice(e.message))
  }, [chat?.id])

  async function saveCommunityProfile() {
    setBusy(true)
    try {
      const updates = {...profileForm}
      if (avatarFile) {
        const ext = avatarFile.name.split('.').pop().toLowerCase()
        const path = `${uid}/avatars/${crypto.randomUUID()}.${ext}`
        const upload = await supabase.storage.from(BUCKET).upload(path, avatarFile, {contentType:avatarFile.type,upsert:false})
        if (upload.error) throw upload.error
        updates.avatar_url = path
      }
      const {error} = await supabase.from('member_profiles').update(updates).eq('user_id',uid)
      if (error) throw error
      const updated = await getProfile(uid)
      setProfile(updated)
      setAvatarFile(null)
      setNotice('Community profile updated.')
    } catch(e) { setNotice(e.message) }
    finally { setBusy(false) }
  }

  async function findMembers(value) {
    setSearch(value)
    if (value.trim().length < 2) { setMembers([]); return }
    const { data, error } = await supabase.from('member_profiles').select('*')
      .ilike('username', `%${value.trim().replace('@', '')}%`).limit(25)
    if (error) { setNotice(error.message); return }
    setMembers((data || []).filter(p => p.user_id !== uid))
  }

  async function openChat(otherId) {
    setBusy(true)
    try {
      const { data: existing, error } = await supabase.from('direct_conversations').select('*')
        .or(`and(user_one_id.eq.${uid},user_two_id.eq.${otherId}),and(user_one_id.eq.${otherId},user_two_id.eq.${uid})`)
      if (error) throw error
      let conversation = (existing || []).sort((a, b) => (b.created_at || '').localeCompare(a.created_at || ''))[0]
      if (!conversation) {
        const result = await supabase.from('direct_conversations')
          .insert({ user_one_id: uid, user_two_id: otherId }).select().single()
        if (result.error) throw result.error
        conversation = result.data
      }
      await supabase.from('hidden_conversations').delete().eq('user_id', uid).eq('conversation_id', conversation.id)
      const p = await getProfile(otherId)
      setChat({ ...conversation, other: otherId, profile: p })
      await loadChats()
      setTab('EcoLoop Connect')
    } catch (e) { setNotice(e.message) } finally { setBusy(false) }
  }

  async function openExistingChat(conversation) {
    setBusy(true)
    setNotice('')
    try {
      const otherId = conversation.other ||
        (conversation.user_one_id === uid ? conversation.user_two_id : conversation.user_one_id)

      const person = conversation.profile || await getProfile(otherId)
      const selectedConversation = {
        ...conversation,
        other: otherId,
        profile: person
      }

      setTab('EcoLoop Connect')
      setChat(selectedConversation)
      await loadMessages(selectedConversation)
    } catch (e) {
      setNotice(e.message || 'Could not open this conversation.')
    } finally {
      setBusy(false)
    }
  }

  async function sendMessage() {
    if (!chat || (!message.trim() && !attachment)) return
    setBusy(true)
    try {
      let path = null
      if (attachment) {
        path = `${uid}/direct-messages/${crypto.randomUUID()}.${attachment.name.split('.').pop()}`
        const { error } = await supabase.storage.from(BUCKET).upload(path, attachment, { contentType: attachment.type, upsert: false })
        if (error) throw error
      }
      const { error } = await supabase.from('direct_messages').insert({
        conversation_id: chat.id, sender_id: uid, message_text: message.trim(),
        attachment_path: path, attachment_type: path ? attachment.type : null,
        attachment_name: path ? attachment.name : null
      })
      if (error) throw error
      setMessage(''); setAttachment(null)
      await loadMessages(chat); await loadChats()
    } catch (e) { setNotice(e.message) } finally { setBusy(false) }
  }

  async function toggleRecording() {
    if (recording && recorderRef.current) {
      recorderRef.current.stop()
      return
    }

    try {
      if (!navigator.mediaDevices?.getUserMedia || !window.MediaRecorder) {
        throw new Error('Audio recording is not supported by this browser.')
      }

      const stream = await navigator.mediaDevices.getUserMedia({ audio: true })
      streamRef.current = stream

      const formats = [
        'audio/webm;codecs=opus',
        'audio/ogg;codecs=opus',
        'audio/mp4'
      ]
      const mimeType = formats.find(type => MediaRecorder.isTypeSupported(type))
      const recorder = new MediaRecorder(stream, mimeType ? { mimeType } : undefined)
      const chunks = []

      recorder.ondataavailable = event => {
        if (event.data?.size) chunks.push(event.data)
      }

      recorder.onstop = () => {
        const type = recorder.mimeType || 'audio/webm'
        const extension = type.includes('ogg') ? 'ogg' : type.includes('mp4') ? 'm4a' : 'webm'
        const blob = new Blob(chunks, { type })
        const file = new File([blob], `voice-message-${Date.now()}.${extension}`, { type })

        setAttachment(file)
        setNotice('Voice note recorded. Press Send to share it.')
        stream.getTracks().forEach(track => track.stop())
        streamRef.current = null
        recorderRef.current = null
        setRecording(false)
      }

      recorder.onerror = () => {
        stream.getTracks().forEach(track => track.stop())
        streamRef.current = null
        recorderRef.current = null
        setRecording(false)
        setNotice('Recording failed. Please try again.')
      }

      recorderRef.current = recorder
      recorder.start()
      setRecording(true)
      setNotice('Recording voice note… Press Stop when finished.')
    } catch (e) {
      streamRef.current?.getTracks().forEach(track => track.stop())
      streamRef.current = null
      recorderRef.current = null
      setRecording(false)
      setNotice(e.message || 'Could not access the microphone.')
    }
  }

  async function hideChat(item) {
    const { error } = await supabase.from('hidden_conversations').insert({ user_id: uid, conversation_id: item.id })
    if (error) setNotice(error.message)
    else { setHideTarget(null); setChat(null); await loadChats(); setNotice('Chat removed from your list.') }
  }

  async function postStory() {
    if (!storyFile) return
    setBusy(true)
    try {
      const path = `${uid}/stories/${crypto.randomUUID()}.${storyFile.name.split('.').pop()}`
      const upload = await supabase.storage.from(BUCKET).upload(path, storyFile, { contentType: storyFile.type, upsert: false })
      if (upload.error) throw upload.error
      const { error } = await supabase.from('stories').insert({
        user_id: uid, media_url: path, media_type: storyFile.type.startsWith('video') ? 'video' : 'image',
        caption: storyCaption.trim(), expires_at: new Date(Date.now() + 86400000).toISOString()
      })
      if (error) throw error
      setStoryFile(null); setStoryCaption(''); setNotice('Your Story has been posted.')
      await loadStories()
    } catch (e) { setNotice(e.message) } finally { setBusy(false) }
  }

  async function viewStory(story) {
    setStoryUser(story.user_id)
    if (story.user_id !== uid) {
      const { data } = await supabase.from('story_views').select('id').eq('story_id', story.id).eq('viewer_id', uid)
      if (!data?.length) await supabase.from('story_views').insert({ story_id: story.id, viewer_id: uid })
    }
  }

  async function replyStory(story, text) {
    if (!text.trim()) return
    try {
      const other = story.user_id
      const { data: existing } = await supabase.from('direct_conversations').select('*')
        .or(`and(user_one_id.eq.${uid},user_two_id.eq.${other}),and(user_one_id.eq.${other},user_two_id.eq.${uid})`)
      let c = existing?.[0]
      if (!c) {
        const result = await supabase.from('direct_conversations').insert({ user_one_id: uid, user_two_id: other }).select().single()
        if (result.error) throw result.error
        c = result.data
      }
      const { error } = await supabase.from('direct_messages').insert({
        conversation_id: c.id, sender_id: uid,
        message_text: `↩️ Story reply: ${story.caption || 'A photo or video Story'}\n\n${text}`,
        attachment_path: null, attachment_type: null, attachment_name: null
      })
      if (error) throw error
      setStoryUser(null)
      await openChat(other)
    } catch (e) { setNotice(e.message) }
  }

  async function deleteStory(story) {
    const { error } = await supabase.from('stories').delete().eq('id', story.id).eq('user_id', uid)
    if (error) setNotice(error.message)
    else { setStoryUser(null); await loadStories() }
  }

  if (!uid) return <p>Please log in to access EcoLoop Connect.</p>

  return (
    <div className="connect-page">
      <div className="connect-hero"><h2>EcoLoop Connect</h2><p>Connect privately and share moments with the EcoLoop community.</p></div>
      {notice && <div className="connect-notice">{notice}<button onClick={() => setNotice('')}>×</button></div>}
      <div className="connect-tabs">
        {['EcoLoop Connect', 'Stories'].map(t => <button key={t} className={tab === t ? 'active' : ''} onClick={() => { setTab(t); setChat(null); setStoryUser(null) }}>{t}</button>)}
      </div>

      {profileView && <section className="connect-profile-card">
        <button onClick={() => setProfileView(null)}>← Back</button>
        <MemberAvatar path={profileView.avatar_url} name={name(profileView)} size={64}/>
        <h3>{name(profileView)}</h3>
        <p>{profileView.display_name || 'Community member'}</p>
        <h4>About</h4>
        <p>{profileView.bio || 'No About information has been added yet.'}</p>
        {profileView.location && <p>📍 Location: {profileView.location}</p>}
        {profileView.country_of_origin && <p>🌍 Country: {profileView.country_of_origin}</p>}
        {profileView.interests && <p>✨ Interests: {profileView.interests}</p>}
        {['instagram_handle','facebook_handle','tiktok_handle','linkedin_handle'].map((field) => profileView[field] && <p key={field}><strong>{field.replace('_handle','').replace('_',' ')}:</strong> {profileView[field]}</p>)}
        {profileView.user_id !== uid && <button className="connect-primary" onClick={() => { const id = profileView.user_id; setProfileView(null); openChat(id) }}>💬 Message</button>}
      </section>}

      {!profileView && tab === 'EcoLoop Connect' && !chat && <>
        <div className="connect-profile-card">
          <MemberAvatar path={profile?.avatar_url} name={name(profile)}/>
          <strong>{name(profile)}</strong>
          <p>{profile?.bio || 'Your EcoLoop community profile.'}</p>
          <details>
            <summary>Edit my profile</summary>
            <label>Display name<input value={profileForm.display_name || profile?.display_name || ''} onChange={e => setProfileForm(v => ({...v,display_name:e.target.value}))}/></label>
            <label>About<textarea value={profileForm.bio || profile?.bio || ''} onChange={e => setProfileForm(v => ({...v,bio:e.target.value}))}/></label>
            <label>Location<input value={profileForm.location || profile?.location || ''} onChange={e => setProfileForm(v => ({...v,location:e.target.value}))}/></label>
            <label>Interests<input value={profileForm.interests || profile?.interests || ''} onChange={e => setProfileForm(v => ({...v,interests:e.target.value}))}/></label>
            <label>Upload profile picture<input type="file" accept="image/jpeg,image/png,image/webp" onChange={e => setAvatarFile(e.target.files?.[0] || null)}/></label>
            <button className="connect-primary" disabled={busy} onClick={saveCommunityProfile}>Save Profile</button>
          </details>
        </div>
        <details className="connect-find"><summary>＋ Find people</summary><p>Find EcoLoop members by username and start a private conversation.</p>
          <input value={search} onChange={e => findMembers(e.target.value)} placeholder="Search by username..." />
          {members.map(p => <div className="connect-member" key={p.user_id}><MemberAvatar path={p.avatar_url} name={name(p)}/><div><strong>{name(p)}</strong><small>{p.bio || p.location || 'EcoLoop member'}</small></div><button onClick={() => setProfileView(p)}>View profile</button><button disabled={busy} onClick={() => openChat(p.user_id)}>Message</button></div>)}
        </details>
        <h3>Recent conversations</h3>
        {!chats.length && <p className="connect-empty">Your conversations will appear here. Use Find people above to start connecting.</p>}
        {chats.map(c => <div className="connect-chat-row" key={c.id}>
          <button type="button" className="connect-chat-open" onClick={() => openExistingChat(c)}>
            <MemberAvatar path={c.profile?.avatar_url} name={name(c.profile)}/>
            <span><strong>{name(c.profile)}</strong><span>{c.latest?.message_text || (c.latest?.attachment_path ? '📎 Attachment' : 'Start a conversation')}</span></span>
          </button>
          <button type="button" className="connect-hide" onClick={() => setHideTarget(c)} aria-label="Hide conversation">⋮</button>
          {hideTarget?.id === c.id && <div className="connect-confirm">
            <p>Hide your conversation with {name(c.profile)}? This only removes it from your account.</p>
            <button type="button" onClick={() => hideChat(c)}>Confirm</button>
            <button type="button" onClick={() => setHideTarget(null)}>Cancel</button>
          </div>}
        </div>)}
      </>}

      {!profileView && tab === 'EcoLoop Connect' && chat && <>
        <button className="connect-back" onClick={() => { setChat(null); loadChats() }}>← Back to conversations</button>
        <div className="connect-profile-card"><MemberAvatar path={chat.profile?.avatar_url} name={name(chat.profile)}/><strong>{name(chat.profile)}</strong><button onClick={() => setProfileView(chat.profile)}>View profile</button></div><p className="connect-subtitle">Your private conversation</p>
        <div className="connect-messages">
          {messages.map(m => <div key={m.id} className={`connect-message ${m.sender_id === uid ? 'mine' : 'other'}`}>
            <div style={{display:'flex',alignItems:'center',gap:8,marginBottom:6}}>
              <MemberAvatar path={m.profile?.avatar_url} name={name(m.profile)} size={34}/>
              <strong>{m.sender_id === uid ? 'You' : name(m.profile)}</strong>
            </div>
            {m.message_text && <p>{m.message_text}</p>}
            {m.url && (m.attachment_type?.startsWith('video')
              ? <video controls src={m.url} style={{maxWidth:'100%',borderRadius:12}}/>
              : m.attachment_type?.startsWith('audio')
                ? <audio controls preload="metadata" src={m.url} style={{maxWidth:'100%'}}/>
                : m.attachment_type?.startsWith('image')
                  ? <img src={m.url} alt="Message attachment" style={{maxWidth:'100%',borderRadius:12}}/>
                  : <a href={m.url} target="_blank" rel="noreferrer" download={m.attachment_name || true}>
                      📎 {m.attachment_name || 'Download attachment'}
                    </a>)}
            <small>{m.created_at ? new Date(m.created_at).toLocaleString() : ''}</small>
          </div>)}
        </div>
        <div className="connect-composer" style={{
          display:'flex',alignItems:'center',gap:8,padding:10,
          border:'1px solid #D5E3DC',borderRadius:18,
          background:'#FFFFFF',marginTop:12
        }}>
          <label title="Attach a photo, video or file" style={{
            cursor:'pointer',fontSize:22,padding:8,flex:'0 0 auto'
          }}>
            📎
            <input
              ref={attachmentInputRef}
              type="file"
              accept="image/*,video/*,audio/*,.pdf,.doc,.docx,.xls,.xlsx,.ppt,.pptx,.txt,.zip"
              style={{display:'none'}}
              onChange={e => setAttachment(e.target.files?.[0] || null)}
            />
          </label>

          <textarea
            value={message}
            onChange={e => setMessage(e.target.value)}
            placeholder="Write a message..."
            rows={1}
            style={{
              flex:1,minWidth:0,resize:'vertical',border:0,
              outline:'none',padding:10,margin:0
            }}
          />

          <button
            type="button"
            title={recording ? 'Stop recording' : 'Record a voice note'}
            onClick={toggleRecording}
            disabled={busy}
            style={{
              border:0,borderRadius:50,padding:'10px 12px',
              background:recording?'#FCE4E4':'#E7F2EC',
              color:recording?'#B42318':'#075E54',
              fontSize:19,cursor:'pointer',flex:'0 0 auto'
            }}
          >
            {recording ? '■' : '🎙️'}
          </button>

          <button
            type="button"
            className="connect-primary"
            disabled={busy || recording || (!message.trim() && !attachment)}
            onClick={sendMessage}
            style={{flex:'0 0 auto',margin:0}}
          >
            ➤
          </button>
        </div>

        {recording && <small style={{display:'block',marginTop:6,color:'#B42318'}}>● Recording voice note — press Stop when finished.</small>}
        {attachment && <div style={{display:'flex',alignItems:'center',gap:8,marginTop:8}}>
          <small>📎 {attachment.name}</small>
          <button type="button" onClick={() => {
            setAttachment(null)
            if (attachmentInputRef.current) attachmentInputRef.current.value = ''
          }}>Remove</button>
        </div>}
      </>}



      {!profileView && tab === 'Stories' && <>
        <h3>Stories</h3><p className="connect-subtitle">Share moments and updates with the EcoLoop community. Stories disappear after 24 hours.</p>
        <details className="connect-find"><summary>＋ Share a Story</summary>
          <label className="connect-upload">Choose a photo or video<input type="file" accept="image/jpeg,image/png,image/webp,video/mp4,video/quicktime" onChange={e => setStoryFile(e.target.files?.[0] || null)}/></label>
          <input value={storyCaption} onChange={e => setStoryCaption(e.target.value)} placeholder="Add a caption"/>
          <button className="connect-primary" disabled={busy || !storyFile} onClick={postStory}>Post Story</button>
        </details>
        {!stories.length && <p className="connect-empty">No active Stories yet. Be the first to share one!</p>}
        {[...new Set(stories.map(s => s.user_id))].map(owner => {
          const first = stories.find(s => s.user_id === owner)
          return <div className="connect-story-owner" key={owner}><MemberAvatar path={first.profile?.avatar_url} name={name(first.profile)}/><div><strong>{name(first.profile)}</strong><small>{stories.filter(s => s.user_id === owner).length} active Story/Stories</small></div><button onClick={() => setProfileView(first.profile)}>View profile</button><button onClick={() => viewStory(first)}>View Stories</button></div>
        })}
        {storyUser && <div className="connect-story-viewer"><button className="connect-back" onClick={() => setStoryUser(null)}>← Back to Stories</button>
          <h3>{name(stories.find(s => s.user_id === storyUser)?.profile)}</h3>
          {stories.filter(s => s.user_id === storyUser).map(s => <StoryItem key={s.id} story={s} own={storyUser === uid} onDelete={() => deleteStory(s)} onReply={replyStory} onView={viewStory}/>)}
        </div>}
      </>}
    </div>
  )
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
