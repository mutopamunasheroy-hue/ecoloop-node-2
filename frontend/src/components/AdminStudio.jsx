import {useEffect,useState} from 'react'
import {supabase} from '../lib/supabase'
import './AdminStudio.css'

const ROLE_LABELS={super_admin:'Super Admin',super_user:'Super User',admin:'Administrator / Coordinator',user:'Ordinary Member'}
const PILLARS=['Governance & Civic Education','Climate Action & Environment','Business & Entrepreneurship','Technology, Innovation, Media & Arts']
const COUNTRIES={Zimbabwe:'ZW','South Africa':'ZA',Botswana:'BW',Zambia:'ZM',Kenya:'KE',Nigeria:'NG',Ghana:'GH','United States':'US','United Kingdom':'GB',Canada:'CA',Australia:'AU',Other:'XX'}
const MATERIALS=['Plastic','Paper','Metal','Glass','Organic','Electronic','Textiles','Other']
const TABLES=[['Registered Members','profiles'],['Collection Stations','collection_stations'],['Waste Contributions','waste_contributions'],['Community Groups','community_groups'],['Reading Materials','learning_resources'],['Quiz Questions','quiz_questions']]

export default function AdminStudio({user,profile,role:roleProp}){
 const uid=user?.id||user?.user?.id
 const role=roleProp||profile?.role||'user'
 const primary=role==='super_admin'&&profile?.is_primary_super_admin===true
 const permitted=['super_admin','super_user','admin','coordinator'].includes(role)&& (role!=='super_admin'||primary)
  const canQuizManagement=['super_admin','super_user'].includes(role)||(role==='admin'&&permitted)
 const canRoles=['super_admin','super_user'].includes(role)&&permitted
 const canContent=['super_admin','super_user','admin','coordinator'].includes(role)&&permitted
 const canStations=canContent
 const [section,setSection]=useState('Platform Overview')
 const [notice,setNotice]=useState('')
 const [loading,setLoading]=useState(false)
 const [metrics,setMetrics]=useState([])
 const [members,setMembers]=useState([])
 const [search,setSearch]=useState('')
 const [target,setTarget]=useState('')
 const [newRole,setNewRole]=useState('user')
 const [materials,setMaterials]=useState([])
 const [submissions,setSubmissions]=useState([])
 const [publishedQuizzes,setPublishedQuizzes]=useState([])
 const [stations,setStations]=useState([])
 const [form,setForm]=useState({title:'',description:'',category:PILLARS[0],licence:'',resource_url:''})
 const [resourceFile,setResourceFile]=useState(null)
 const [quizNote,setQuizNote]=useState({})
 const [stationForm,setStationForm]=useState({station_name:'',station_type:'EcoLoop-owned',country:'Zimbabwe',region:'',city:'',address:'',capacity_kg:500,accepted_materials:[],latitude:'',longitude:''})
 const [auditMessage,setAuditMessage]=useState('Administrative activity records are protected. Secure read access must be configured through a restricted database mechanism.')
 const [featureSettings,setFeatureSettings]=useState([])
 const [featureMessages,setFeatureMessages]=useState({})
 const [featureLoading,setFeatureLoading]=useState(false)



 async function loadFeatures(){
  setFeatureLoading(true)
  const {data,error}=await supabase.from('platform_feature_settings').select('*').order('feature_key')
  if(error)setNotice(error.message)
  else{
   setFeatureSettings(data||[])
   setFeatureMessages(Object.fromEntries((data||[]).map(f=>[f.feature_key,f.maintenance_message||''])))
  }
  setFeatureLoading(false)
 }
 async function saveFeature(feature){
  if(!primary)return
  setFeatureLoading(true)
  const {error}=await supabase.from('platform_feature_settings').update({
   maintenance_message:featureMessages[feature.feature_key]||'',
   updated_by:uid,
   updated_at:new Date().toISOString()
  }).eq('feature_key',feature.feature_key)
  setNotice(error?error.message:'Maintenance message saved.')
  setFeatureLoading(false)
 }
 async function toggleFeature(feature){
  if(!primary)return
  setFeatureLoading(true)
  const {error}=await supabase.from('platform_feature_settings').update({
   is_active:!feature.is_active,
   updated_by:uid,
   updated_at:new Date().toISOString()
  }).eq('feature_key',feature.feature_key)
  if(error)setNotice(error.message)
  else{setNotice('Feature status updated.');await loadFeatures()}
  setFeatureLoading(false)
 }
 const primaryOnly=()=>primary
 async function loadMetrics(){
  const values=await Promise.all(TABLES.map(async([label,table])=>{
   const {count,error}=await supabase.from(table).select('*',{count:'exact',head:true})
   return [label,error?'Unavailable':count??0]
  }))
  setMetrics(values)
 }
 async function loadMembers(){
  const {data,error}=await supabase.from('profiles').select('*').order('created_at',{ascending:false}).limit(500)
  if(error)setNotice(error.message);else setMembers(data||[])
 }
 async function loadMaterials(){
  const {data,error}=await supabase.from('learning_resources').select('*').eq('status','pending').order('created_at',{ascending:false}).limit(100)
  if(error)setNotice(error.message);else setMaterials(data||[])
 }
 async function loadQuizzes(){
  const {data,error}=await supabase.from('quiz_submissions').select('*').eq('status','pending').order('created_at',{ascending:false}).limit(100)
  if(error)setNotice(error.message);else setSubmissions(data||[])
 }

 async function loadPublishedQuizzes(){
  const {data,error}=await supabase.from('quizzes').select('*').order('created_at',{ascending:false})
  if(error)setNotice('Published quizzes could not be loaded: '+error.message)
  else setPublishedQuizzes(data||[])
 }

 async function loadStations(){
  const {data,error}=await supabase.from('collection_stations').select('*').order('created_at',{ascending:false})
  if(error)setNotice(error.message);else setStations(data||[])
 }
 useEffect(()=>{
  if(!permitted)return
  if(section==='Platform Overview')loadMetrics()
  if(section==='Member Role Management'&&canRoles)loadMembers()
  if(section==='Learning Materials'&&canContent)loadMaterials()
  if(section==='Quiz Management'&&canQuizManagement)loadQuizzes()
  if(section==='Quiz Management'&&canQuizManagement)loadPublishedQuizzes()
  if(section==='Node Station Management'&&canStations)loadStations()
  if(section==='Feature Management'&&primary)loadFeatures()
 },[section,permitted])
 function change(k,v){setStationForm(old=>({...old,[k]:v}))}
 async function audit(action,type,id,details={}){
  await supabase.from('admin_audit_logs').insert({actor_id:uid,action,target_type:type,target_id:id?String(id):null,details,created_at:new Date().toISOString()})
 }
 async function changeRole(){
  const member=members.find(m=>m.id===target)
  if(!member)return
  if(member.id===uid){setNotice('You cannot change your own role here.');return}
  if(member.id===profile?.primary_super_admin_id||member.is_primary_super_admin){setNotice('The Primary Super Admin account is protected.');return}
  if(!['user','admin','super_user'].includes(newRole)){setNotice('Invalid role selected.');return}
  if((member.role==='super_user'||newRole==='super_user')&&!primary){setNotice('Only the Primary Super Admin can appoint or revoke Super Users.');return}
  if(role==='super_user'&&member.role==='super_user'){setNotice('Super Users cannot change another Super User appointment.');return}
  setLoading(true);setNotice('')
  const {error}=await supabase.rpc('manage_member_role',{target_id:String(member.id),new_role:newRole})
  if(error)setNotice(error.message)
  else{setNotice(`Member role updated to ${ROLE_LABELS[newRole]}.`);await audit('member_role_updated','profiles',member.id,{new_role:newRole});await loadMembers()}
  setLoading(false)
 }
 async function reviewMaterial(item,status){
  setLoading(true)
  const {error}=await supabase.from('learning_resources').update({status}).eq('id',item.id)
  if(error)setNotice(error.message)
  else{setNotice(`Material ${status}.`);await audit(`learning_material_${status}`,'learning_resources',item.id);await loadMaterials()}
  setLoading(false)
 }
 async function submitMaterial(e){
  e.preventDefault()
  if(!form.title.trim()||!form.licence.trim()||(!form.resource_url.trim()&&!resourceFile)){setNotice('Enter a title and licence, and provide a resource URL or upload a file.');return}
  setLoading(true);setNotice('')
  try{
   let file_path=null
   if(resourceFile){
    const safe=resourceFile.name.replace(/[^a-zA-Z0-9._-]/g,'_')
    file_path=`${uid}/${crypto.randomUUID()}_${safe}`
    const {error}=await supabase.storage.from('learning-resources').upload(file_path,resourceFile,{contentType:resourceFile.type||'application/octet-stream'})
    if(error)throw error
   }
   const {error}=await supabase.from('learning_resources').insert({title:form.title.trim(),description:form.description.trim(),category:form.category,licence:form.licence.trim(),resource_url:form.resource_url.trim()||null,file_path,submitted_by:uid,status:'pending'})
   if(error)throw error
   await audit('learning_material_submitted','learning_resources')
   setNotice('Reading material submitted for review.')
   setForm({title:'',description:'',category:PILLARS[0],licence:'',resource_url:''});setResourceFile(null)
  }catch(err){setNotice(err.message)}
  setLoading(false)
 }

 async function deletePublishedQuiz(quiz){
  if(!canQuizManagement)return
  if(!window.confirm(`Permanently delete "${quiz.title}" and its questions? This cannot be undone.`))return
  setLoading(true)
  setNotice('Deletion started. Contacting the database...')
  try{
   const {data:deletedQuestions,error:questionError}=await supabase
    .from('quiz_questions')
    .delete()
    .eq('quiz_id',quiz.id)
    .select('id')
   if(questionError)throw new Error('Question deletion failed: '+questionError.message)

   const {data:deletedQuiz,error}=await supabase
    .from('quizzes')
    .delete()
    .eq('id',quiz.id)
    .select('id')
   if(error)throw new Error('Quiz deletion failed: '+error.message)

   if(!deletedQuiz?.length){
    setNotice('Quiz was NOT deleted. Supabase affected zero quiz rows. The quizzes DELETE permission (RLS) may be blocking this account.')
    return
   }

   await audit('published_quiz_deleted','quizzes',quiz.id,{title:quiz.title})
   setNotice(`Quiz deleted successfully. ${deletedQuestions?.length||0} question row(s) deleted.`)
   await loadPublishedQuizzes()
  }catch(err){
   setNotice('Deletion failed: '+(err?.message||String(err)))
  }finally{
   setLoading(false)
  }
 }
 async function reviewQuiz(item,approve){
  setLoading(true);setNotice('')
  if(approve){
   const {error}=await supabase.rpc('publish_quiz_submission',{p_submission_id:item.id})
   if(error)setNotice(error.message)
   else{setNotice('Quiz submission published successfully.');await audit('quiz_submission_published','quiz_submissions',item.id)}
  }else{
   const note=(quizNote[item.id]||'').trim()
   if(!note){setNotice('Provide a reason for rejection.');setLoading(false);return}
   const now=new Date().toISOString()
   const {error}=await supabase.from('quiz_submissions').update({status:'rejected',admin_feedback:note,reviewed_by:uid,reviewed_at:now,updated_at:now}).eq('id',item.id)
   if(error)setNotice(error.message)
   else{setNotice('Quiz submission rejected.');await audit('quiz_submission_rejected','quiz_submissions',item.id,{reason:note})}
  }
  await loadQuizzes();setLoading(false)
 }
 function stationPrefix(country,city){
  const cityCode=city.toUpperCase().replace(/[^A-Z]/g,'').slice(0,3)||'GEN'
  return `ECO-${COUNTRIES[country]||'XX'}-${cityCode}`
 }
 async function createStation(e){
  e.preventDefault()
  const f=stationForm
  if(!f.station_name.trim()||!f.region.trim()||!f.city.trim()||!f.address.trim()||!f.accepted_materials.length){setNotice('Complete the station name, region, city, address and accepted materials.');return}
  setLoading(true);setNotice('')
  try{
   const prefix=stationPrefix(f.country,f.city)
   const {data:existing,error:readError}=await supabase.from('collection_stations').select('station_code').like('station_code',`${prefix}-%`)
   if(readError)throw readError
   const numbers=(existing||[]).map(x=>Number(x.station_code?.split('-').at(-1))).filter(Number.isFinite)
   const station_code=`${prefix}-${String(Math.max(0,...numbers)+1).padStart(4,'0')}`
   const payload={station_code,station_name:f.station_name.trim(),country:f.country,country_code:COUNTRIES[f.country]||'XX',region:f.region.trim(),city:f.city.trim(),address:f.address.trim(),capacity_kg:Number(f.capacity_kg),accepted_materials:f.accepted_materials,station_type:f.station_type,is_active:true,qr_code:station_code,qr_enabled:true,sensor_enabled:false,sensor_status:'not_installed',fill_level:0}
   if(f.latitude!=='')payload.latitude=Number(f.latitude)
   if(f.longitude!=='')payload.longitude=Number(f.longitude)
   const {error}=await supabase.from('collection_stations').insert(payload)
   if(error)throw error
   await audit('station_added','collection_stations',station_code)
   setNotice(`Station registered successfully: ${station_code}`);await loadStations()
  }catch(err){setNotice(`Station registration failed: ${err.message}`)}
  setLoading(false)
 }
 async function toggleStation(station){
  if(!primary){setNotice('Only the Primary Super Admin can activate or deactivate stations.');return}
  setLoading(true)
  const {error}=await supabase.from('collection_stations').update({is_active:!station.is_active}).eq('station_code',station.station_code)
  if(error)setNotice(error.message)
  else{await audit(station.is_active?'station_deactivated':'station_activated','collection_stations',station.station_code);setNotice('Station status updated.');await loadStations()}
  setLoading(false)
 }
 if(!uid)return <main className="admin-studio"><h2>Admin Studio</h2><p>Please sign in.</p></main>
 if(!permitted)return <main className="admin-studio"><h2>Admin Studio</h2><p className="admin-denied">Access denied. Administrative permissions are required. Super Admin access requires the configured Primary Super Admin account.</p></main>
 const sections=['Platform Overview',...(canRoles?['Member Role Management']:[]),...(canContent?['Learning Materials']:[]),...(canQuizManagement?['Quiz Management']:[]),...(canStations?['Node Station Management']:[]),...(primary?['Feature Management']:[]),'Administrative Activity']
 const filtered=members.filter(m=>[m.full_name,m.username,m.email].join(' ').toLowerCase().includes(search.toLowerCase()))
 return <main className="admin-studio">
  <header className="admin-hero"><h2>⚙️ Admin Studio</h2><p>Central administration and operational management for EcoLoop Node.</p><strong>Welcome, {profile?.full_name||profile?.username||'EcoLoop Administrator'}</strong><small>Your account role: {ROLE_LABELS[role]||role}</small></header>
  {notice&&<div className="admin-notice">{notice}<button onClick={()=>setNotice('')}>×</button></div>}
  <nav className="admin-nav">{sections.map(s=><button key={s} className={section===s?'active':''} onClick={()=>setSection(s)}>{s}</button>)}</nav>
  {section==='Platform Overview'&&<section><h3>Platform Overview</h3><div className="admin-metrics">{metrics.map(([name,value])=><article key={name}><small>{name}</small><strong>{value}</strong></article>)}</div><h3>Administrative Authority</h3><p>Your account role: <b>{ROLE_LABELS[role]||role}</b></p><p>Administrative actions are subject to the platform role hierarchy and database security policies.</p></section>}
  {section==='Member Role Management'&&canRoles&&<section><h3>Member Role Management</h3><input className="admin-search" placeholder="Search by name, username or email..." value={search} onChange={e=>setSearch(e.target.value)}/><label>Select an account<select value={target} onChange={e=>{setTarget(e.target.value);const m=members.find(x=>x.id===e.target.value);setNewRole(m?.role||'user')}}><option value="">Choose member</option>{filtered.map(m=><option key={m.id} value={m.id}>{m.full_name||m.username||'Unnamed Member'} — {ROLE_LABELS[m.role]||m.role} — {String(m.id).slice(0,8)}</option>)}</select></label>{members.filter(m=>m.id===target).map(m=><article className="admin-card" key={m.id}><p><b>Name:</b> {m.full_name||m.username}</p><p><b>Username:</b> {m.username||'Not available'}</p><p><b>Email:</b> {m.email||'Not available'}</p><p><b>Current role:</b> {ROLE_LABELS[m.role]||m.role}</p>{m.id===uid||m.is_primary_super_admin||m.id===profile?.primary_super_admin_id?<p>Protected account. Role changes are disabled.</p>:<><label>Assign account role<select value={newRole} onChange={e=>setNewRole(e.target.value)}>{(primary?['user','admin','super_user']:['user','admin']).map(r=><option key={r} value={r}>{ROLE_LABELS[r]}</option>)}</select></label><button className="admin-primary" disabled={loading||newRole===m.role} onClick={changeRole}>Save Role Changes</button></>}</article>)}</section>}
  {section==='Learning Materials'&&canContent&&<section><h3>Learning Materials</h3><h4>Pending Submissions</h4>{materials.length?materials.map(m=><article className="admin-card" key={m.id}><h4>{m.title||'Untitled Material'}</h4><p>{m.description}</p><p>Category: {m.category||'Uncategorised'} · Licence: {m.licence||'Not specified'}</p><p>Submitted by: {m.submitted_by||'Unknown'}</p>{m.resource_url&&<a href={m.resource_url} target="_blank" rel="noreferrer">Open resource</a>}{m.file_path&&<p>File path: {m.file_path}</p>}<div className="admin-actions"><button disabled={loading} onClick={()=>reviewMaterial(m,'approved')}>Approve</button><button disabled={loading} onClick={()=>reviewMaterial(m,'rejected')}>Reject</button></div></article>):<p>There are no pending reading materials.</p>}<div className="admin-card"><h4>Add Reading Material</h4><p>Submit a PDF or an external learning-resource link for review.</p><form onSubmit={submitMaterial}><label>Material title<input required value={form.title} onChange={e=>setForm({...form,title:e.target.value})}/></label><label>Description<textarea value={form.description} onChange={e=>setForm({...form,description:e.target.value})}/></label><label>Learning category<select value={form.category} onChange={e=>setForm({...form,category:e.target.value})}>{PILLARS.map(x=><option key={x}>{x}</option>)}</select></label><label>Resource licence<input required value={form.licence} onChange={e=>setForm({...form,licence:e.target.value})} placeholder="Creative Commons, Open Access..."/></label><label>External resource URL (optional)<input type="url" value={form.resource_url} onChange={e=>setForm({...form,resource_url:e.target.value})}/></label><label>Upload reading material (optional)<input type="file" accept=".pdf,.doc,.docx,.ppt,.pptx" onChange={e=>setResourceFile(e.target.files?.[0]||null)}/></label><button className="admin-primary" disabled={loading}>Submit Reading Material</button></form></div></section>}
  {section==='Quiz Management'&&canQuizManagement&&<section><h3>Quiz Management</h3><p>Questions submitted by members are reviewed through the original quiz workflow.</p>{!canQuizManagement?<p>You do not have permission to manage quizzes.</p>:submissions.length?submissions.map(item=><article className="admin-card" key={item.id}><h4>{item.title||'Untitled Quiz Submission'}</h4><p>{item.description}</p><p>Pillar: {item.category} · Difficulty: {item.difficulty} · Submitted by: {item.user_id}</p>{(Array.isArray(item.questions)?item.questions:[]).map((q,i)=><div key={i}><hr/><b>Question {i+1}: {q.question_text}</b>{['a','b','c','d'].map(k=><p key={k}>{k.toUpperCase()}: {q[`option_${k}`]}</p>)}<p>Correct option: {q.correct_option}</p><p>Explanation: {q.explanation}</p></div>)}{canQuizManagement&&<><label>Review note<textarea value={quizNote[item.id]||''} onChange={e=>setQuizNote(old=>({...old,[item.id]:e.target.value}))}/></label><div className="admin-actions"><button disabled={loading} onClick={()=>reviewQuiz(item,true)}>Approve and Publish</button><button disabled={loading} onClick={()=>reviewQuiz(item,false)}>Reject Submission</button></div></>}</article>):<p>There are no pending quiz submissions.</p>}</section>}
  {section==='Node Station Management'&&canStations&&<section><h3>EcoLoop Node Station Management</h3><div className="admin-card"><h4>Register Station</h4><form onSubmit={createStation}><label>Station Name<input required value={stationForm.station_name} onChange={e=>change('station_name',e.target.value)}/></label><label>Station Type<select value={stationForm.station_type} onChange={e=>change('station_type',e.target.value)}>{['EcoLoop-owned','Partner station','Community collection point'].map(x=><option key={x}>{x}</option>)}</select></label><label>Country<select value={stationForm.country} onChange={e=>change('country',e.target.value)}>{Object.keys(COUNTRIES).map(x=><option key={x}>{x}</option>)}</select></label>{['region','city','address'].map(k=><label key={k}>{k==='region'?'Region / Province':k==='city'?'City':'Physical Address'}{k==='address'?<textarea required value={stationForm[k]} onChange={e=>change(k,e.target.value)}/>:<input required value={stationForm[k]} onChange={e=>change(k,e.target.value)}/>}</label>)}<label>Maximum Capacity (kg)<input type="number" min="1" required value={stationForm.capacity_kg} onChange={e=>change('capacity_kg',e.target.value)}/></label><fieldset><legend>Accepted Materials</legend>{MATERIALS.map(m=><label className="admin-check" key={m}><input type="checkbox" checked={stationForm.accepted_materials.includes(m)} onChange={e=>change('accepted_materials',e.target.checked?[...stationForm.accepted_materials,m]:stationForm.accepted_materials.filter(x=>x!==m))}/>{m}</label>)}</fieldset><label>Latitude (optional)<input type="number" min="-90" max="90" step="any" value={stationForm.latitude} onChange={e=>change('latitude',e.target.value)}/></label><label>Longitude (optional)<input type="number" min="-180" max="180" step="any" value={stationForm.longitude} onChange={e=>change('longitude',e.target.value)}/></label><button className="admin-primary" disabled={loading}>Register Station</button></form></div><h4>Existing Stations</h4><div className="admin-metrics"><article><small>Total Stations</small><strong>{stations.length}</strong></article><article><small>Active Stations</small><strong>{stations.filter(s=>s.is_active).length}</strong></article><article><small>Inactive Stations</small><strong>{stations.filter(s=>!s.is_active).length}</strong></article></div>{stations.map(s=><article className="admin-card" key={s.station_code}><h4>{s.station_name} — {s.station_code}</h4><p>Country: {s.country} · Region: {s.region} · City: {s.city}</p><p>Address: {s.address}</p><p>Type: {s.station_type} · Capacity: {s.capacity_kg} kg</p><p>Accepted Materials: {(s.accepted_materials||[]).join(', ')}</p><p>Status: {s.is_active?'Active':'Inactive'} · QR Enabled: {s.qr_enabled?'Yes':'No'} · Sensor: {s.sensor_status||'not_installed'}</p>{primary&&<button disabled={loading} onClick={()=>toggleStation(s)}>{s.is_active?'Deactivate Station':'Activate Station'}</button>}</article>)}</section>}
  {section==='Feature Management'&&primary&&<section>
   <h3>Feature Management</h3>
   <p>Only the Primary Super Admin can activate or deactivate platform features.</p>
   {featureLoading&&<p>Loading feature settings...</p>}
   {!featureLoading&&featureSettings.length===0&&<p>No feature records found or database access was denied.</p>}
   {featureSettings.map(f=><article className="admin-card" key={f.feature_key}>
    <h4>{f.feature_name||f.feature_key}</h4>
    <p>Status: <b>{f.is_active?'Active':'Inactive'}</b></p>
    <label>Maintenance message<textarea value={featureMessages[f.feature_key]??''} onChange={e=>setFeatureMessages(old=>({...old,[f.feature_key]:e.target.value}))}/></label>
    <div className="admin-actions">
     <button disabled={featureLoading} onClick={()=>saveFeature(f)}>Save Message</button>
     <button disabled={featureLoading} onClick={()=>toggleFeature(f)}>{f.is_active?'Deactivate Feature':'Activate Feature'}</button>
    </div>
   </article>)}
  </section>}

  {section==='Quiz Management'&&canQuizManagement&&<section>
   <h3>Published Quiz Management</h3>
   <p>Manage quizzes currently available in EcoLoop.</p>
   {publishedQuizzes.length===0?<p>No published quizzes found.</p>:publishedQuizzes.map(quiz=><article className="admin-card" key={quiz.id}>
    <h4>{quiz.title}</h4>
    <p>{quiz.category} · {quiz.difficulty} · {quiz.is_active?'Active':'Inactive'}</p>
    <button disabled={loading} onClick={()=>deletePublishedQuiz(quiz)}>Delete Quiz</button>
   </article>)}
  </section>}
  {section==='Administrative Activity'&&<section><h3>Administrative Activity</h3><p>{auditMessage}</p></section>}
 </main>
}
