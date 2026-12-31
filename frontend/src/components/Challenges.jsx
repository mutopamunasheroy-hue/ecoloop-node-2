import { useEffect, useState } from 'react'
import { supabase } from '../lib/supabase'
import './Challenges.css'

const starters = [
  ['7-Day Recycling Challenge','Sort recyclable materials for seven days. Record your contributions and help reduce waste.','both',7,100],
  ['Green Neighbourhood Challenge','Plant and care for suitable indigenous trees with permission and community support.','both',1,150],
  ['Plastic-Free Week','Reduce your use of single-use plastics and record reusable alternatives.','individual',7,100],
  ['Clean Community Challenge','Participate in a supervised community cleanup. Avoid hazardous waste.','both',1,150],
  ['Eco-Education Challenge','Spread environmental awareness through posters, presentations and educational activities.','both',1,100],
  ['Water Conservation Challenge','Practise responsible water use and identify everyday ways to reduce unnecessary waste.','individual',7,100],
  ['Waste-to-Value Challenge','Explore safe and creative ways to reuse materials or turn organic waste into compost.','both',1,120]
]

export default function Challenges({ user, role = user?.role || 'user' }) {
  const uid = user?.id
  const roleKey = String(role || '').trim().toLowerCase().replace(/[ -]+/g, '_')
  const admin = ['admin','administrator','super_admin','super_user','supervisor','coordinator'].includes(roleKey)
  const [challenges,setChallenges] = useState([])
  const [participations,setParticipations] = useState([])
  const [submissions,setSubmissions] = useState([])
  const [mine,setMine] = useState([])
  const [search,setSearch] = useState('')
  const [filter,setFilter] = useState('All')
  const [notice,setNotice] = useState('')
  const [busy,setBusy] = useState(false)
  const [pending,setPending] = useState([])
  const [pendingReviews,setPendingReviews] = useState([])
  const [form,setForm] = useState({title:'',description:'',type:'both',target:1,reward:100,start:'',end:''})
  const [edit,setEdit] = useState(null)
  const [progress,setProgress] = useState({})
  const [evidence,setEvidence] = useState({})
  const [feedback,setFeedback] = useState({})

  async function load() {
    const [a,b,c,d,e,f] = await Promise.all([
      supabase.from('community_challenges').select('*').eq('is_active',true).eq('approval_status','approved').order('created_at',{ascending:false}),
      uid ? supabase.from('challenge_participants').select('*').eq('user_id',uid) : Promise.resolve({data:[]}),
      uid ? supabase.from('challenge_submissions').select('*').eq('user_id',uid).order('created_at',{ascending:false}) : Promise.resolve({data:[]}),
      uid ? supabase.from('community_challenges').select('*').eq('submitted_by',uid).order('created_at',{ascending:false}) : Promise.resolve({data:[]}),
      admin && uid ? supabase.from('community_challenges').select('*').eq('approval_status','pending').order('created_at',{ascending:false}) : Promise.resolve({data:[]}),
      admin && uid ? supabase.from('challenge_submissions').select('*').eq('status','pending').order('created_at',{ascending:true}) : Promise.resolve({data:[]})
    ])
    for (const x of [a,b,c,d,e,f]) if (x.error) throw x.error

    const reviewRows = f.data || []
    let reviewParticipants = []
    let reviewChallenges = []

    if (reviewRows.length) {
      const participantIds = [...new Set(reviewRows.map(x => x.participant_id).filter(Boolean))]
      if (participantIds.length) {
        const result = await supabase.from('challenge_participants').select('*').in('id', participantIds)
        if (result.error) throw result.error
        reviewParticipants = result.data || []
      }

      const challengeIds = [...new Set(reviewParticipants.map(x => x.challenge_id).filter(Boolean))]
      if (challengeIds.length) {
        const result = await supabase.from('community_challenges').select('id,title,points_reward,target_quantity').in('id', challengeIds)
        if (result.error) throw result.error
        reviewChallenges = result.data || []
      }
    }

    const participantMap = new Map(reviewParticipants.map(x => [String(x.id), x]))
    const challengeMap = new Map(reviewChallenges.map(x => [String(x.id), x]))

    const enrichedReviews = await Promise.all(reviewRows.map(async submission => {
      let evidenceUrl = null
      if (submission.evidence_url) {
        const signed = await supabase.storage.from('challenge-evidence').createSignedUrl(submission.evidence_url, 3600)
        if (!signed.error) evidenceUrl = signed.data?.signedUrl || null
      }
      const participant = participantMap.get(String(submission.participant_id))
      return {
        ...submission,
        participant,
        challenge: participant ? challengeMap.get(String(participant.challenge_id)) : null,
        evidenceUrl
      }
    }))

    setChallenges(a.data||[]); setParticipations(b.data||[])
    setSubmissions(c.data||[]); setMine(d.data||[]); setPending(e.data||[])
    setPendingReviews(enrichedReviews)
  }

  useEffect(() => { load().catch(e=>setNotice(e.message)) },[uid,admin])

  function updateForm(key,value) { setForm(old=>({...old,[key]:value})) }

  function validate(f) {
    if(!f.title.trim()) return 'Please enter a challenge title.'
    if(f.title.trim().length>120) return 'The challenge title must be 120 characters or fewer.'
    if(!f.description.trim()) return 'Please enter a challenge description.'
    if(!f.start||!f.end||f.start>f.end) return 'The end date cannot be before the start date.'
    if(Number(f.target)<=0) return 'The target quantity must be greater than zero.'
    if(Number(f.reward)<0||Number(f.reward)>10000) return 'The suggested reward must be between 0 and 10,000 points.'
    return ''
  }

  async function saveChallenge(e) {
    e.preventDefault()
    const error=validate(form)
    if(error){setNotice(error);return}
    setBusy(true)
    try {
      const record={title:form.title.trim(),description:form.description.trim(),challenge_type:form.type,target_quantity:Number(form.target),points_reward:Number(form.reward),start_date:form.start,end_date:form.end,is_active:false,approval_status:'pending',review_feedback:null,reviewed_by:null,reviewed_at:null}
      const result=edit
        ? await supabase.from('community_challenges').update(record).eq('id',edit.id).eq('submitted_by',uid).eq('approval_status','changes_requested')
        : await supabase.from('community_challenges').insert({...record,submitted_by:uid})
      if(result.error) throw result.error
      setNotice(edit?'Your revised challenge has been resubmitted.':'Challenge submitted successfully! Your challenge has been sent for review.')
      setEdit(null);setForm({title:'',description:'',type:'both',target:1,reward:100,start:'',end:''})
      await load()
    }catch(e){setNotice(e.message)}finally{setBusy(false)}
  }

  async function join(challenge) {
    setBusy(true)
    try {
      const {data,error}=await supabase.from('challenge_participants').select('id').eq('challenge_id',challenge.id).eq('user_id',uid)
      if(error) throw error
      if(data?.length){setNotice('You have already joined this challenge.');return}
      const result=await supabase.from('challenge_participants').insert({challenge_id:challenge.id,user_id:uid,group_id:null,progress:0,completed:false})
      if(result.error) throw result.error
      setNotice('You have successfully joined the challenge!')
      await load()
    }catch(e){setNotice(e.message)}finally{setBusy(false)}
  }

  async function submitProgress(participantId) {
    const f=progress[participantId]||{}
    if(!f.description?.trim()){setNotice('Please describe your activity.');return}
    if(evidence[participantId]?.size>5*1024*1024){setNotice('Your photograph exceeds the 5 MB limit.');return}
    setBusy(true)
    try {
      let path=null
      const file=evidence[participantId]
      if(file){
        path=`${uid}/${participantId}/${crypto.randomUUID()}_${file.name.replace(/[^A-Za-z0-9._-]/g,'_')}`
        const upload=await supabase.storage.from('challenge-evidence').upload(path,file,{contentType:file.type,upsert:false})
        if(upload.error) throw upload.error
      }
      const result=await supabase.from('challenge_submissions').insert({participant_id:participantId,user_id:uid,progress_amount:Number(f.amount||1),description:f.description.trim(),evidence_url:path,status:'pending'})
      if(result.error) throw result.error
      setNotice('Your progress has been submitted for coordinator review!')
      await load()
    }catch(e){setNotice(e.message)}finally{setBusy(false)}
  }

  async function review(challenge,decision) {
    const note=feedback[challenge.id]||''
    if(decision!=='approved'&&!note.trim()){setNotice('Please provide feedback when requesting changes or rejecting.');return}
    setBusy(true)
    try{
      const result=await supabase.from('community_challenges').update({
        approval_status:decision,is_active:decision==='approved',
        review_feedback:note.trim()||null,reviewed_by:uid,reviewed_at:new Date().toISOString()
      }).eq('id',challenge.id).eq('approval_status','pending')
      if(result.error) throw result.error
      setNotice(decision==='approved'?'Challenge approved and published.':decision==='rejected'?'Challenge rejected.':'Challenge returned to its creator for changes.')
      await load()
    }catch(e){setNotice(e.message)}finally{setBusy(false)}
  }

  async function reviewSubmission(submission, decision) {
    const note = feedback[`progress-${submission.id}`] || ''
    if (decision === 'rejected' && !note.trim()) {
      setNotice('Please provide a reason when rejecting challenge progress.')
      return
    }
    if (!submission.participant || !submission.challenge) {
      setNotice('The participant or challenge record could not be found. This submission was not changed.')
      return
    }

    setBusy(true)
    try {
      const reviewed = await supabase
        .from('challenge_submissions')
        .update({
          status: decision,
          review_feedback: note.trim() || null
        })
        .eq('id', submission.id)
        .eq('status', 'pending')
        .select('id')
        .maybeSingle()

      if (reviewed.error) throw reviewed.error
      if (!reviewed.data) {
        setNotice('This submission has already been reviewed. Refreshing the review list.')
        await load()
        return
      }

      if (decision === 'approved') {
        const participant = submission.participant
        const challenge = submission.challenge
        const newProgress = Number(participant.progress || 0) + Number(submission.progress_amount || 0)
        const target = Number(challenge.target_quantity || 0)
        const updated = await supabase
          .from('challenge_participants')
          .update({
            progress: newProgress,
            completed: target > 0 ? newProgress >= target : false
          })
          .eq('id', participant.id)

        if (updated.error) throw updated.error
      }

      setNotice(decision === 'approved'
        ? 'Challenge progress approved and verified progress updated.'
        : 'Challenge progress rejected. The participant can see your feedback.')
      await load()
    } catch (e) {
      const message = e?.message || e?.details || String(e)
      setNotice(`CHALLENGE REVIEW FAILED: ${message}`)
      window.alert(`CHALLENGE REVIEW FAILED\n\n${message}\n\nPlease share this exact error so the database permission or update can be fixed.`)
      console.error('Challenge progress review failed:', e)
    } finally {
      setBusy(false)
    }
  }

  async function publishStarters() {
    setBusy(true)
    try{
      const {data,error}=await supabase.from('community_challenges').select('title')
      if(error) throw error
      const existing=new Set((data||[]).map(x=>(x.title||'').trim().toLowerCase()))
      const start=new Date(),end=new Date()
      end.setDate(end.getDate()+30)
      const records=starters.filter(x=>!existing.has(x[0].toLowerCase())).map(x=>({
        title:x[0],description:x[1],challenge_type:x[2],target_quantity:x[3],points_reward:x[4],
        start_date:start.toISOString().slice(0,10),end_date:end.toISOString().slice(0,10),
        is_active:true,submitted_by:uid,approval_status:'approved',reviewed_by:uid,reviewed_at:new Date().toISOString()
      }))
      if(records.length){const result=await supabase.from('community_challenges').insert(records);if(result.error)throw result.error}
      setNotice(`${records.length} new starter challenges published.`)
      await load()
    }catch(e){setNotice(e.message)}finally{setBusy(false)}
  }

  const joined=new Map(participations.map(p=>[String(p.challenge_id),p]))
  const filtered=challenges.filter(c=>{
    const q=search.toLowerCase()
    return `${c.title} ${c.description}`.toLowerCase().includes(q) &&
      (filter==='All'||c.challenge_type===filter.toLowerCase())
  })
  const completed=participations.filter(p=>p.completed===true).length

  return <main className="challenge-page">
    <header className="challenge-hero"><h2>🌱 Environmental Challenges</h2><p>Take action. Join a movement. Create measurable environmental impact.</p></header>
    {notice&&<div className="challenge-notice">{notice}<button onClick={()=>setNotice('')}>×</button></div>}
    <div className="challenge-stats">
      <div><strong>{challenges.length}</strong><span>Published</span></div>
      <div><strong>{uid ? participations.length : '—'}</strong><span>Joined</span></div>
      <div><strong>{uid ? completed : '—'}</strong><span>Completed</span></div>
    </div>

    {uid && <details className="challenge-panel">
      <summary>➕ Create and Submit a Challenge</summary>
      <p>Have an environmental idea? Submit a challenge for the EcoLoop community to participate in.</p>
      <form onSubmit={saveChallenge}>
        <label>Challenge title<input maxLength="120" value={form.title} onChange={e=>updateForm('title',e.target.value)} placeholder="e.g. My Community Recycling Challenge"/></label>
        <label>Challenge description<textarea value={form.description} onChange={e=>updateForm('description',e.target.value)} placeholder="Explain what participants should do and what impact it aims to create."/></label>
        <label>Participation type<select value={form.type} onChange={e=>updateForm('type',e.target.value)}><option value="individual">Individual</option><option value="group">Group</option><option value="both">Individual and Group</option></select></label>
        <div className="challenge-form-grid">
          <label>Target quantity<input type="number" min="1" value={form.target} onChange={e=>updateForm('target',e.target.value)}/></label>
          <label>Suggested points reward<input type="number" min="0" max="10000" value={form.reward} onChange={e=>updateForm('reward',e.target.value)}/></label>
          <label>Proposed start date<input type="date" value={form.start} onChange={e=>updateForm('start',e.target.value)}/></label>
          <label>Proposed end date<input type="date" value={form.end} onChange={e=>updateForm('end',e.target.value)}/></label>
        </div>
        <button className="challenge-primary" disabled={busy}>{edit?'Resubmit for Approval':'Submit Challenge for Approval'}</button>
        {edit&&<button type="button" onClick={()=>setEdit(null)}>Cancel edit</button>}
      </form>
    </details>}

    {uid && <details className="challenge-panel">
      <summary>📋 My Challenge Submissions ({mine.length})</summary>
      {!mine.length&&<p>You haven't submitted any challenges yet.</p>}
      {mine.map(c=><article className="challenge-card" key={c.id}>
        <h3>{c.title}</h3><Status status={c.approval_status}/>
        <p>Suggested reward: {c.points_reward||0} points</p>
        {c.review_feedback&&<p><strong>Reviewer feedback:</strong> {c.review_feedback}</p>}
        {c.approval_status==='changes_requested'&&<button onClick={()=>{setEdit(c);setForm({title:c.title,description:c.description,type:c.challenge_type,target:c.target_quantity,reward:c.points_reward,start:c.start_date?.slice(0,10)||'',end:c.end_date?.slice(0,10)||''});window.scrollTo({top:0,behavior:'smooth'})}}>✏️ Edit and resubmit</button>}
      </article>)}
    </details>}

    {admin&&<details className="challenge-panel">
      <summary>🛡️ Challenge Approval Centre ({pending.length})</summary>
      <p>Awaiting approval: {pending.length}</p>
      {!pending.length&&<p>There are no challenges awaiting approval.</p>}
      {pending.map(c=><article className="challenge-card" key={c.id}>
        <h3>{c.title}</h3><p>{c.description}</p>
        <small>Participation: {c.challenge_type} · Target: {c.target_quantity} · Suggested reward: {c.points_reward} points</small>
        <small>Starts: {c.start_date} · Ends: {c.end_date}</small>
        <small>Submitted by: {c.submitted_by}</small>
        <textarea placeholder="Feedback to creator (required for changes or rejection)" value={feedback[c.id]||''} onChange={e=>setFeedback(old=>({...old,[c.id]:e.target.value}))}/>
        <div className="challenge-actions"><button disabled={busy} onClick={()=>review(c,'approved')}>Approve</button><button disabled={busy} onClick={()=>review(c,'changes_requested')}>Request Changes</button><button disabled={busy} onClick={()=>review(c,'rejected')}>Reject</button></div>
      </article>)}
    </details>}

    {admin&&<details className="challenge-panel" open>
      <summary>🧾 Challenge Progress Reviews ({pendingReviews.length})</summary>
      <p>Review participants' submitted challenge activities and evidence here. This is separate from approving newly created challenges.</p>
      {!pendingReviews.length && <p>There are no participant progress submissions awaiting review.</p>}
      {pendingReviews.map(submission => <article className="challenge-card" key={submission.id}>
        <h3>{submission.challenge?.title || 'Challenge progress submission'}</h3>
        <Status status="pending" text="Awaiting progress verification"/>
        <p><strong>Participant:</strong> {submission.user_id}</p>
        <p><strong>Progress submitted:</strong> {submission.progress_amount}</p>
        <p>{submission.description}</p>
        {submission.evidenceUrl && <a href={submission.evidenceUrl} target="_blank" rel="noreferrer">View uploaded evidence</a>}
        {submission.evidence_url && !submission.evidenceUrl && <p>Evidence file is attached, but its preview link could not be generated.</p>}
        <textarea
          placeholder="Feedback (required when rejecting)"
          value={feedback[`progress-${submission.id}`] || ''}
          onChange={e => setFeedback(old => ({...old,[`progress-${submission.id}`]:e.target.value}))}
        />
        <div className="challenge-actions">
          <button disabled={busy} onClick={() => reviewSubmission(submission,'approved')}>Approve Progress</button>
          <button disabled={busy} onClick={() => reviewSubmission(submission,'rejected')}>Reject Progress</button>
        </div>
      </article>)}
    </details>}

    {admin&&<details className="challenge-panel">
      <summary>🌍 Publish Starter Challenges</summary>
      <p>Publish the seven official EcoLoop starter challenges.</p>
      <button className="challenge-primary" disabled={busy} onClick={publishStarters}>Publish Starter Challenges</button>
    </details>}

    <section className="challenge-discovery">
      <h3>🌍 Explore Environmental Challenges</h3>
      <input value={search} onChange={e=>setSearch(e.target.value)} placeholder="Search by challenge name or description..."/>
      <select value={filter} onChange={e=>setFilter(e.target.value)}><option>All</option><option>Individual</option><option>Group</option><option>Both</option></select>
      {!filtered.length&&<p>No matching published challenges found.</p>}
      {filtered.map(c=>{
        const participant=joined.get(String(c.id))
        const history=submissions.filter(s=>String(s.participant_id)===String(participant?.id))
        return <article className="challenge-card" key={c.id}>
          <h3>🌱 {c.title}</h3><p>{c.description}</p>
          <small>Participation: {c.challenge_type} · Reward: {c.points_reward||0} points</small>
          <small>Starts: {c.start_date||'Not specified'} · Ends: {c.end_date||'Not specified'}</small>
          {c.target_quantity!=null&&<small>Target: {c.target_quantity}</small>}
          {!participant ? !uid ? <p>Log in or register to join this challenge.</p> : c.challenge_type==='group'?<p>This challenge is for groups. Group joining is not enabled in the original database workflow.</p>:<button className="challenge-primary" disabled={busy} onClick={()=>join(c)}>Join Challenge</button>:
            <>
              <Status status="approved" text="You have joined this challenge."/>
              <progress max={Number(c.target_quantity)||1} value={Math.min(Number(participant.progress)||0,Number(c.target_quantity)||1)}/>
              <p>Verified progress: {participant.progress||0} / {c.target_quantity}</p>
              {participant.completed?<Status status="approved" text="🏆 Challenge completed!"/>:
                <details className="challenge-panel"><summary>📤 Submit challenge progress</summary>
                  <label>Progress achieved in this submission<input type="number" min="0.01" step="0.01" value={progress[participant.id]?.amount??1} onChange={e=>setProgress(old=>({...old,[participant.id]:{...old[participant.id],amount:e.target.value}}))}/></label>
                  <label>Describe what you accomplished<textarea value={progress[participant.id]?.description||''} onChange={e=>setProgress(old=>({...old,[participant.id]:{...old[participant.id],description:e.target.value}}))} placeholder="Explain the environmental activity you completed..."/></label>
                  <label>Upload photographic evidence (optional, maximum 5 MB)<input type="file" accept="image/jpeg,image/png,image/webp" onChange={e=>setEvidence(old=>({...old,[participant.id]:e.target.files?.[0]}))}/></label>
                  <button className="challenge-primary" disabled={busy} onClick={()=>submitProgress(participant.id)}>Submit for verification</button>
                </details>}
              <div className="challenge-history"><strong>Your submission history</strong>
                {!history.length&&<small>You have not submitted any challenge progress yet.</small>}
                {history.map(s=><div key={s.id}><Status status={s.status}/><p>Submitted progress: {s.progress_amount}</p><small>{s.created_at}</small><p>{s.description}</p>{s.review_feedback&&<small>Coordinator feedback: {s.review_feedback}</small>}</div>)}
              </div>
            </>}
        </article>
      })}
    </section>
    <footer className="challenge-footer">EcoLoop · Turning everyday environmental action into measurable community impact.</footer>
  </main>
}

function Status({status,text}) {
  const labels={approved:'Approved',rejected:'Rejected',pending:'Pending coordinator review',changes_requested:'Changes requested'}
  return <span className={`challenge-status ${status||'pending'}`}>{text||labels[status]||status}</span>
}
