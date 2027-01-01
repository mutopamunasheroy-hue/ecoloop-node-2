import React from 'react'

const pillars = [
['🏛️ Governance & Civic Education','We promote informed, responsible and active citizenship through public speaking, debate, civic education, human rights awareness and community dialogue.'],
['🌍 Climate Action & Environment','We make environmental responsibility practical through climate awareness, environmental education, clean-ups, tree planting, waste management and recycling.'],
['💡 Business & Entrepreneurship','We support young people in developing ideas through entrepreneurship, financial and digital literacy, networking and mentorship.'],
['🤖 Technology, Innovation, Media & Arts','We use technology and creativity through digital literacy, content creation, digital storytelling and technology-driven solutions.']
]

const approaches = [
['Youth-led','Young people develop ideas, lead initiatives, organise activities and take responsibility for creating change.'],
['Practical and action-oriented','We connect knowledge with practical experiences and skills such as public speaking, entrepreneurship, digital communication and problem-solving.'],
['Cross-sector collaboration','We create opportunities for young people from different disciplines to work together, share knowledge and develop connected solutions.'],
['Self-sustaining initiative','We promote initiative, resourcefulness and responsible management of resources through partnerships and community participation.'],
['Accountability and documentation','We value transparency, appropriate records, reports and evidence of participation so progress can be understood and improved.']
]

const features = [
['♻️ Waste Management & Node Stations','Record plastic, paper, metal, glass, organic and electronic waste through structured collection stations.'],
['🌱 Community Challenges & Action Gallery','Participate in community challenges, submit evidence and showcase positive environmental action.'],
['🤝 EcoLoop Connect','Connect with others, communicate through chats and share stories around shared interests and action.'],
['📚 Learn & Grow','Access learning materials, environmental information and Eco Quizzes.'],
['🛍️ EcoLoop Market','Create listings, discover products and services, save items and communicate with sellers.'],
['🏆 Points & Recognition','Eligible activities can earn points and recognition for contributions and participation.'],
['🤖 EcoLoop Assistant','An in-platform guide to help users understand EcoLoop and navigate its features.']
]

function Cards({items}) {
 return <div className="about-ngih-grid">
  {items.map(([title,description]) => (
   <article className="eco-card" key={title}>
    <h3>{title}</h3><p>{description}</p>
   </article>
  ))}
 </div>
}

export default function AboutNGIH() {
 return (
  <div className="about-ngih">
   <header className="about-ngih-hero">
    <h2>About Next Gen Impact Hub</h2>
    <p>Creating a generation of youth who lead and influence across governance, economy, environment and technology.</p>
   </header>
   <section className="eco-card">
    <h2>Next Gen Impact Hub (NGIH)</h2>
    <p>Next Gen Impact Hub (NGIH) is a youth-led initiative established to create meaningful opportunities for young people to lead, contribute and influence the development of their communities.</p>
    <p>NGIH was born from the observation that young people often gain valuable leadership experience through schools, universities and youth structures, but their involvement frequently ends when their terms or positions come to an end. Their skills, networks, knowledge and experience are not always given space to grow into sustained community impact.</p>
    <p>NGIH seeks to bridge gaps between youth initiatives by creating a platform where young people can continue contributing, collaborate across disciplines and turn their abilities into practical action.</p>
    <p>We believe youth leadership should not be limited to holding a position or serving a particular term. It should be a continuous journey of learning, building, participating and influencing.</p>
   </section>
   <section className="eco-card">
    <h2>Our Vision</h2>
    <p>To create a generation of youth who lead and influence across governance, economy, environment and technology.</p>
    <p>We envision young people who are confident in their ability to shape decisions, develop solutions, create opportunities and contribute meaningfully to their communities.</p>
    <h2>Our Mission</h2>
    <p>To create a generation of youth who lead and influence across governance, economy, environment and technology.</p>
   </section>
   <section>
    <h2>Our Four Pillars</h2>
    <p>NGIH operates across four interconnected pillars, creating opportunities for young people to develop diverse skills and contribute to broader community progress.</p>
    <Cards items={pillars}/>
   </section>
   <section>
    <h2>How We Work</h2>
    <p>NGIH values participation, practical learning, initiative and accountability.</p>
    <Cards items={approaches}/>
   </section>
   <section className="eco-card">
    <h2>What Makes NGIH Different</h2>
    <p>NGIH looks beyond the idea that young people should only lead while they occupy a particular position. Leadership experience should become a foundation for continued contribution, not something left behind when a term ends.</p>
    <p>Our cross-sector approach recognises that young people have multiple abilities and interests. Civic discussions, environmental initiatives, business ideas, technology and creative media can reinforce one another rather than operate separately.</p>
    <p>We encourage young people to identify challenges, organise around ideas, use available resources and build initiatives that respond to real community needs.</p>
   </section>
   <section>
    <h2>EcoLoop — Turning Environmental Action into Impact</h2>
    <p>EcoLoop is a digital environmental and community engagement initiative developed under NGIH. It translates the Hub's commitment to youth-led environmental action and technology into a practical platform where individuals, communities, organisations and businesses can participate in environmental activities and connect with opportunities.</p>
    <p>EcoLoop brings together environmental action, education, community participation and digital engagement. Its purpose is to make responsible environmental practices easier to understand, participate in and track.</p>
    <Cards items={features}/>
    <p>Through these interconnected features, EcoLoop seeks to make environmental participation more accessible while bringing together learning, community engagement, technology and opportunities for positive action.</p>
    <article className="eco-card"><strong>EcoLoop reflects NGIH's belief that technology should do more than provide convenience. It can help people learn, participate, connect and turn everyday environmental action into measurable community impact.</strong></article>
   </section>
   <section className="eco-card">
    <h2>Our Identity</h2>
    <p>NGIH was founded by Munashe Roy Mutopa, whose vision was to create a platform where young people could continue developing their leadership, skills and influence beyond individual positions or terms of service.</p>
    <p>The idea behind NGIH was first conceived on 8 April 2026, recognised as the initiative's founding anniversary.</p>
    <p><strong>Founder & General Coordinator:</strong> Munashe Roy Mutopa</p>
    <p><strong>Founded:</strong> 8 April 2026</p>
   </section>
   <p>Next Gen Impact Hub is committed to building a generation of young people who do not simply wait for the future, but actively participate in shaping it.</p>
  </div>
 )
}
