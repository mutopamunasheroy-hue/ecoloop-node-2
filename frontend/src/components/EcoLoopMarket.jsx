import { useEffect, useMemo, useState } from 'react'
import { supabase } from '../lib/supabase'
import './EcoLoopMarket.css'

const CATEGORIES=['Plastic','Paper','Metal','Glass','Organic','Electronic']
const UNITS=['Pieces','Kilograms (kg)','Tonnes','Bags','Bottles','Boxes','Bundles','Litres','Other']
const STATUSES=['Available','Reserved','Sold','Unavailable']
const SECTIONS=['Browse Market','Create Listing','My Listings','Saved Listings','Wanted Materials']
const CURRENCIES=['USD','ZIG','ZAR','BWP','Other']

export default function EcoLoopMarket({user}){
  const uid=user?.id||user?.user?.id
  const [section,setSection]=useState('Browse Market')
  const [listings,setListings]=useState([])
  const [saved,setSaved]=useState([])
  const [profile,setProfile]=useState({})
  const [loading,setLoading]=useState(true)
  const [error,setError]=useState('')
  const [notice,setNotice]=useState('')
  const [search,setSearch]=useState('')
  const [category,setCategory]=useState('All Categories')
  const [type,setType]=useState('All Listings')
  const [sort,setSort]=useState('Location')
  const [selected,setSelected]=useState(null)
  const [editing,setEditing]=useState(null)
  const [confirmDelete,setConfirmDelete]=useState(false)
  const [saving,setSaving]=useState(false)
  const [photos,setPhotos]=useState([])
  const [form,setForm]=useState({listing_type:'Offer',title:'',category:'Plastic',description:'',quantity:'',unit:'Pieces',is_free:false,price:'',currency:'USD',location:'',country:'Zimbabwe',status:'Available'})

  async function load(){
    if(!uid){setError('Please sign in to access EcoLoop Market.');setLoading(false);return}
    setLoading(true);setError('')
    const [l,s,p]=await Promise.all([
      supabase.from('market_listings').select('*').order('created_at',{ascending:false}),
      supabase.from('market_saved_listings').select('listing_id').eq('user_id',uid),
      supabase.from('member_profiles').select('*').eq('user_id',uid).limit(1)
    ])
    if(l.error)setError(l.error.message)
    else setListings(l.data||[])
    if(s.error)setError(old=>old||s.error.message)
    else setSaved((s.data||[]).map(x=>String(x.listing_id)))
    if(p.data?.[0]){setProfile(p.data[0]);setForm(old=>({...old,location:old.location||p.data[0].location||'',country:old.country||p.data[0].country||p.data[0].country_of_origin||'Zimbabwe'}))}
    setLoading(false)
  }
  useEffect(()=>{load()},[uid])

  const active=listings.filter(x=>x.status==='Available')
  const offers=active.filter(x=>x.listing_type==='Offer').length
  const requests=active.filter(x=>x.listing_type==='Request').length
  const myListings=listings.filter(x=>String(x.seller_id)===String(uid))
  const savedListings=listings.filter(x=>saved.includes(String(x.id)))
  const wanted=active.filter(x=>x.listing_type==='Request'&&String(x.seller_id)!==String(uid))

  const results=useMemo(()=>{
    let rows=active.filter(x=>(category==='All Categories'||x.category===category)&&(type==='All Listings'||x.listing_type===(type==='Offers'?'Offer':'Request')))
    const term=search.trim().toLowerCase()
    if(term)rows=rows.filter(x=>[x.title,x.description,x.category,x.location,x.country].some(v=>String(v||'').toLowerCase().includes(term)))
    if(sort==='Location'){
      const city=String(profile.location||'').toLowerCase(),country=String(profile.country||profile.country_of_origin||'').toLowerCase()
      rows.sort((a,b)=>{
        const rank=x=>city&&String(x.location||'').toLowerCase()===city?0:country&&String(x.country||'').toLowerCase()===country?1:2
        return rank(a)-rank(b)||String(b.created_at||'').localeCompare(String(a.created_at||''))
      })
    }else rows.sort((a,b)=>String(b.created_at||'').localeCompare(String(a.created_at||'')))
    return rows
  },[active,category,type,search,sort,profile])

  function update(key,value){setForm(old=>({...old,[key]:value}))}
  function price(x){if(x.is_free)return 'FREE';if(x.price==null)return 'Price negotiable';return `${x.currency||'USD'} ${Number(x.price).toFixed(2)}`}
  function images(x){if(Array.isArray(x.image_paths))return x.image_paths;if(typeof x.image_paths==='string'&&x.image_paths)return [x.image_paths];return []}
  async function imageUrl(path){
    if(!path)return ''
    if(/^https?:\/\//i.test(path))return path
    const {data,error}=await supabase.storage.from('community-media').createSignedUrl(path,3600)
    if(error)return ''
    return data?.signedUrl||''
  }

  async function toggleSaved(id){
    const exists=saved.includes(String(id))
    const result=exists
      ?await supabase.from('market_saved_listings').delete().eq('user_id',uid).eq('listing_id',id)
      :await supabase.from('market_saved_listings').insert({user_id:uid,listing_id:id})
    if(result.error){setNotice(result.error.message);return}
    setSaved(old=>exists?old.filter(x=>x!==String(id)):[...old,String(id)])
    setNotice(exists?'Listing removed from Saved Listings.':'Listing saved successfully.')
  }

  function startCreate(){
    setEditing(null);setSelected(null);setConfirmDelete(false);setPhotos([])
    setForm({listing_type:'Offer',title:'',category:'Plastic',description:'',quantity:'',unit:'Pieces',is_free:false,price:'',currency:'USD',location:profile.location||'',country:profile.country||profile.country_of_origin||'Zimbabwe',status:'Available'})
    setSection('Create Listing')
  }
  function startEdit(item){
    setEditing(item);setSelected(null);setConfirmDelete(false);setPhotos([])
    setForm({listing_type:item.listing_type||'Offer',title:item.title||'',category:item.category||'Plastic',description:item.description||'',quantity:item.quantity??'',unit:item.unit||'Pieces',is_free:!!item.is_free,price:item.price??'',currency:item.currency||'USD',location:item.location||'',country:item.country||'',status:item.status||'Available'})
    setSection('Create Listing')
  }

  async function uploadPhotos(){
    const paths=editing?images(editing):[]
    for(const file of photos){
      const ext=file.name.split('.').pop().toLowerCase()
      const path=`${uid}/market/${crypto.randomUUID()}.${ext}`
      const {error}=await supabase.storage.from('community-media').upload(path,file,{contentType:file.type||'image/jpeg',upsert:false})
      if(error)throw error
      paths.push(path)
    }
    return paths
  }

  async function submitListing(e){
    e.preventDefault()
    if(!form.title.trim()||!form.description.trim()||!form.location.trim()||!form.country.trim()||Number(form.quantity)<=0){setNotice('Complete all required fields and enter a quantity greater than zero.');return}
    if(photos.length+images(editing||{}).length>5){setNotice('A listing can have a maximum of 5 photos.');return}
    setSaving(true);setNotice('')
    try{
      const image_paths=await uploadPhotos()
      const payload={listing_type:form.listing_type,title:form.title.trim(),category:form.category,description:form.description.trim(),quantity:Number(form.quantity),unit:form.unit,is_free:form.is_free,price:form.is_free?null:Number(form.price||0),currency:form.currency,location:form.location.trim(),country:form.country.trim(),image_paths,status:editing?form.status:'Available'}
      const result=editing
        ?await supabase.from('market_listings').update(payload).eq('id',editing.id).eq('seller_id',uid)
        :await supabase.from('market_listings').insert({...payload,seller_id:uid})
      if(result.error)throw result.error
      setNotice(editing?'Your listing has been updated.':'Your listing has been published.')
      setEditing(null);setPhotos([]);await load();setSection('My Listings')
    }catch(err){setNotice(`Could not save listing: ${err.message}`)}
    finally{setSaving(false)}
  }

  async function deleteListing(){
    if(!editing||String(editing.seller_id)!==String(uid))return
    const {error}=await supabase.from('market_listings').delete().eq('id',editing.id).eq('seller_id',uid)
    if(error){setNotice(error.message);return}
    await supabase.from('market_saved_listings').delete().eq('user_id',uid).eq('listing_id',editing.id)
    setNotice('Your listing has been deleted.');setEditing(null);setConfirmDelete(false);await load();setSection('My Listings')
  }

  async function contactSeller(item){
    const seller=String(item.seller_id||'')
    if(!seller||seller===String(uid)){setNotice('You cannot contact yourself.');return}
    const {data:existing,error}=await supabase.from('direct_conversations').select('*').or(`and(user_one_id.eq.${uid},user_two_id.eq.${seller}),and(user_one_id.eq.${seller},user_two_id.eq.${uid})`)
    if(error){setNotice(error.message);return}
    let conversation=existing?.[0]
    if(!conversation){
      const created=await supabase.from('direct_conversations').insert({user_one_id:uid,user_two_id:seller}).select().single()
      if(created.error){setNotice(created.error.message);return}
      conversation=created.data
    }
    await supabase.from('hidden_conversations').delete().eq('user_id',uid).eq('conversation_id',conversation.id)
    setNotice('Conversation opened. Go to Community Groups to continue messaging the seller.')
  }

  async function reportListing(item){
    const reason=window.prompt('Why are you reporting this listing?')
    if(!reason)return
    const details=window.prompt('Additional information (optional):')||''
    const {error}=await supabase.from('market_listing_reports').insert({listing_id:item.id,reporter_id:uid,reason,details})
    setNotice(error?error.message:'Thank you. Your report has been submitted.')
  }

  function ListingCard({item}){
    const paths=images(item)
    const [photo,setPhoto]=useState('')
    useEffect(()=>{let alive=true;if(paths[0])imageUrl(paths[0]).then(url=>{if(alive)setPhoto(url)});return()=>{alive=false}},[item.id])
    const own=String(item.seller_id)===String(uid)
    return <article className="market-card">
      {photo&&<img className="market-photo" src={photo} alt={item.title}/>}
      <div className="market-tags"><span>{item.listing_type}</span><span>{item.category}</span><span>{item.status}</span></div>
      {own&&<small>Your listing</small>}
      <h3>{item.title}</h3>
      {item.quantity!=null&&<p>Quantity: {item.quantity} {item.unit}</p>}
      <strong className="market-price">{price(item)}</strong>
      <p>📍 {item.location||'Location not specified'}{item.country?`, ${item.country}`:''}</p>
      <p className="market-description">{item.description?.slice(0,180)}{item.description?.length>180?'…':''}</p>
      <div className="market-card-actions">
        <button className="market-primary" onClick={()=>setSelected(item)}>View Details</button>
        {own?<button onClick={()=>startEdit(item)}>Manage</button>:<button onClick={()=>toggleSaved(item.id)}>{saved.includes(String(item.id))?'♥ Saved':'♡ Save'}</button>}
      </div>
    </article>
  }

  async function openSellerChat(item){await contactSeller(item)}

  return <main className="eco-market">
    <header className="market-hero"><h1>♻️ EcoLoop Market</h1><p>Give materials a second life. Discover resources, exchange recyclables and connect with others.</p></header>
    {notice&&<div className="market-notice">{notice}<button onClick={()=>setNotice('')}>×</button></div>}
    {error&&<div className="market-error">{error}</div>}
    <div className="market-stats"><div><strong>{active.length}</strong><span>Active listings</span></div><div><strong>{offers}</strong><span>Materials offered</span></div><div><strong>{requests}</strong><span>Materials wanted</span></div></div>
    <nav className="market-tabs">{SECTIONS.map(s=><button key={s} className={section===s?'selected':''} onClick={()=>{setSection(s);setSelected(null);setEditing(null)}}>{s}</button>)}</nav>
    {loading?<p>Loading EcoLoop Market...</p>:selected?<section className="market-detail">
      <button onClick={()=>setSelected(null)}>← Back to Market</button>
      <h2>{selected.title}</h2><p>{selected.listing_type} · {selected.category} · {selected.status}</p>
      <div className="market-detail-photos">{images(selected).map((path,i)=><MarketPhoto key={path+i} path={path} title={selected.title}/>)}</div>
      <h2 className="market-price">{price(selected)}</h2>
      <p><b>Quantity:</b> {selected.quantity} {selected.unit}</p><p><b>Location:</b> {selected.location}, {selected.country}</p>
      <h3>Description</h3><p>{selected.description}</p>
      {String(selected.seller_id)===String(uid)?<button className="market-primary" onClick={()=>startEdit(selected)}>Manage This Listing</button>:<><button className="market-primary" disabled={selected.status!=='Available'} onClick={()=>openSellerChat(selected)}>💬 Contact Seller</button><button onClick={()=>toggleSaved(selected.id)}>{saved.includes(String(selected.id))?'♥ Saved':'♡ Save Listing'}</button><details className="market-report"><summary>Report this listing</summary><button onClick={()=>reportListing(selected)}>Submit Report</button></details></>}
    </section>:section==='Create Listing'?<section className="market-form-section">
      <h2>{editing?'Edit Listing':'Create a Listing'}</h2><p>Share materials you have available or tell the community what materials you are looking for.</p>
      <form onSubmit={submitListing} className="market-form">
        <label>Listing type<select value={form.listing_type} onChange={e=>update('listing_type',e.target.value)}><option>Offer</option><option>Request</option></select></label>
        <label>Listing title<input maxLength={100} required value={form.title} placeholder="e.g. 200 plastic bottles available" onChange={e=>update('title',e.target.value)}/></label>
        <label>Material category<select value={form.category} onChange={e=>update('category',e.target.value)}>{CATEGORIES.map(x=><option key={x}>{x}</option>)}</select></label>
        <label>Description<textarea maxLength={2000} required rows={5} value={form.description} placeholder="Describe the material, condition or what you need..." onChange={e=>update('description',e.target.value)}/></label>
        <div className="market-two-col"><label>Quantity<input type="number" min="0.01" step="any" required value={form.quantity} onChange={e=>update('quantity',e.target.value)}/></label><label>Unit<select value={form.unit} onChange={e=>update('unit',e.target.value)}>{UNITS.map(x=><option key={x}>{x}</option>)}</select></label></div>
        <label className="market-check"><input type="checkbox" checked={form.is_free} onChange={e=>update('is_free',e.target.checked)}/> This is free</label>
        <div className="market-two-col"><label>Asking price<input type="number" min="0" step="any" disabled={form.is_free} value={form.price} onChange={e=>update('price',e.target.value)}/></label><label>Currency<select disabled={form.is_free} value={form.currency} onChange={e=>update('currency',e.target.value)}>{CURRENCIES.map(x=><option key={x}>{x}</option>)}</select></label></div>
        <h3>Location</h3><div className="market-two-col"><label>City / Town<input required value={form.location} onChange={e=>update('location',e.target.value)}/></label><label>Country<input required value={form.country} onChange={e=>update('country',e.target.value)}/></label></div>
        <h3>Listing Photos</h3><p>{images(editing||{}).length} existing photo(s). You can attach up to 5 photos total.</p>
        <label>Add photos<input type="file" accept="image/jpeg,image/png,image/webp" multiple onChange={e=>setPhotos(Array.from(e.target.files||[]).slice(0,5))}/></label>
        {photos.length>0&&<p>{photos.length} new photo(s) selected.</p>}
        {editing&&<label>Listing status<select value={form.status} onChange={e=>update('status',e.target.value)}>{STATUSES.map(x=><option key={x}>{x}</option>)}</select></label>}
        <button className="market-primary" disabled={saving}>{saving?'Saving...':editing?'Update Listing':'Publish Listing'}</button>
      </form>
      {editing&&<div className="market-delete"><h3>Delete Listing</h3><p>Permanently remove this listing from EcoLoop Market.</p>{confirmDelete?<><p>Are you sure? This action cannot be undone.</p><button className="market-danger" onClick={deleteListing}>Yes, Delete Listing</button><button onClick={()=>setConfirmDelete(false)}>Cancel</button></>:<button className="market-danger" onClick={()=>setConfirmDelete(true)}>Delete This Listing</button>}</div>}
    </section>:section==='Browse Market'?<section>
      <h2>Browse Market</h2><p>Discover materials and opportunities across the EcoLoop community.</p>
      <div className="market-filter-grid"><label>Search Market<input value={search} onChange={e=>setSearch(e.target.value)} placeholder="Search materials, products or descriptions..."/></label><label>Category<select value={category} onChange={e=>setCategory(e.target.value)}><option>All Categories</option>{CATEGORIES.map(x=><option key={x}>{x}</option>)}</select></label><label>Listing type<select value={type} onChange={e=>setType(e.target.value)}><option>All Listings</option><option>Offers</option><option>Requests</option></select></label><label>Sort by<select value={sort} onChange={e=>setSort(e.target.value)}><option>Location</option><option>Newest first</option></select></label></div>
      <p>{results.length} matching listing(s)</p><div className="market-grid">{results.map(item=><ListingCard key={item.id} item={item}/>)}</div>{!results.length&&<div className="market-empty"><h3>No listings found</h3><p>Try changing your search or filters.</p></div>}
    </section>:section==='My Listings'?<section><h2>My Listings</h2><p>Manage the materials you offer and the resources you need.</p><button className="market-primary" onClick={startCreate}>＋ Create New Listing</button><div className="market-grid">{myListings.map(item=><ListingCard key={item.id} item={item}/>)}</div>{!myListings.length&&<div className="market-empty"><h3>Your Market starts here</h3><p>You have not published any listings yet.</p></div>}</section>:section==='Saved Listings'?<section><h2>Saved Listings</h2><p>Keep track of materials and opportunities you may want later.</p><div className="market-grid">{savedListings.map(item=><ListingCard key={item.id} item={item}/>)}</div>{!savedListings.length&&<div className="market-empty"><h3>No saved listings yet</h3><p>Save a listing while browsing to find it here.</p></div>}</section>:<section><h2>Wanted Materials</h2><p>Find out what other members and organisations are looking for.</p><div className="market-grid">{wanted.map(item=><ListingCard key={item.id} item={item}/>)}</div>{!wanted.length&&<div className="market-empty"><h3>No material requests yet</h3><p>Requests from the community will appear here.</p></div>}</section>}
    <footer className="market-footer">EcoLoop Market · Powered by Next Gen Impact Hub (NGIH)</footer>
  </main>
}

function MarketPhoto({path,title}){
  const [url,setUrl]=useState('')
  useEffect(()=>{let alive=true;supabase.storage.from('community-media').createSignedUrl(path,3600).then(({data})=>{if(alive)setUrl(data?.signedUrl||'')});return()=>{alive=false}},[path])
  return url?<img src={url} alt={title}/>:null
}
