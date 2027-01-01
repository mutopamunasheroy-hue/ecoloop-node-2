import {useEffect,useState} from 'react'
import {supabase} from '../lib/supabase'

const MATERIAL_TYPES=['Plastic','Paper','Metal','Glass','Organic','Electronic']

export default function WasteContribution(){
 const [stations,setStations]=useState([])
 const [station,setStation]=useState('')
 const [material,setMaterial]=useState('Plastic')
 const [weight,setWeight]=useState('1.00')
 const [loading,setLoading]=useState(true)
 const [saving,setSaving]=useState(false)
 const [message,setMessage]=useState('')
 const [saved,setSaved]=useState(null)

 useEffect(()=>{
  let active=true
  async function load(){
   const [{data:auth},{data,error}]=await Promise.all([
    supabase.auth.getUser(),
    supabase.from('collection_stations').select('*').order('station_code')
   ])
   if(!active)return
   if(error)setMessage('Collection stations could not be loaded.')
   else{
    const available=data||[]
    setStations(available)
    const params=new URLSearchParams(window.location.search)
    const requested=params.get('station')
    setStation(available.some(s=>s.station_code===requested)?requested:available[0]?.station_code||'')
   }
   if(!auth?.user)setMessage('Please log in to record a waste contribution.')
   setLoading(false)
  }
  load()
  return()=>{active=false}
 },[])

 async function submit(e){
  e.preventDefault()
  setMessage('')
  const {data:auth}=await supabase.auth.getUser()
  if(!auth?.user){setMessage('Please log in to submit a contribution.');return}
  const amount=Number(weight)
  if(!station){setMessage('Please select a collection station.');return}
  if(!Number.isFinite(amount)||amount<0.01||amount>10000){setMessage('Enter a weight between 0.01 and 10,000 kg.');return}
  setSaving(true)
  const contribution={
   user_id:auth.user.id,
   station_code:station,
   material_type:material,
   weight:amount
  }
  const {data,error}=await supabase.from('waste_contributions').insert(contribution).select('*').single()
  if(error)setMessage('Contribution submission failed: '+error.message)
  else{
   setSaved({...contribution,id:data?.id,status:'Pending verification'})
   setMessage('♻️ Waste contributed successfully!')
  }
  setSaving(false)
 }

 const panel={background:'var(--card-background,#fff)',border:'1px solid #dce8df',borderRadius:14,padding:18,marginTop:14}
 const field={width:'100%',padding:12,border:'1px solid #cbd8ce',borderRadius:9,background:'var(--input-background,#fff)',color:'var(--text-color,inherit)',fontSize:16,marginTop:7}
 return <main style={{padding:'8px 0'}}>
  <h1>♻️ Record Waste</h1>
  <p>Record your recyclable waste contribution and help us measure environmental impact.</p>
  <section style={panel}>
   <h2 style={{color:'#16834A'}}>Contribution Details</h2>
   <p>Please provide accurate information about the waste you are contributing.</p>
   {loading?<p>Loading collection stations...</p>:stations.length===0?<p>There are currently no registered collection stations.</p>:<form onSubmit={submit}>
    <label style={{display:'block',fontWeight:650,marginTop:15}}>Collection Station
     <select required value={station} onChange={e=>setStation(e.target.value)} style={field}>
      {stations.map(s=><option key={s.station_code} value={s.station_code}>{s.station_code} — {s.station_name}</option>)}
     </select>
    </label>
    <label style={{display:'block',fontWeight:650,marginTop:15}}>Material Type
     <select value={material} onChange={e=>setMaterial(e.target.value)} style={field}>
      {MATERIAL_TYPES.map(m=><option key={m}>{m}</option>)}
     </select>
    </label>
    <label style={{display:'block',fontWeight:650,marginTop:15}}>Weight (kg)
     <input type="number" min="0.01" max="10000" step="0.1" required value={weight} onChange={e=>setWeight(e.target.value)} style={field}/>
    </label>
    <button type="submit" disabled={saving} style={{width:'100%',padding:14,marginTop:20,border:0,borderRadius:10,background:'#16834A',color:'#fff',fontWeight:800,fontSize:16,opacity:saving?.65:1}}>
     {saving?'Submitting...':'Submit Contribution'}
    </button>
   </form>}
   {message&&<p role="status" style={{marginTop:15,fontWeight:650}}>{message}</p>}
   {saved&&<div style={{...panel,background:'#eff8f0'}}>
    <h3>Contribution Summary</h3>
    <p><b>Collection Station:</b> {saved.station_code}</p>
    <p><b>Material:</b> {saved.material_type}</p>
    <p><b>Weight:</b> {saved.weight} kg</p>
    <p><b>Status:</b> Pending verification</p>
    <p>Your contribution will be included in environmental impact figures after verification.</p>
   </div>}
  </section>
 </main>
}
