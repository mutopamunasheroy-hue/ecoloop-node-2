import { useEffect, useState } from 'react'
import { supabase } from '../lib/supabase'
import './CollectionStations.css'

const COUNTRIES={Zimbabwe:'ZW','South Africa':'ZA',Botswana:'BW',Zambia:'ZM',Kenya:'KE',Nigeria:'NG',Ghana:'GH','United States':'US','United Kingdom':'GB',Canada:'CA',Australia:'AU',Other:'XX'}
const MATERIALS=['Plastic','Paper','Metal','Glass','Organic','Electronic','Textiles','Other']
const TYPES=['EcoLoop-owned','Partner station','Community collection point']

function qrUrl(code){return `https://api.qrserver.com/v1/create-qr-code/?size=300x300&format=png&data=${encodeURIComponent(`ECOLOOP-STATION:${code}`)}`}
function StationCard({station,isAdmin,onToggle}){
  const code=station.station_code
  return <article className="station-card">
    <div className="station-card-top"><div><h3>{station.station_name||'Unnamed Station'}</h3><code>{code}</code></div><span className={`station-status ${station.is_active?'active':'inactive'}`}>{station.is_active?'Active':'Inactive'}</span></div>
    <p><strong>Location:</strong> {[station.city,station.region,station.country].filter(Boolean).join(', ')}</p>
    <p><strong>Address:</strong> {station.address||'Not provided'}</p>
    <p><strong>Station Type:</strong> {station.station_type||'Not specified'}</p>
    <p><strong>Capacity:</strong> {station.capacity_kg||0} kg</p>
    <p><strong>Accepted Materials:</strong> {(station.accepted_materials||[]).join(', ')||'Not specified'}</p>
    <p><strong>Sensor:</strong> {station.sensor_status==='connected'?'Connected':station.sensor_status==='offline'?'Offline':'Not installed'}</p>
    <p><strong>Fill Level:</strong> {station.fill_level??0}%</p>
    {station.qr_enabled&&code&&<details className="station-qr"><summary>View Station QR Code</summary><img src={qrUrl(code)} alt={`QR code identifying ${code}`}/><a href={qrUrl(code)} download={`${code}_QR.png`} target="_blank" rel="noreferrer">Download Station QR Code</a><small>This QR identifies the station only. It does not authorise or verify a waste contribution.</small></details>}
    {isAdmin&&<button className={station.is_active?'station-danger':'station-primary'} onClick={()=>onToggle(station)}>{station.is_active?'Deactivate Station':'Activate Station'}</button>}
  </article>
}

