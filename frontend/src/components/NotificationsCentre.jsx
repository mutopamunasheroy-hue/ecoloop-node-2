import { useEffect, useState } from 'react'
import { supabase } from '../lib/supabase'
import './NotificationsCentre.css'

const categories=['Platform Announcement','Important Update','Maintenance Notice','New Feature','Community News','Environmental Campaign']
const dateText=v=>{if(!v)return 'Date unavailable';const d=new Date(v);return Number.isNaN(d.getTime())?String(v):d.toLocaleString()}
const icon=n=>n.is_announcement?'📢':n.category==='EcoLoop Activity'?'♻️':n.category==='Community'?'👥':'🔔'

export default function NotificationsCentre({user,role=user?.role||'user'}){
  const uid=user?.id
  const primary=String(role).toLowerCase()==='super_admin'
  const [items,setItems]=useState([])
  const [readIds,setReadIds]=useState([])
  const [activities,setActivities]=useState([])
  const [filter,setFilter]=useState('All')
  const [title,setTitle]=useState('')
  const [category,setCategory]=useState(categories[0])
  const [message,setMessage]=useState('')
  const [notice,setNotice]=useState('')
  const [busy,setBusy]=useState(false)
  const [pending,setPending]=useState(0)
  const [memberships,setMemberships]=useState(0)

  async function load(){
    const [personal,announcements,reads,waste,groups]=await Promise.all([
      supabase.from('notifications').select('*').eq('user_id',uid).eq('is_announcement',false).order('created_at',{ascending:false}).limit(100),
      supabase.from('notifications').select('*').is('user_id',null).eq('is_announcement',true).order('created_at',{ascending:false}).limit(100),
      supabase.from('notification_reads').select('notification_id').eq('user_id',uid),
      supabase.from('waste_contributions').select('*').eq('user_id',uid).order('submitted_at',{ascending:false}).limit(20),
      supabase.from('group_memberships').select('*').eq('user_id',uid).order('created_at',{ascending:false}).limit(20)
    ])
    for(const x of [personal,announcements,reads])if(x.error)throw x.error
    const all=[...(personal.data||[]),...(announcements.data||[])].sort((a,b)=>String(b.created_at||'').localeCompare(String(a.created_at||'')))
    const read=(reads.data||[]).map(x=>String(x.notification_id))
    setItems(all);setReadIds(read)
    const activity=[]
    let pendingCount=0,groupPending=0
    for(const x of waste.data||[]){
      const status=String(x.verification_status||'pending').toLowerCase()
      if(!['verified','rejected'].includes(status))pendingCount++
      activity.push({date:x.submitted_at,category:'EcoLoop Activity',icon:status==='verified'?'✅':status==='rejected'?'⚠️':'⏳',message:status==='verified'?`Your ${x.material_type||'Waste'} contribution of ${x.weight||0} kg has been verified.`:status==='rejected'?`Your ${x.material_type||'Waste'} contribution of ${x.weight||0} kg was not approved.`:`Your ${x.material_type||'Waste'} contribution of ${x.weight||0} kg is awaiting verification.`})
    }
    for(const x of groups.data||[]){
      const status=String(x.status||'pending').toLowerCase()
      if(!['approved','rejected'].includes(status))groupPending++
      activity.push({date:x.created_at,category:'Community',icon:status==='approved'?'🎉':status==='rejected'?'⚠️':'⏳',message:status==='approved'?'Your community group membership has been approved.':status==='rejected'?'Your community group membership was not approved.':'Your community group membership request is pending.'})
    }
    activity.sort((a,b)=>String(b.date||'').localeCompare(String(a.date||'')))
    setActivities(activity);setPending(pendingCount);setMemberships(groupPending)
  }

  useEffect(()=>{if(uid)load().catch(e=>setNotice(`Could not load notifications: ${e.message}`))},[uid])

  async function markRead(id){
    setBusy(true)
    const {error}=await supabase.from('notification_reads').upsert({notification_id:id,user_id:uid},{onConflict:'notification_id,user_id'})
    if(error)setNotice(error.message);else await load().catch(e=>setNotice(e.message))
    setBusy(false)
  }
  async function markAll(){
    setBusy(true)
    try{
      const unread=items.filter(x=>!readIds.includes(String(x.id)))
      for(const item of unread){
        const {error}=await supabase.from('notification_reads').upsert({notification_id:item.id,user_id:uid},{onConflict:'notification_id,user_id'})
        if(error)throw error
      }
      setNotice('All notifications marked as read.')
      await load()
    }catch(e){setNotice(`Could not update notifications: ${e.message}`)}
    finally{setBusy(false)}
  }
  async function deleteItem(item){
    if(!window.confirm(item.is_announcement?'Permanently delete this announcement?':'Delete this notification?'))return
    const query=supabase.from('notifications').delete().eq('id',item.id)
    const result=item.is_announcement
      ?await query.is('user_id',null).eq('is_announcement',true)
      :await query.eq('user_id',uid)
    if(result.error)setNotice(result.error.message)
    else{setNotice('Notification deleted.');await load()}
  }
  async function publish(){
    if(!title.trim()||!message.trim()){setNotice('Enter both an announcement title and message.');return}
    setBusy(true)
    const {error}=await supabase.from('notifications').insert({user_id:null,title:title.trim(),message:message.trim(),category,is_announcement:true,created_by:uid})
    if(error)setNotice(`Announcement could not be published: ${error.message}`)
    else{setTitle('');setMessage('');setNotice('Your announcement has been published.');await load()}
    setBusy(false)
  }

  if(!uid)return <main className="notifications-centre"><p>Please log in to view your notifications.</p></main>
  const unread=items.filter(x=>!readIds.includes(String(x.id)))
  const read=items.filter(x=>readIds.includes(String(x.id)))
  const shown=filter==='Unread'?unread:filter==='Read'?read:items

  return <main className="notifications-centre">
    <header className="notifications-hero"><h2>🔔 Notifications</h2><p>Your EcoLoop activity, updates and announcements.</p></header>
    {notice&&<div className="notifications-notice">{notice}<button onClick={()=>setNotice('')}>×</button></div>}

    {primary&&<section className="notifications-studio">
      <h3>📢 Super Admin Announcement Studio</h3>
      <p>Create and publish official EcoLoop announcements to members across the platform.</p>
      <details><summary>Create a new announcement</summary>
        <label>Announcement title<input maxLength={150} value={title} onChange={e=>setTitle(e.target.value)} placeholder="Enter announcement title"/></label>
        <label>Announcement category<select value={category} onChange={e=>setCategory(e.target.value)}>{categories.map(x=><option key={x}>{x}</option>)}</select></label>
        <label>Announcement message<textarea maxLength={5000} rows={6} value={message} onChange={e=>setMessage(e.target.value)} placeholder="Write your announcement here..."/></label>
        <button className="notifications-primary" disabled={busy} onClick={publish}>📢 Publish Announcement</button>
      </details>
    </section>}

    <section className="notifications-summary">
      <div><strong>{items.length}</strong><span>Total</span></div>
      <div><strong>{unread.length}</strong><span>Unread</span></div>
      <div><strong>{read.length}</strong><span>Read</span></div>
    </section>
    {unread.length>0&&<button className="notifications-mark-all" disabled={busy} onClick={markAll}>✓ Mark All as Read</button>}

    <div className="notifications-filter">
      {['All','Unread','Read'].map(x=><button key={x} className={filter===x?'active':''} onClick={()=>setFilter(x)}>{x}</button>)}
    </div>
    <h3>Your Inbox</h3>
    {!shown.length&&<p className="notifications-empty">You have no notifications in this category.</p>}
    <div className="notifications-list">
      {shown.map(item=>{
        const isRead=readIds.includes(String(item.id))
        return <article className={`notification-card ${isRead?'is-read':'is-unread'}`} key={item.id}>
          <button className="notification-heading" disabled={isRead||busy} onClick={()=>markRead(item.id)}>
            <strong>{icon(item)} {item.title||'Notification'}</strong><span>{isRead?'✓ READ':'● UNREAD — Tap to mark as read'}</span>
          </button>
          <p>{item.message||''}</p>
          <small>{item.category||'General'} · {dateText(item.created_at)}</small>
          {item.is_announcement?<><small className="notification-official">Official EcoLoop announcement</small>{primary&&<button className="notification-delete" onClick={()=>deleteItem(item)}>🗑️ Delete Announcement</button>}</>:<button className="notification-delete" onClick={()=>deleteItem(item)}>Delete</button>}
        </article>
      })}
    </div>

    <section className="notifications-activity">
      <h3>♻️ Recent EcoLoop Activity</h3>
      <p>Contribution verification and community membership updates from your account.</p>
      <div className="notifications-summary activity-summary">
        <div><strong>{pending+memberships}</strong><span>Pending actions</span></div>
        <div><strong>{activities.length}</strong><span>Recent updates</span></div>
      </div>
      {!activities.length?<p className="notifications-empty">No recent EcoLoop activity updates.</p>:activities.map((item,i)=><article className="notification-card activity-card" key={`${item.category}-${item.date}-${i}`}><strong>{item.icon} {item.message}</strong><small>{item.category} · {dateText(item.date)}</small></article>)}
    </section>
    <footer className="notifications-footer">Your notifications are linked to your EcoLoop account. New notifications and announcements will appear here.</footer>
  </main>
}
