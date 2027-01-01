import { useState } from 'react'
import './EcoLoopAssistant.css'

const topics=[
{title:'Getting started with EcoLoop',keys:['what is ecoloop','about ecoloop','getting started','how does ecoloop work'],answer:'EcoLoop supports environmental action, community participation, learning and collaboration.\n\nExplore EcoLoop Nodes, Record Waste, Collection Management, Environmental Impact, EcoLoop Market, EcoLoop Connect, Challenges, Action Gallery, Learn & Grow, Eco Quizzes, Points and Leaderboard from the navigation.'},
{title:'EcoLoop Market',keys:['market','marketplace','listing','listings','sell','selling','buy','buying','wanted materials','saved listings'],answer:'EcoLoop Market lets members browse available listings, create offers or requests, manage their own listings, save listings and explore wanted materials.\n\nOpen the Market section and choose the relevant page.'},
{title:'EcoLoop Connect',keys:['connect','community','chat','chats','message','messages','stories','how does ecoloop connect work'],answer:'EcoLoop Connect helps members interact with the community through conversations and stories. Open Community Groups to access these features. Communicate respectfully and avoid sharing sensitive personal information.'},
{title:'Challenges',keys:['challenge','challenges','participate','join challenge'],answer:'The Challenges section allows members to explore and participate in environmental activities. Member-submitted challenges require review and approval before publication. Open Challenges from the Community section.'},
{title:'Action Gallery',keys:['action gallery','gallery','upload activity','share activity','environmental activity'],answer:'Action Gallery is a place to share and view environmental activities. Make sure your contributions are accurate and that you have permission to share photographs or information involving other people.'},
{title:'Learn & Grow',keys:['learn','learning','learn and grow','learn & grow','reading materials','study material','resources','documents'],answer:'Learn & Grow provides educational reading materials and learning resources. Open Explore & Learn, browse the published materials and select a resource to read.'},
{title:'Eco Quizzes',keys:['quiz','quizzes','eco quiz','eco quizzes','take a quiz','quiz results'],answer:'Open Learn & Grow, then select Eco Quizzes. Browse the available pillars and difficulty levels, select a quiz and follow the instructions. I can explain how to access quizzes, but I will not provide quiz answers on your behalf.'},
{title:'Points and Leaderboard',keys:['points','my points','earn points','leaderboard','ranking','rank','score','points system'],answer:'EcoLoop uses a points system to recognise eligible member participation. The Leaderboard displays rankings based on points recorded by the platform. Your points depend on eligible activities and the configured rules.'},
{title:'EcoLoop environmental features',keys:['ecoloop nodes','nodes','station','stations','record waste','waste recording','collection management','environmental impact','waste collection'],answer:'EcoLoop environmental features include Node Stations, Record Waste, Collection Management and Environmental Impact. Open the relevant section from the EcoLoop navigation and follow its instructions when submitting information.'},
{title:'Account and profile management',keys:['profile','my profile','account','profile picture','profile photo','avatar','upload picture','change picture','change photo','bio','biography','edit profile','update profile'],answer:'Open Account, then My Profile. Use the available editing options to update your information and save your changes. Check what other members can see and avoid publishing private information such as passwords or identification numbers.'},
{title:'Notifications Centre',keys:['notification','notifications','notification centre','alerts','updates'],answer:'Open Community, then Notifications Centre to view announcements, personal notifications and updates available to your account.'},
{title:'Advertise with EcoLoop',keys:['advertise','advertising','advertisement','promote my business','promote my organisation','sponsor','sponsorship','place an ad'],answer:'Businesses, organisations and individuals interested in promoting a product, service or initiative can contact the Next Gen Impact Hub team to discuss advertising opportunities.\n\nWhatsApp: 0776537793\nEmail: nextgenimpacthubngih@gmail.com'},
{title:'Getting help',keys:['help','support','problem','issue','error','not working','cannot access','how do i use'],answer:'Please describe the feature you are trying to use and what is happening. I can guide you through EcoLoop features, but cannot directly change accounts, reset passwords or perform administrative actions. Contact an EcoLoop administrator for account-specific technical issues.'}
]
const suggestions=['What is EcoLoop?','How do I use EcoLoop Market?','How do I upload my profile picture?','How does EcoLoop Connect work?','Where can I find reading materials?','How do points and the leaderboard work?','How can I advertise with EcoLoop?']
function normalise(s){return s.toLowerCase().replace(/[^a-z0-9\s&]/g,' ').replace(/\s+/g,' ').trim().replace(/\b(hie|hir|hii|hiii)\b/g,'hi').replace(/\bheyy+\b/g,'hey').replace(/\bhelloo+\b/g,'hello').replace(/\b(thanx|thnx|thankyou|thank u)\b/g,'thanks').replace(/\bwhatsup\b/g,'wassup')}
function respond(raw){
 const m=normalise(raw)
 if(!m)return 'Please enter a question so I can help you.'
 const casual={
 hi:'Hey! 👋 Welcome to EcoLoop. What can I help you with today?',
 hello:'Hello! 🌱 Welcome to EcoLoop. How can I help?',
 hey:'Hey there! 👋 What would you like to know about EcoLoop?',
 wassup:'Wassup! Welcome to EcoLoop. What can I help you find?',
 sup:'Hey! What can I help you with?',
 'how are you':"I'm ready to help you explore EcoLoop! What can I help you with?",
 'good morning':'Good morning! ☀️ Welcome to EcoLoop. How can I help?',
 morning:'Good morning! ☀️ What can I help you with?',
 'good afternoon':'Good afternoon! 🌱 Welcome to EcoLoop. How can I help?',
 afternoon:'Good afternoon! What can I help you with?',
 'good evening':'Good evening! Welcome to EcoLoop. How can I assist you?',
 evening:'Good evening! What can I help you with?',
 thanks:"You're welcome! 🌱 Happy to help.",
 'thank you':"You're very welcome! Let me know if you need help exploring EcoLoop.",
 goodbye:'Goodbye! Keep making a positive impact. 🌍',
 bye:'See you around EcoLoop! 👋',
 'good night':'Goodnight! Have a peaceful night. 🌙'
 }
 if(casual[m])return casual[m]
 let best=null,score=0
 for(const topic of topics){
  let current=0
  for(const key of topic.keys){
   const k=normalise(key)
   if(k===m)current+=5
   else if(m.includes(k))current+=3
   else if(k.split(' ').every(w=>m.split(' ').includes(w)))current+=1
  }
  if(current>score){score=current;best=topic}
 }
 return best?`**${best.title}**\n\n${best.answer}`:'I’m not completely sure which EcoLoop feature you’re asking about.\n\nI can help with getting started, Market, EcoLoop Connect, Challenges, Action Gallery, Learn & Grow, Eco Quizzes, Points, environmental features, profiles, notifications and advertising.\n\nCould you describe what you’re trying to do?'
}
export default function EcoLoopAssistant(){
 const [messages,setMessages]=useState([{role:'assistant',content:"Welcome to **EcoLoop!** 🌱\n\nI'm EcoLoop Assistant, your guide to using the platform.\n\nI can help you understand EcoLoop's features, find your way around the application and learn how to use its services.\n\n**What would you like help with today?**"}])
 const [value,setValue]=useState('')
 function send(text=value){
  if(!text.trim())return
  setMessages(old=>[...old,{role:'user',content:text.trim()},{role:'assistant',content:respond(text)}])
  setValue('')
 }
 return <main className="eco-assistant">
  <header className="assistant-hero"><div className="assistant-symbol">🌱</div><div><h2>EcoLoop Assistant</h2><p>Your guide to understanding and navigating EcoLoop.</p></div></header>
  <div className="assistant-info">I can help you find features, understand how EcoLoop works and learn how to use the platform.</div>
  <div className="assistant-suggestions"><h3>Suggested questions</h3><div>{suggestions.map(q=><button key={q} onClick={()=>send(q)}>{q}</button>)}</div></div>
  <section className="assistant-chat" aria-label="Assistant conversation">
   <div className="assistant-chat-heading"><button type="button" onClick={()=>{setMessages([{role:"assistant",content:"Welcome to EcoLoop! 🌱"}]);setValue("")}}>New chat</button><strong>EcoLoop Assistant</strong><span><i/> Built-in help guide</span></div>
   <div className="assistant-messages">{messages.map((m,i)=><div key={i} className={`assistant-message ${m.role}`}><span className="assistant-avatar">{m.role==='assistant'?'🌱':'👤'}</span><div className="assistant-bubble">{m.content.split('\n').map((line,j)=><p key={j}>{line.startsWith('**')&&line.endsWith('**')?<strong>{line.slice(2,-2)}</strong>:line}</p>)}</div></div>)}</div>
   <form className="assistant-compose" onSubmit={e=>{e.preventDefault();send()}}><input value={value} onChange={e=>setValue(e.target.value)} placeholder="Ask EcoLoop Assistant..." aria-label="Your question"/><button type="submit" disabled={!value.trim()}>Send</button></form>
  </section>
  <footer className="assistant-footer">EcoLoop Assistant · Powered by Next Gen Impact Hub (NGIH)</footer>
 </main>
}