export default function CollectionStations({user,role=user?.role||'user'}){
  const isAdmin=['admin','super_admin'].includes(String(role).toLowerCase())
  const [stations,setStations]=useState([])
  const [records,setRecords]=useState([])
  const [recordError,setRecordError]=useState('')
  const [loading,setLoading]=useState(true)
  const [error,setError]=useState('')
  const [notice,setNotice]=useState('')
  const [search,setSearch]=useState('')
  const [status,setStatus]=useState('All Stations')
  const [form,setForm]=useState({station_name:'',station_type:TYPES[0],country:'Zimbabwe',region:'',city:'',address:'',capacity_kg:'500',accepted_materials:[],addCoordinates:false,latitude:'',longitude:''})
  const [saving,setSaving]=useState(false)

  async function load(){
    setLoading(true)
    const [stationResult,recordResult]=await Promise.all([
      supabase.from('collection_stations').select('*').order('created_at',{ascending:false}),
      supabase.from('collection_records').select('*').order('created_at',{ascending:false}).limit(50)
    ])
    if(stationResult.error)setError(stationResult.error.message)
    else{setStations(stationResult.data||[]);setError('')}
    if(recordResult.error){
      setRecords([])
      setRecordError(recordResult.error.message)
    }else{
      setRecords(recordResult.data||[])
      setRecordError('')
    }
    setLoading(false)
  }
  useEffect(()=>{load()},[])

  function change(key,value){setForm(old=>({...old,[key]:value}))}
  function toggleMaterial(material){change('accepted_materials',form.accepted_materials.includes(material)?form.accepted_materials.filter(x=>x!==material):[...form.accepted_materials,material])}

  async function createStation(e){
    e.preventDefault()
    if(!form.station_name.trim()||!form.city.trim()||!form.region.trim()||!form.address.trim()||!form.accepted_materials.length){setNotice('Complete the station name, city, region, address and accepted materials.');return}
    if(form.addCoordinates){
      const lat=Number(form.latitude),lon=Number(form.longitude)
      if(form.latitude===''||form.longitude===''||!Number.isFinite(lat)||!Number.isFinite(lon)||lat< -90||lat>90||lon< -180||lon>180){setNotice('Enter valid GPS coordinates.');return}
    }
    setSaving(true);setNotice('')
    try{
      const countryCode=COUNTRIES[form.country]||'XX'
      const cityCode=form.city.toUpperCase().replace(/[^A-Z]/g,'').slice(0,3)||'GEN'
      const prefix=`ECO-${countryCode}-${cityCode}`
      const {data:existing,error:lookupError}=await supabase.from('collection_stations').select('station_code').like('station_code',`${prefix}-%`)
      if(lookupError)throw lookupError
      const numbers=(existing||[]).map(x=>Number(String(x.station_code||'').split('-').pop())).filter(Number.isInteger)
      const stationCode=`${prefix}-${String(Math.max(0,...numbers)+1).padStart(4,'0')}`
      const record={
        station_code:stationCode,station_name:form.station_name.trim(),country:form.country,country_code:countryCode,
        region:form.region.trim(),city:form.city.trim(),address:form.address.trim(),capacity_kg:Number(form.capacity_kg),
        accepted_materials:form.accepted_materials,station_type:form.station_type,is_active:true,
        qr_code:stationCode,qr_enabled:true,sensor_enabled:false,sensor_status:'not_installed',fill_level:0
      }
      if(form.addCoordinates){record.latitude=Number(form.latitude);record.longitude=Number(form.longitude)}
      const {error}=await supabase.from('collection_stations').insert(record)
      if(error)throw error
      setNotice(`Station registered successfully: ${stationCode}`)
      setForm({station_name:'',station_type:TYPES[0],country:'Zimbabwe',region:'',city:'',address:'',capacity_kg:'500',accepted_materials:[],addCoordinates:false,latitude:'',longitude:''})
      await load()
    }catch(err){setNotice(`Station registration failed: ${err.message}`)}
    finally{setSaving(false)}
  }

  async function toggleStation(station){
    const next=!station.is_active
    if(!window.confirm(`${next?'Activate':'Deactivate'} ${station.station_name}?`))return
    const {error}=await supabase.from('collection_stations').update({is_active:next}).eq('station_code',station.station_code)
    if(error)setNotice(error.message)
    else{setNotice('Station status updated.');await load()}
  }

  const active=stations.filter(x=>x.is_active===true).length
  const filtered=stations.filter(x=>{
    if(status==='Active Only'&&!x.is_active)return false
    if(status==='Inactive Only'&&x.is_active)return false
    const term=search.toLowerCase()
    return [x.station_name,x.station_code,x.country,x.city,x.region].some(v=>String(v||'').toLowerCase().includes(term))
  })

  return <main className="collection-stations">
    <header className="stations-hero"><h2>♻️ Collection Stations</h2><p>Discover and manage EcoLoop collection points worldwide.</p></header>
    {notice&&<div className="stations-notice">{notice}<button onClick={()=>setNotice('')}>×</button></div>}
    {error&&<div className="stations-error">Could not load collection stations: {error}</div>}
    <div className="stations-stats"><div><strong>{stations.length}</strong><span>Total Stations</span></div><div><strong>{active}</strong><span>Active Stations</span></div><div><strong>{stations.length-active}</strong><span>Inactive Stations</span></div></div>
    <button className="stations-refresh" onClick={load}>↻ Refresh Stations</button>

    {isAdmin&&<section className="stations-register">
      <h3>Register New Station</h3>
      <details><summary>Create Collection Station</summary>
        <form onSubmit={createStation}>
          <label>Station Name<input required value={form.station_name} onChange={e=>change('station_name',e.target.value)} placeholder="Community Recycling Centre"/></label>
          <label>Station Type<select value={form.station_type} onChange={e=>change('station_type',e.target.value)}>{TYPES.map(x=><option key={x}>{x}</option>)}</select></label>
          <label>Country<select value={form.country} onChange={e=>change('country',e.target.value)}>{Object.keys(COUNTRIES).map(x=><option key={x}>{x}</option>)}</select></label>
          <label>State / Province / Region<input required value={form.region} onChange={e=>change('region',e.target.value)}/></label>
          <label>City<input required value={form.city} onChange={e=>change('city',e.target.value)}/></label>
          <label>Physical Address<textarea required rows={3} value={form.address} onChange={e=>change('address',e.target.value)}/></label>
          <label>Maximum Capacity (kg)<input type="number" min="1" step="1" required value={form.capacity_kg} onChange={e=>change('capacity_kg',e.target.value)}/></label>
          <fieldset><legend>Accepted Materials</legend>{MATERIALS.map(x=><label className="station-check" key={x}><input type="checkbox" checked={form.accepted_materials.includes(x)} onChange={()=>toggleMaterial(x)}/>{x}</label>)}</fieldset>
          <label className="station-check"><input type="checkbox" checked={form.addCoordinates} onChange={e=>change('addCoordinates',e.target.checked)}/> Add GPS coordinates</label>
          {form.addCoordinates&&<div className="station-coordinates"><label>Latitude<input type="number" min="-90" max="90" step="0.000001" value={form.latitude} onChange={e=>change('latitude',e.target.value)}/></label><label>Longitude<input type="number" min="-180" max="180" step="0.000001" value={form.longitude} onChange={e=>change('longitude',e.target.value)}/></label></div>}
          <button className="station-primary" type="submit" disabled={saving}>{saving?'Registering...':'Register Station'}</button>
        </form>
      </details>
    </section>}

    <section className="stations-directory">
      <div className="stations-heading"><h3>📦 Collection Records</h3><button onClick={load}>Refresh Records</button></div>
      <p>Latest collection activity recorded across EcoLoop stations.</p>
      {recordError ? (
        <p className="stations-error">Collection records are not available through your current access: {recordError}</p>
      ) : records.length ? (
        <div style={{overflowX:'auto'}}>
          <table style={{width:'100%',borderCollapse:'collapse'}}>
            <thead><tr>
              <th style={{textAlign:'left',padding:8}}>Station</th>
              <th style={{textAlign:'left',padding:8}}>Material</th>
              <th style={{textAlign:'right',padding:8}}>Weight (kg)</th>
              <th style={{textAlign:'left',padding:8}}>Date</th>
            </tr></thead>
            <tbody>{records.map((record,index)=>(
              <tr key={record.id||index}>
                <td style={{padding:8}}>{record.station_code||record.station_name||'N/A'}</td>
                <td style={{padding:8}}>{record.material_type||record.material||'N/A'}</td>
                <td style={{padding:8,textAlign:'right'}}>{record.weight??record.quantity??0}</td>
                <td style={{padding:8}}>{record.created_at||record.collected_at||'N/A'}</td>
              </tr>
            ))}</tbody>
          </table>
        </div>
      ) : <p className="stations-empty">No collection records are available yet.</p>}
    </section>

    <section className="stations-directory">
      <div className="stations-heading"><h3>Registered Stations</h3><button onClick={load}>Refresh</button></div>
      <label>Search by station, city or country<input value={search} onChange={e=>setSearch(e.target.value)} placeholder="Search stations..."/></label>
      <label>Filter Stations<select value={status} onChange={e=>setStatus(e.target.value)}><option>All Stations</option><option>Active Only</option><option>Inactive Only</option></select></label>
      {loading?<p>Loading collection stations...</p>:!filtered.length?<p className="stations-empty">No matching collection stations found.</p>:<div className="stations-grid">{filtered.map(station=><StationCard key={station.id||station.station_code} station={station} isAdmin={isAdmin} onToggle={toggleStation}/>)}</div>}
    </section>
    <footer className="stations-footer">EcoLoop Node · Powered by Next Gen Impact Hub (NGIH)</footer>
  </main>
}
