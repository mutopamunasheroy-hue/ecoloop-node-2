import {useEffect,useState} from 'react'
import {supabase} from '../lib/supabase'

export default function EnvironmentalImpact(){
 const [rows,setRows]=useState([])
 const [loading,setLoading]=useState(true)
 const [error,setError]=useState('')
 useEffect(()=>{
  let active=true
  async function load(){
   const {data,error}=await supabase.from('waste_contributions').select('material_type,weight,points,submitted_at').eq('verification_status','verified')
   if(!active)return
   if(error)setError('Environmental impact information could not be loaded.')
   else setRows(data||[])
   setLoading(false)
  }
  load()
  return()=>{active=false}
 },[])
 const weight=rows.reduce((s,r)=>s+Number(r.weight||0),0)
 const points=rows.reduce((s,r)=>s+Number(r.points||0),0)
 const materials={}
 rows.forEach(r=>{const m=r.material_type||'Other';materials[m]=(materials[m]||0)+Number(r.weight||0)})
 const breakdown=Object.entries(materials).sort((a,b)=>b[1]-a[1])
 const card={background:'#fff',border:'1px solid #dce8df',borderRadius:14,padding:18,boxShadow:'0 2px 8px rgba(0,0,0,.04)'}
 const heading={color:'#16834A',fontWeight:800,marginBottom:12}
 return <main style={{padding:'8px 0',color:'var(--text-color,#26352b)'}}>
  <h1>🌍 Environmental Impact</h1>
  <p>Explore the measurable environmental contributions recorded through EcoLoop Node.</p>
  {loading?<p>Loading verified environmental records...</p>:error?<p role="alert">{error}</p>:!rows.length?<p style={card}>No verified contributions have been recorded yet. The environmental dashboard will grow as contributions are verified.</p>:<>
   <h2 style={heading}>Community Impact Overview</h2>
   <div style={{display:'grid',gridTemplateColumns:'repeat(auto-fit,minmax(145px,1fr))',gap:12}}>
    {[
     ['Verified Waste',`${weight.toLocaleString(undefined,{minimumFractionDigits:2,maximumFractionDigits:2})} kg`],
     ['Verified Contributions',rows.length],
     ['Material Categories',breakdown.length],
     ['Points Awarded',points]
    ].map(([label,value])=><article key={label} style={card}><div style={{fontSize:13,opacity:.75}}>{label}</div><strong style={{display:'block',fontSize:23,color:'#16834A',marginTop:8}}>{value}</strong></article>)}
   </div>
   <hr style={{margin:'24px 0',borderColor:'#dce8df'}}/>
   <h2 style={heading}>Waste by Material Type</h2>
   <div style={card}>
    {breakdown.map(([name,value])=><div key={name} style={{marginBottom:15}}>
     <div style={{display:'flex',justifyContent:'space-between',gap:8,marginBottom:5}}><strong>{name}</strong><span>{value.toFixed(2)} kg</span></div>
     <div style={{height:12,background:'#e8efe9',borderRadius:10,overflow:'hidden'}}><div style={{height:'100%',width:`${weight?value/weight*100:0}%`,background:'#16834A',borderRadius:10}}/></div>
    </div>)}
   </div>
   <div style={{overflowX:'auto',marginTop:12}}>
    <table style={{width:'100%',borderCollapse:'collapse',background:'var(--card-background,#fff)'}}>
     <thead><tr>{['Material','Weight (kg)'].map(x=><th key={x} style={{textAlign:'left',padding:11,borderBottom:'2px solid #dce8df'}}>{x}</th>)}</tr></thead>
     <tbody>{breakdown.map(([name,value])=><tr key={name}><td style={{padding:11,borderBottom:'1px solid #e5ece6'}}>{name}</td><td style={{padding:11,borderBottom:'1px solid #e5ece6'}}>{value.toFixed(2)}</td></tr>)}</tbody>
    </table>
   </div>
   <hr style={{margin:'24px 0',borderColor:'#dce8df'}}/>
   <h2 style={heading}>Verified Contribution Records</h2>
   <div style={{overflowX:'auto'}}>
    <table style={{width:'100%',borderCollapse:'collapse',background:'var(--card-background,#fff)'}}>
     <thead><tr>{['Material','Weight (kg)','Date'].map(x=><th key={x} style={{textAlign:'left',padding:11,borderBottom:'2px solid #dce8df'}}>{x}</th>)}</tr></thead>
     <tbody>{[...rows].sort((a,b)=>String(b.submitted_at||'').localeCompare(String(a.submitted_at||''))).map((r,i)=><tr key={i}>{[r.material_type||'Unknown',Number(r.weight||0).toFixed(2),r.submitted_at||''].map((v,j)=><td key={j} style={{padding:11,borderBottom:'1px solid #e5ece6'}}>{v}</td>)}</tr>)}</tbody>
    </table>
   </div>
   <aside style={{...card,marginTop:20,borderLeft:'5px solid #16834A',background:'#eff8f0'}}>
    <h3>🌱 Measuring collective action</h3>
    Every verified contribution adds to the community's record of responsible waste management. These figures represent recorded waste weights, not estimates of carbon emissions or pollution prevented.
   </aside>
  </>}
 </main>
}
