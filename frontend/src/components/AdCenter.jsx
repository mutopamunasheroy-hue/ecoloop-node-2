import {useEffect,useState} from 'react'
import {supabase} from '../lib/supabase'
import './AdCenter.css'

const placements=[['home','Home'],['community','Community'],['learn_grow','Learn & Grow'],['ecoloop_market','EcoLoop Market']]
const labels=['SPONSORED','ADVERTISEMENT','CAMPAIGN']
const statuses=['All','pending','active','paused','rejected','archived']
const bucket='advertisement-media'

export default function AdCenter({user,profile,role:roleProp}){
 const uid=user?.id||user?.user?.id
 const role=String(roleProp||profile?.role||user?.user_metadata?.role||'user').toLowerCase()
 const primary=role==='super_admin'&&profile?.is_primary_super_admin===true
 const creator=primary||role==='super_user'
 const [ads,setAds]=useState([])
 const [tab,setTab]=useState('Overview')
 const [filter,setFilter]=useState('All')
 const [loading,setLoading]=useState(true)
 const [busy,setBusy]=useState(false)
 const [notice,setNotice]=useState('')
 const [file,setFile]=useState(null)
 const [label,setLabel]=useState('SPONSORED')
 const [selected,setSelected]=useState(['home'])
 const [destinationType,setDestinationType]=useState('website')
 const [destination,setDestination]=useState('')
 const [duration,setDuration]=useState(15)
 const [analytics,setAnalytics]=useState({})
 const [reports,setReports]=useState([])
 const [rates,setRates]=useState([])
 const [enquiries,setEnquiries]=useState([])
 const [subscriptions,setSubscriptions]=useState([])
 const [enquiry,setEnquiry]=useState({name:'',email:'',contact:'',organisation:'',message:''})

 async function load(){
  if(!uid)return
  setLoading(true)
  let q=supabase.from('advertisements').select('*').order('created_at',{ascending:false})
  if(!primary)q=q.eq('created_by',uid)
  if(filter!=='All')q=q.eq('status',filter)
  const {data,error}=await q
  if(error)setNotice(error.message)
  else setAds(data||[])
  if(primary){
   const [r,a,e,s]=await Promise.all([
    supabase.from('advertisement_reports').select('*').order('created_at',{ascending:false}),
    supabase.from('advertising_rates').select('*').order('created_at',{ascending:false}),
    supabase.from('advertiser_enquiries').select('*').order('created_at',{ascending:false}),
    supabase.from('advertising_subscriptions').select('*').order('created_at',{ascending:false})
   ])
   setReports(r.data||[]);setRates(a.data||[]);setEnquiries(e.data||[]);setSubscriptions(s.data||[])
  }
  setLoading(false)
 }
 useEffect(()=>{load()},[uid,filter,tab])
 async function update(id,values){
  setBusy(true);setNotice('')
  const {error}=await supabase.from('advertisements').update({...values,updated_at:new Date().toISOString()}).eq('id',id)
  setNotice(error?error.message:'Advertisement updated.')
  setBusy(false);if(!error)load()
 }
 async function create(e){
  e.preventDefault()
  if(!file||!selected.length){setNotice('Upload media and select at least one placement.');return}
  if(file.size>100*1024*1024){setNotice('Media cannot exceed 100 MB.');return}
  const video=file.type.startsWith('video/')
  const allowed=video?['video/mp4','video/webm','video/quicktime']:['image/jpeg','image/png','image/webp','image/gif']
  if(!allowed.includes(file.type)){setNotice('Unsupported image or video format.');return}
  if(video&&(!duration||duration>30||duration<1)){setNotice('Videos must be between 1 and 30 seconds.');return}
  if(destination&&!destination.startsWith('https://')&&destinationType!=='telephone'){setNotice('External destinations must use HTTPS.');return}
  if(destinationType==='telephone'&&!/^tel:\+?[0-9]{6,20}$/.test(destination)){setNotice('Use telephone format tel:+263...');return}
  setBusy(true);setNotice('')
  try{
   const ext=file.name.split('.').pop().toLowerCase()
   const path=`${uid}/${crypto.randomUUID()}.${ext}`
   const {error:uploadError}=await supabase.storage.from(bucket).upload(path,file,{contentType:file.type,upsert:false})
   if(uploadError)throw uploadError
   const {data:urlData}=supabase.storage.from(bucket).getPublicUrl(path)
   const mediaUrl=urlData?.publicUrl
   if(!mediaUrl)throw new Error('Could not retrieve uploaded media URL.')
   const now=new Date().toISOString()
   const payload={
    label,format:video?'video':'image',media_url:mediaUrl,media_path:path,
    video_duration_seconds:video?Number(duration):null,placements:selected,
    destination_type:destinationType,destination_url:destination||null,
    starts_at:now,ends_at:'9999-12-31T23:59:59+00:00',
    created_by:uid,approval_status:primary?'approved':'pending',
    status:primary?'active':'pending',created_at:now,updated_at:now
   }
   const {error}=await supabase.from('advertisements').insert(payload)
   if(error)throw error
   setNotice(primary?'Advertisement created.':'Advertisement submitted for approval.')
   setFile(null);setTab('Advertisements');await load()
  }catch(err){setNotice(err.message)}
  finally{setBusy(false)}
 }
 async function loadAnalytics(id){
  const [i,c,r]=await Promise.all([
   supabase.from('advertisement_impressions').select('id').eq('advertisement_id',id),
   supabase.from('advertisement_clicks').select('id').eq('advertisement_id',id),
   supabase.from('advertisement_reports').select('id').eq('advertisement_id',id)
  ])
  const impressions=i.data?.length||0,clicks=c.data?.length||0
  setAnalytics(old=>({...old,[id]:{impressions,clicks,reports:r.data?.length||0,rate:impressions?((clicks/impressions)*100).toFixed(2):'0.00'}}))
 }
 async function sendEnquiry(e){
  e.preventDefault();setBusy(true)
  const {error}=await supabase.from('advertiser_enquiries').insert({...enquiry,status:'new',created_at:new Date().toISOString()})
  setNotice(error?error.message:'Your advertising enquiry has been sent.')
  if(!error)setEnquiry({name:'',email:'',contact:'',organisation:'',message:''})
  setBusy(false)
 }
 const count=(s)=>ads.filter(a=>a.status===s).length
 if(!uid)return <main className="ad-center"><h2>Ad Center</h2><p>Please sign in.</p></main>
 return <main className="ad-center">
  <header className="ad-hero"><h2>📢 Ad Center</h2><p>Manage advertising, campaigns and promotional opportunities across EcoLoop.</p></header>
  {notice&&<div className="ad-notice">{notice}<button onClick={()=>setNotice('')}>×</button></div>}
  <nav className="ad-tabs">{['Overview','Advertisements',...(creator?['Create Advertisement']:[]),...(primary?['Approvals','Reports','Enquiries','Advertising Rates','Subscriptions']:[]),'Advertise With EcoLoop'].map(x=><button className={tab===x?'active':''} key={x} onClick={()=>setTab(x)}>{x}</button>)}</nav>
  {tab==='Overview'&&<section>
   <h3>Advertising overview</h3>
   <div className="ad-stats">{(primary?[['Total advertisements',ads.length],['Pending approvals',count('pending')],['Active advertisements',count('active')],['Paused advertisements',count('paused')],['Archived advertisements',count('archived')]]:[['Your advertisements',ads.length],['Awaiting approval',ads.filter(a=>a.approval_status==='pending').length],['Active',count('active')]]).map(([k,v])=><article key={k}><small>{k}</small><strong>{v}</strong></article>)}</div>
   <h3>Available advertising placements</h3><div className="ad-stats">{placements.map(([k,n])=><article key={k}><strong>{n}</strong><small>{k.replaceAll('_',' ')}</small></article>)}</div>
   <p>Advertisements are clearly labelled and displayed only in their approved placements.</p>
  </section>}
  {tab==='Create Advertisement'&&creator&&<section className="ad-panel">
   <h3>Create an advertisement</h3><p>Submit an image or video advertisement for selected EcoLoop sections.</p>
   <form onSubmit={create}>
    <label>Advertisement label<select value={label} onChange={e=>setLabel(e.target.value)}>{labels.map(x=><option key={x}>{x}</option>)}</select></label>
    <label>Upload advertisement image or video<input type="file" accept="image/jpeg,image/png,image/webp,image/gif,video/mp4,video/webm,video/quicktime" onChange={e=>setFile(e.target.files?.[0]||null)}/></label>
    {file&&<p>{file.name} · {(file.size/1024/1024).toFixed(1)} MB</p>}
    <fieldset><legend>Where should this advertisement appear? (Maximum 3)</legend>{placements.map(([k,n])=><label className="ad-check" key={k}><input type="checkbox" checked={selected.includes(k)} onChange={e=>setSelected(old=>e.target.checked?(old.length<3?[...old,k]:old):old.filter(x=>x!==k))}/>{n}</label>)}</fieldset>
    <h3>Advertisement destination</h3>
    <label>Destination type<select value={destinationType} onChange={e=>setDestinationType(e.target.value)}>{['website','whatsapp','telephone','tiktok','youtube','x','other','group_invite','app_download'].map(x=><option key={x} value={x}>{x.replaceAll('_',' ')}</option>)}</select></label>
    <label>Destination link or telephone number<input value={destination} onChange={e=>setDestination(e.target.value)} placeholder="https://... or tel:+263..."/></label>
    {file?.type.startsWith('video/')&&<label>Video duration in seconds (1–30)<input type="number" min="1" max="30" value={duration} onChange={e=>setDuration(e.target.value)}/></label>}
    <button className="ad-primary" disabled={busy}>{busy?'Submitting...':'Submit advertisement'}</button>
   </form>
  </section>}
  {tab==='Advertisements'&&<section><div className="ad-heading"><h3>Advertisements</h3><select value={filter} onChange={e=>setFilter(e.target.value)}>{statuses.map(x=><option key={x} value={x}>{x==='All'?'All advertisements':x}</option>)}</select></div>
   {loading?<p>Loading advertisements...</p>:!ads.length?<p>No advertisements found.</p>:ads.map(ad=><article className="ad-item" key={ad.id}>
    <div className="ad-item-head"><strong>{ad.label||ad.promotion_label||'ADVERTISEMENT'}</strong><span>{ad.status}</span></div>
    <p>Approval: {ad.approval_status} · Format: {ad.format||ad.creative_format}</p><p>Placements: {(ad.placements||[]).join(', ')}</p>
    {(ad.format==='video'||ad.creative_format==='video')?<video controls src={ad.media_url}/>:<img src={ad.media_url} alt="Advertisement preview"/>}
    {ad.destination_url&&<a href={ad.destination_url} target="_blank" rel="noreferrer">Open advertisement destination</a>}
    {ad.rejection_reason&&<p>Rejection reason: {ad.rejection_reason}</p>}
    <div className="ad-actions">
     {ad.status==='active'&&<button disabled={busy} onClick={()=>update(ad.id,{status:'paused',pause_reason:'Paused by advertisement manager'})}>Pause</button>}
     {ad.status==='paused'&&ad.approval_status==='approved'&&<button disabled={busy} onClick={()=>update(ad.id,{status:'active',pause_reason:null})}>Resume</button>}
     {ad.status!=='archived'&&<button disabled={busy} onClick={()=>update(ad.id,{status:'archived'})}>Archive</button>}
     {primary&&ad.approval_status==='pending'&&<><button onClick={()=>update(ad.id,{approval_status:'approved',status:'active',approved_by:uid,approved_at:new Date().toISOString()})}>Approve</button><button onClick={()=>{const reason=prompt('Rejection reason');if(reason)update(ad.id,{approval_status:'rejected',status:'rejected',rejected_by:uid,rejection_reason:reason})}}>Reject</button></>}
     {primary&&<button onClick={()=>loadAnalytics(ad.id)}>View performance</button>}
     {primary&&<button onClick={()=>{if(confirm('Permanently delete this advertisement?'))update(ad.id,{status:'archived'})}}>Archive safely</button>}
    </div>
    {analytics[ad.id]&&<p>Impressions: {analytics[ad.id].impressions} · Clicks: {analytics[ad.id].clicks} · Reports: {analytics[ad.id].reports} · Click rate: {analytics[ad.id].rate}%</p>}
   </article>)}
  </section>}
  {tab==='Approvals'&&primary&&<section><h3>Pending approvals</h3>{ads.filter(a=>a.approval_status==='pending').map(ad=><article className="ad-item" key={ad.id}><strong>{ad.label||ad.promotion_label}</strong><p>{ad.status} · {(ad.placements||[]).join(', ')}</p>{ad.media_url&&(ad.format==='video'?<video controls src={ad.media_url}/>:<img src={ad.media_url} alt="Pending advertisement"/>)}<div className="ad-actions"><button onClick={()=>update(ad.id,{approval_status:'approved',status:'active',approved_by:uid,approved_at:new Date().toISOString()})}>Approve advertisement</button><button onClick={()=>{const reason=prompt('Rejection reason');if(reason)update(ad.id,{approval_status:'rejected',status:'rejected',rejected_by:uid,rejection_reason:reason})}}>Reject advertisement</button></div></article>)}</section>}
  {tab==='Reports'&&primary&&<section><h3>Advertisement reports</h3>{reports.length?reports.map(r=><article className="ad-item" key={r.id}><b>Report · {r.status}</b><p>Advertisement: {r.advertisement_id}</p><p>Reason: {r.reason}</p><p>{r.created_at}</p></article>):<p>No advertisement reports.</p>}</section>}
  {tab==='Enquiries'&&primary&&<section><h3>Advertiser enquiries</h3>{enquiries.map(x=><article className="ad-item" key={x.id}><b>{x.name} · {x.status}</b><p>{x.email} · {x.contact}</p><p>{x.organisation}</p><p>{x.message}</p><select value={x.status||'new'} onChange={e=>supabase.from('advertiser_enquiries').update({status:e.target.value}).eq('id',x.id).then(()=>load())}>{['new','contacted','negotiating','accepted','declined','closed'].map(s=><option key={s}>{s}</option>)}</select></article>)}</section>}
  {tab==='Advertising Rates'&&primary&&<section><h3>Advertising rates</h3>{rates.map(r=><article className="ad-item" key={r.id}><h3>{r.plan_name}</h3><p>{r.plan_type} · {r.currency} {r.price} / {r.billing_period||'monthly'}</p><p>{JSON.stringify(r.plan_features||{})}</p></article>)}<p>Rates are displayed as recorded in the advertising rates table.</p></section>}
  {tab==='Subscriptions'&&primary&&<section><h3>Advertising subscriptions</h3>{subscriptions.map(s=><article className="ad-item" key={s.id}><b>{s.advertiser_name}</b><p>{s.advertiser_email}</p><p>{s.currency} {s.amount} · {s.payment_status} · {s.subscription_status}</p><select value={s.payment_status} onChange={e=>supabase.from('advertising_subscriptions').update({payment_status:e.target.value}).eq('id',s.id).then(()=>load())}>{['pending','paid','failed','refunded'].map(x=><option key={x}>{x}</option>)}</select></article>)}</section>}
  {tab==='Advertise With EcoLoop'&&<section className="ad-panel"><h3>Advertise with EcoLoop</h3><p>Promote your business, creative work, product, event or campaign through EcoLoop. Send us an enquiry.</p><form onSubmit={sendEnquiry}>{[['name','Your name'],['email','Email address'],['contact','Phone or WhatsApp number'],['organisation','Business or organisation']].map(([k,n])=><label key={k}>{n}<input required={k==='name'||k==='email'} type={k==='email'?'email':'text'} value={enquiry[k]} onChange={e=>setEnquiry(old=>({...old,[k]:e.target.value}))}/></label>)}<label>Message<textarea required rows="5" value={enquiry.message} onChange={e=>setEnquiry(old=>({...old,message:e.target.value}))}/></label><button className="ad-primary" disabled={busy}>Send enquiry</button></form></section>}
 </main>
}
