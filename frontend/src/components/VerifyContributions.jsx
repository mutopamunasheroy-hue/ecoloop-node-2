import {useEffect,useState} from 'react'
import {supabase} from '../lib/supabase'

export default function VerifyContributions({user,role}){
 const [items,setItems]=useState([])
 const [busy,setBusy]=useState('')
 const [message,setMessage]=useState('')
 const [loading,setLoading]=useState(true)
 const allowed=['admin','super_admin','super_user'].includes(String(role||'').toLowerCase())
 async function load(){
  setLoading(true)
  const {data,error}=await supabase.from('waste_contributions').select('*').eq('verification_status','pending').order('submitted_at',{ascending:true})
  if(error)setMessage(error.message)
  else setItems(data||[])
  setLoading(false)
 }
 useEffect(()=>{if(allowed)load();else setLoading(false)},[allowed])
 async function approve(item){
  setBusy(item.id);setMessage('')
  const {data,error}=await supabase.from('waste_contributions').update({verification_status:'verified'}).eq('id',item.id).eq('verification_status','pending').select('id')
  if(error){setMessage(error.message);setBusy('');return}
  if(!data?.length){setMessage('No contribution was updated. It may already have been reviewed.');setBusy('');await load();return}
  const {error:pointsError}=await supabase.rpc('award_ecoloop_points',{
   p_user_id:String(item.user_id),p_points:1,p_activity_type:'waste_contribution',
   p_description:`Verified waste contribution: ${item.material_type} (${item.weight} kg)`,
   p_contribution_id:String(item.id),p_quiz_attempt_id:null,p_group_id:null
  })
  if(pointsError)setMessage(`Contribution approved, but points could not be awarded: ${pointsError.message}`)
  else setMessage('Contribution approved and 1 point awarded.')
  setBusy('');await load()
 }
 if(!allowed)return <section className="admin-card">Administrator permissions are required.</section>
 return <section className="admin-studio"><h2>Verify Contributions</h2><p>Review and verify community waste contributions.</p>{message&&<p className="admin-notice">{message}</p>}{loading?<p>Loading pending contributions...</p>:!items.length?<p>There are no pending contributions to review.</p>:<><p><b>{items.length} contribution(s)</b> are awaiting review.</p>{items.map(item=><article className="admin-card" key={item.id}><p><b>Contribution ID:</b> {item.id}</p><p><b>User:</b> {item.user_id||'N/A'}</p><p><b>Station:</b> {item.station_code||'N/A'}</p><p><b>Material:</b> {item.material_type||'N/A'}</p><p><b>Weight:</b> {item.weight||0} kg</p><p><b>Submitted:</b> {item.submitted_at||'N/A'}</p><button className="admin-primary" disabled={!!busy} onClick={()=>approve(item)}>{busy===item.id?'Processing...':'Approve and Award 1 Point'}</button></article>)}</>}</section>
}
