import { useEffect, useState } from 'react'
import { supabase } from '../lib/supabase'
import './ActionGallery.css'

const BUCKET='action-gallery'
const CATEGORIES=['Clean-up','Recycling','Tree Planting','Conservation','Climate Action','Environmental Innovation','Community Initiative','Other']
const REACTIONS=['👍','❤️','😂','😮','👏','🌱','🔥','💚','🌍','♻️','💯','🙌','😍','🤔','😢','🌳','🌿','💪','✨']
const MODERATORS=['coordinator','admin','super_admin']

function mediaItems(post){
  if(Array.isArray(post.media_items))return post.media_items
  if(typeof post.media_items==='string'){try{return JSON.parse(post.media_items)}catch{}}
  return post.image_path?[{path:post.image_path,type:post.media_type||'image'}]:[]
}
function stamp(value){return value?new Date(value).toLocaleString():''}

export default function ActionGallery({user,role=user?.role||'user'}){
  const uid=user?.id
  const moderator=MODERATORS.includes(String(role).toLowerCase())
  const [posts,setPosts]=useState([])
  const [profiles,setProfiles]=useState({})
  const [urls,setUrls]=useState({})
  const [reactions,setReactions]=useState({})
  const [myReactions,setMyReactions]=useState({})
  const [comments,setComments]=useState({})
  const [views,setViews]=useState({})
  const [shares,setShares]=useState({})
  const [filter,setFilter]=useState('All categories')
  const [location,setLocation]=useState('All locations')
  const [mode,setMode]=useState('Latest Actions')
  const [caption,setCaption]=useState('')
  const [category,setCategory]=useState(CATEGORIES[0])
  const [files,setFiles]=useState([])
  const [busy,setBusy]=useState(false)
  const [notice,setNotice]=useState('')
  const [commentText,setCommentText]=useState({})
  const [replyText,setReplyText]=useState({})
  const [report,setReport]=useState(null)
  const [reportReason,setReportReason]=useState('Spam')
  const [reportDetails,setReportDetails]=useState('')
  const [reportQueue,setReportQueue]=useState([])
  const [feedSearch,setFeedSearch]=useState('')

  async function load(){
    const {data,error}=await supabase.from('action_posts').select('*').eq('status','published').order('created_at',{ascending:false})
    if(error)throw error
    const rows=data||[]
    setPosts(rows)
    const ids=[...new Set(rows.map(p=>p.user_id).filter(Boolean))]
    if(ids.length){
      const p=await supabase.from('profiles').select('id,full_name').in('id',ids)
      if(p.error)throw p.error
      setProfiles(Object.fromEntries((p.data||[]).map(x=>[x.id,x.full_name||'EcoLoop Member'])))
    }
    const media=rows.flatMap(p=>mediaItems(p).map(m=>m.path).filter(Boolean))
    const signed=await Promise.all(media.map(async path=>{
      const {data}=await supabase.storage.from(BUCKET).createSignedUrl(path,3600)
      return [path,data?.signedUrl||'']
    }))
    setUrls(Object.fromEntries(signed))
    await loadEngagement(rows)
    if(moderator){
      const q=await supabase.from('action_gallery_reports').select('*').eq('status','pending').order('created_at',{ascending:false})
      if(!q.error)setReportQueue(q.data||[])
    }
  }

  async function loadEngagement(rows){
    const ids=rows.map(p=>p.id)
    if(!ids.length)return
    const [r,c,v,s,m]=await Promise.all([
      supabase.from('action_post_reactions').select('post_id,user_id,reaction').in('post_id',ids),
      supabase.from('action_post_comments').select('*').in('post_id',ids).order('created_at'),
      supabase.from('action_post_views').select('post_id,viewer_id').in('post_id',ids),
      supabase.from('action_post_shares').select('post_id,user_id').in('post_id',ids),
      supabase.from('action_hidden_comments').select('comment_id').eq('user_id',uid)
    ])
    for(const x of [r,c,v,s])if(x.error)throw x.error
    const counts={},mine={},grouped={},viewCounts={},shareCounts={}
    for(const x of r.data||[]){
      counts[x.post_id]??={}
      counts[x.post_id][x.reaction]=(counts[x.post_id][x.reaction]||0)+1
      if(x.user_id===uid)mine[x.post_id]=x.reaction
    }
    for(const x of c.data||[]){grouped[x.post_id]??=[];grouped[x.post_id].push(x)}
    for(const x of v.data||[])viewCounts[x.post_id]=(viewCounts[x.post_id]||0)+1
    for(const x of s.data||[])shareCounts[x.post_id]=(shareCounts[x.post_id]||0)+1
    const hidden=new Set((m.data||[]).map(x=>x.comment_id))
    setReactions(counts);setMyReactions(mine);setComments(grouped);setViews(viewCounts);setShares(shareCounts)
    setComments(old=>({...old,_hidden:[...hidden]}))
  }

  useEffect(()=>{if(uid)load().catch(e=>setNotice(e.message))},[uid,moderator])

  async function refresh(){await load()}

  async function publish(){
    if(!caption.trim()){setNotice('Please write something about your action.');return}
    if(!files.length){setNotice('Please add at least one photo or one video.');return}
    if(files.length>8){setNotice('You can upload up to 8 photos.');return}
    const video=files.some(f=>['mp4','mov','webm'].includes(f.name.split('.').pop().toLowerCase()))
    if(video&&files.length>1){setNotice('A post can contain one video OR up to eight photos.');return}
    for(const f of files){
      const ext=f.name.split('.').pop().toLowerCase()
      if(!['jpg','jpeg','png','webp','mp4','mov','webm'].includes(ext)){setNotice(`Unsupported file format: ${f.name}`);return}
      const limit=['mp4','mov','webm'].includes(ext)?200:15
      if(f.size>limit*1024*1024){setNotice(`${f.name} exceeds the ${limit} MB limit.`);return}
    }
    setBusy(true)
    const uploaded=[]
    try{
      const {data:profile}=await supabase.from('member_profiles').select('location,country').eq('user_id',uid).maybeSingle()
      const loc=profile?.location?(profile.country&&!profile.location.toLowerCase().includes(profile.country.toLowerCase())?`${profile.location}, ${profile.country}`:profile.location):profile?.country||null
      for(const file of files){
        const ext=file.name.split('.').pop().toLowerCase()
        const path=`${uid}/${crypto.randomUUID()}.${ext}`
        const result=await supabase.storage.from(BUCKET).upload(path,file,{contentType:file.type,upsert:false})
        if(result.error)throw result.error
        uploaded.push({path,type:['mp4','mov','webm'].includes(ext)?'video':'image'})
      }
      const first=uploaded[0]
      const record={user_id:uid,group_id:null,author_type:'individual',caption:caption.trim(),category,image_path:first.path,media_type:first.type,location:loc,social_handles:{},status:'published',public_preview:false,media_items:uploaded}
      const result=await supabase.from('action_posts').insert(record).select('id')
      if(result.error)throw result.error
      if(!result.data?.length)throw new Error('The database did not confirm your post.')
      setCaption('');setFiles([]);setNotice('Your action has been published successfully!')
      await refresh()
    }catch(e){
      if(uploaded.length)await supabase.storage.from(BUCKET).remove(uploaded.map(x=>x.path))
      setNotice(`Could not publish your action: ${e.message}`)
    }finally{setBusy(false)}
  }

  async function react(post,emoji){
    setBusy(true)
    try{
      const old=myReactions[post.id]
      if(old===emoji){
        const {error}=await supabase.from('action_post_reactions').delete().eq('post_id',post.id).eq('user_id',uid)
        if(error)throw error
      }else if(old){
        const {error}=await supabase.from('action_post_reactions').update({reaction:emoji}).eq('post_id',post.id).eq('user_id',uid)
        if(error)throw error
      }else{
        const {error}=await supabase.from('action_post_reactions').insert({post_id:post.id,user_id:uid,reaction:emoji})
        if(error)throw error
      }
      await refresh()
    }catch(e){setNotice(e.message)}finally{setBusy(false)}
  }

  async function addComment(postId,text,parent=null){
    if(!text.trim()){setNotice('Please write a comment first.');return}
    if(text.length>2000){setNotice('Your comment is too long.');return}
    try{
      const recent=comments[postId]||[]
      const duplicate=recent.some(c=>c.comment?.trim().toLowerCase()===text.trim().toLowerCase())
      const spam=duplicate||/(.)\1{9,}/.test(text)||((text.match(/https?:\/\/|www\./gi)||[]).length>=3)
      const {error}=await supabase.from('action_post_comments').insert({
        post_id:postId,user_id:uid,comment:text.trim(),parent_comment_id:parent,
        is_flagged:spam,flag_reason:spam?'Potential spam detected':null,moderation_status:'visible'
      })
      if(error)throw error
      setCommentText(old=>({...old,[postId]:''}))
      setReplyText(old=>({...old,[parent]:''}))
      await refresh()
    }catch(e){setNotice(e.message)}
  }

  async function reportItem(item){
    if(!report)return
    try{
      const {error}=await supabase.from('action_gallery_reports').insert({
        reporter_id:uid,post_id:report.type==='post'?report.id:null,
        comment_id:report.type==='comment'?report.id:null,
        reason:reportReason,details:reportDetails.trim()||null,status:'pending'
      })
      if(error)throw error
      setNotice('Report submitted for moderator review.')
      setReport(null);setReportDetails('')
      await refresh()
    }catch(e){setNotice(e.message)}
  }

  async function deleteComment(comment){
    const own=comment.user_id===uid
    if(!own&&!moderator)return
    const result=own
      ?await supabase.from('action_post_comments').delete().eq('id',comment.id).eq('user_id',uid)
      :await supabase.from('action_post_comments').update({moderation_status:'removed'}).eq('id',comment.id)
    if(result.error)setNotice(result.error.message)
    else await refresh()
  }

  async function hideComment(comment){
    const {error}=await supabase.from('action_hidden_comments').insert({comment_id:comment.id,user_id:uid})
    if(error)setNotice(error.message);else await refresh()
  }

  async function updateCaption(post){
    const value=window.prompt('Edit your post caption',post.caption||'')
    if(value===null)return
    if(!value.trim()){setNotice('A post caption cannot be empty.');return}
    const {error}=await supabase.from('action_posts').update({caption:value.trim(),updated_at:new Date().toISOString()}).eq('id',post.id).eq('user_id',uid)
    if(error)setNotice(error.message);else await refresh()
  }

  async function deletePost(post){
    if(!window.confirm('Permanently delete this post?'))return
    if(post.user_id!==uid&&!moderator)return
    const paths=mediaItems(post).map(x=>x.path).filter(Boolean)
    const {data,error}=await supabase.from('action_posts').delete().eq('id',post.id).select('id')
    if(error){setNotice(error.message);return}
    if(data?.length&&paths.length)await supabase.storage.from(BUCKET).remove(paths)
    setNotice('Post deleted successfully.')
    await refresh()
  }

  async function repost(post){
    if(post.is_repost){setNotice('You cannot repost an action that is already a repost.');return}
    if(post.user_id===uid){setNotice('This is already your post.');return}
    if(posts.some(p=>p.user_id===uid&&p.original_post_id===post.id)){setNotice('You have already reposted this action.');return}
    const items=mediaItems(post)
    const author=profiles[post.user_id]||'EcoLoop Member'
    const {error}=await supabase.from('action_posts').insert({
      user_id:uid,group_id:null,author_type:'individual',caption:post.caption,category:post.category,
      image_path:items[0]?.path||null,media_type:items[0]?.type||'image',location:post.location,
      social_handles:{original_author_name:author,reposted_by:user.user_metadata?.full_name||'EcoLoop Member'},
      status:'published',public_preview:false,is_repost:true,original_post_id:post.id,media_items:items
    })
    if(error)setNotice(error.message);else{setNotice('Successfully reposted to your feed!');await refresh()}
  }

  async function recordShare(post){
    const {error}=await supabase.from('action_post_shares').insert({post_id:post.id,user_id:uid})
    if(error)setNotice(error.message);else{setNotice('Share recorded.');await refresh()}
  }

  async function moderateReport(item,action){
    try{
      const review={reviewed_by:uid,reviewed_at:new Date().toISOString()}
      if(action==='remove-post'&&item.post_id){
        const r=await supabase.from('action_posts').update({status:'removed'}).eq('id',item.post_id)
        if(r.error)throw r.error
      }
      if(action==='remove-comment'&&item.comment_id){
        const r=await supabase.from('action_post_comments').update({moderation_status:'removed'}).eq('id',item.comment_id)
        if(r.error)throw r.error
      }
      const status=action==='dismiss'?'dismissed':action.startsWith('remove-')?'action_taken':'reviewed'
      const {error}=await supabase.from('action_gallery_reports').update({...review,status}).eq('id',item.id)
      if(error)throw error
      setNotice('Report updated.')
      await refresh()
    }catch(e){setNotice(e.message)}
  }

  const locations=[...new Set(posts.map(p=>p.location).filter(Boolean))].sort()
  let filtered=posts.filter(p=>(filter==='All categories'||p.category===filter)&&(location==='All locations'||p.location===location)&&(`${p.caption||''} ${profiles[p.user_id]||''}`).toLowerCase().includes(feedSearch.toLowerCase()))
  if(mode==='Top Actions')filtered.sort((a,b)=>Object.values(reactions[b.id]||{}).reduce((x,y)=>x+y,0)+(comments[b.id]||[]).length-Object.values(reactions[a.id]||{}).reduce((x,y)=>x+y,0)-(comments[a.id]||[]).length)

  if(!uid)return <p>Please log in to access the Action Gallery.</p>

  return <main className="action-gallery">
    <header className="gallery-hero"><h2>🌍 Action Gallery</h2><p>Discover community environmental action, share your work and celebrate positive change.</p><small>Powered by Next Gen Impact Hub (NGIH)</small></header>
    {notice&&<div className="gallery-notice">{notice}<button onClick={()=>setNotice('')}>×</button></div>}

    <section className="gallery-compose">
      <h3>➕ Share a community action</h3>
      <p>Show the community what you've been working on.</p>
      <label>Your Story<textarea value={caption} onChange={e=>setCaption(e.target.value)} placeholder="Tell us about your environmental action, community initiative or achievement..."/></label>
      <label>Action Category<select value={category} onChange={e=>setCategory(e.target.value)}>{CATEGORIES.map(x=><option key={x}>{x}</option>)}</select></label>
      <label>Add Photos or Video<input type="file" accept=".jpg,.jpeg,.png,.webp,.mp4,.mov,.webm" multiple onChange={e=>setFiles(Array.from(e.target.files||[]))}/></label>
      <small>Choose up to 8 photos (15 MB each), or one video (200 MB maximum).</small>
      {files.length>0&&<div className="gallery-preview">{files.map(f=><span key={f.name}>{f.name}</span>)}</div>}
      <button className="gallery-primary" disabled={busy} onClick={publish}>🌱 Share Action</button>
    </section>

    <section className="gallery-discover">
      <h3>🌱 Discover Community Actions</h3>
      <input value={feedSearch} onChange={e=>setFeedSearch(e.target.value)} placeholder="Search actions or members..."/>
      <div className="gallery-filters">
        <label>Action Category<select value={filter} onChange={e=>setFilter(e.target.value)}><option>All categories</option>{CATEGORIES.map(x=><option key={x}>{x}</option>)}</select></label>
        <label>Explore<select value={mode} onChange={e=>setMode(e.target.value)}><option>Latest Actions</option><option>Top Actions</option></select></label>
        <label>Explore by city or location<select value={location} onChange={e=>setLocation(e.target.value)}><option>All locations</option>{locations.map(x=><option key={x}>{x}</option>)}</select></label>
      </div>
      <small>{filtered.length} community action(s) · {mode}</small>
      {mode==='Top Actions'&&<p className="gallery-muted">Ranked by community engagement (reactions and comments), not independently measured environmental impact.</p>}
      {!filtered.length&&<p className="gallery-empty">No actions match these filters. Be the first to share one!</p>}

      {filtered.map(post=>{
        const items=mediaItems(post)
        const own=post.user_id===uid
        const counts=reactions[post.id]||{}
        const total=Object.values(counts).reduce((a,b)=>a+b,0)
        const list=comments[post.id]||[]
        const roots=list.filter(c=>!c.parent_comment_id&&c.moderation_status==='visible')
        const hidden=new Set(comments._hidden||[])
        const alreadyReposted=posts.some(p=>p.user_id===uid&&p.original_post_id===post.id)
        const shareUrl=`${window.location.origin}/?post=${post.id}`
        return <article className="gallery-post" key={post.id}>
          <div className="gallery-post-head"><div><strong>🌿 {profiles[post.user_id]||'EcoLoop Member'}</strong><small>{post.category} · {stamp(post.created_at)}</small>{post.location&&<small>📍 {post.location}</small>}</div>
            <details className="gallery-options"><summary>⋯ Post options</summary>
              {own&&<button onClick={()=>updateCaption(post)}>Edit caption</button>}
              {own&&<button onClick={async()=>{const value=window.confirm('Allow public preview for this post?');const r=await supabase.from('action_posts').update({public_preview:value}).eq('id',post.id).eq('user_id',uid);setNotice(r.error?.message||'Preview setting updated.')}}>Toggle public preview</button>}
              {(own||moderator)&&<button className="gallery-danger" onClick={()=>deletePost(post)}>🗑️ Delete post</button>}
              {!own&&<button onClick={()=>setReport({type:'post',id:post.id})}>Report this post</button>}
              {moderator&&!own&&<button onClick={async()=>{const r=await supabase.from('action_posts').update({status:'removed',updated_at:new Date().toISOString()}).eq('id',post.id);setNotice(r.error?.message||'Post removed from public feed.');await refresh()}}>🛡️ Remove from public feed</button>}
            </details>
          </div>
          {post.is_repost&&<p className="gallery-muted">🔁 Reposted from {post.social_handles?.original_author_name||'EcoLoop Member'}</p>}
          <p className="gallery-caption">{post.caption}</p>
          <div className="gallery-media">{items.map(item=>urls[item.path]&&(item.type==='video'?<video key={item.path} controls src={urls[item.path]}/>:<img key={item.path} src={urls[item.path]} alt="Community environmental action"/>))}</div>
          <div className="gallery-reaction-row">
            <details className="gallery-react"><summary>{myReactions[post.id]||'😊 React'}</summary><div className="gallery-emoji-grid">{REACTIONS.map(emoji=><button key={emoji} disabled={busy} onClick={()=>react(post,emoji)}>{emoji} {counts[emoji]||0}</button>)}</div></details>
            <span>{total} reactions</span><span>👁️ {views[post.id]||0}</span><span>↗ {shares[post.id]||0}</span>
          </div>
          <div className="gallery-actions">
            <button disabled={busy||post.is_repost||alreadyReposted} onClick={()=>repost(post)}>{alreadyReposted?'✓ Reposted':'🔁 Repost'}</button>
            <button onClick={()=>{if(navigator.share)navigator.share({title:'EcoLoop Community Action',text:post.caption,url:shareUrl}).catch(()=>{});else navigator.clipboard.writeText(shareUrl).then(()=>setNotice('Action link copied.'))}}>↗ Share</button>
            <button onClick={()=>recordShare(post)}>Record share</button>
          </div>
          <section className="gallery-comments">
            <h4>💬 Comments</h4>
            {!roots.length&&<small>No comments yet. Start the conversation.</small>}
            {roots.map(comment=><div className="gallery-comment" key={comment.id}>
              {hidden.has(comment.id)?<small>You have hidden this comment. <button onClick={async()=>{await supabase.from('action_hidden_comments').delete().eq('comment_id',comment.id).eq('user_id',uid);await refresh()}}>Show comment</button></small>:<>
                <div className="gallery-comment-head"><strong>{profiles[comment.user_id]||'EcoLoop Member'}</strong><small>{stamp(comment.created_at)}</small></div>
                <p>{comment.comment}</p>
                <div className="gallery-comment-actions">
                  {comment.user_id===uid&&<button onClick={()=>deleteComment(comment)}>Delete</button>}
                  {comment.user_id!==uid&&<button onClick={()=>hideComment(comment)}>Hide</button>}
                  {comment.user_id!==uid&&<button onClick={()=>setReport({type:'comment',id:comment.id})}>Report</button>}
                  {moderator&&<button onClick={()=>deleteComment(comment)}>Moderator remove</button>}
                </div>
                {list.filter(x=>x.parent_comment_id===comment.id&&x.moderation_status==='visible').map(reply=><div className="gallery-reply" key={reply.id}><strong>{profiles[reply.user_id]||'EcoLoop Member'}</strong><small>{stamp(reply.created_at)}</small><p>{reply.comment}</p>{reply.user_id===uid&&<button onClick={()=>deleteComment(reply)}>Delete</button>}{moderator&&<button onClick={()=>deleteComment(reply)}>Remove</button>}</div>)}
                <div className="gallery-reply-form"><input value={replyText[comment.id]||''} onChange={e=>setReplyText(x=>({...x,[comment.id]:e.target.value}))} placeholder="Write a reply..."/><button onClick={()=>addComment(post.id,replyText[comment.id]||'',comment.id)}>Reply</button></div>
              </>}
            </div>)}
            <div className="gallery-comment-form"><input value={commentText[post.id]||''} onChange={e=>setCommentText(x=>({...x,[post.id]:e.target.value}))} placeholder="Add a comment..."/><button onClick={()=>addComment(post.id,commentText[post.id]||'')}>Post comment</button></div>
          </section>
        </article>
      })}
    </section>

    {moderator&&<details className="gallery-compose gallery-moderation"><summary>🛡️ Community moderation reports ({reportQueue.length})</summary>
      {!reportQueue.length&&<p>There are no pending reports.</p>}
      {reportQueue.map(item=><article className="gallery-report" key={item.id}><strong>{item.reason}</strong><p>{item.details||'No extra details.'}</p><small>{stamp(item.created_at)}</small>{item.post_id&&<p>Reported post: {item.post_id}</p>}{item.comment_id&&<p>Reported comment: {item.comment_id}</p>}
        <div className="gallery-actions"><button onClick={()=>moderateReport(item,'review')}>Mark reviewed</button><button onClick={()=>moderateReport(item,'dismiss')}>Dismiss</button>{item.post_id&&<button onClick={()=>moderateReport(item,'remove-post')}>Remove reported post</button>}{item.comment_id&&<button onClick={()=>moderateReport(item,'remove-comment')}>Remove reported comment</button>}</div>
      </article>)}
    </details>}

    {report&&<div className="gallery-modal"><div className="gallery-modal-card"><h3>Report {report.type}</h3><label>Reason<select value={reportReason} onChange={e=>setReportReason(e.target.value)}>{['Spam','Harassment or bullying','Inappropriate content','False or misleading information','Hate or harmful language','Other'].map(x=><option key={x}>{x}</option>)}</select></label><label>Additional details (optional)<textarea value={reportDetails} onChange={e=>setReportDetails(e.target.value)}/></label><div className="gallery-actions"><button onClick={()=>setReport(null)}>Cancel</button><button className="gallery-primary" onClick={reportItem}>Submit report</button></div></div></div>}
    <footer className="gallery-footer">EcoLoop Node · Next Gen Impact Hub (NGIH)</footer>
  </main>
}
