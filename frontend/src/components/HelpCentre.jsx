import { useMemo, useState } from 'react'
import './HelpCentre.css'

const articles = [
  {
    category: 'Understanding EcoLoop',
    icon: '♻️',
    description: 'Discover what EcoLoop is and why it exists.',
    items: [
      ['What is EcoLoop?', 'EcoLoop is a digital environmental action and community impact platform developed by Next Gen Impact Hub (NGIH). It brings environmental participation, waste contributions, collection activities, learning, community engagement and marketplace opportunities together in one place.'],
      ['What is the purpose of EcoLoop?', 'EcoLoop aims to make everyday environmental action easier to participate in, document and understand. It connects individual actions with broader community environmental participation and measurable impact.'],
      ['Who can use EcoLoop?', 'EcoLoop is designed for individuals, businesses and organisations interested in environmental action, waste management, community participation and learning. Available features may depend on your account permissions.'],
      ['What is NGIH?', 'Next Gen Impact Hub (NGIH) is the organisation behind EcoLoop. Its work focuses on Governance & Civic Education, Climate Action & Environment, Business & Entrepreneurship, and Technology, Innovation, Media & Arts.'],
      ['Does EcoLoop only focus on recycling?', 'No. Waste contributions and environmental action are important parts of EcoLoop, but the platform also supports learning, community participation, environmental awareness and opportunities to connect around materials.'],
    ],
  },
  {
    category: 'Getting Started',
    icon: '🚀',
    description: 'Learn how to enter and navigate the platform.',
    items: [
      ['How do I get started?', 'Create an account or sign in. Once inside EcoLoop, begin with the Home dashboard and Explore EcoLoop section. These provide access to the platform modules and available activities.'],
      ['How do I navigate EcoLoop?', 'Use the main navigation cards on the Home page to open sections such as EcoLoop, Community, Learn & Grow, EcoLoop Market and Account. Select a card within a section to open its feature. Use the Back button to return to the previous section.'],
      ['What can I find on the Home dashboard?', 'The Home dashboard provides an entry point to EcoLoop features and may display your welcome information, activity summaries, environmental information, community rankings, promotions and quick actions.'],
      ['Why can some people see options that I cannot?', 'Some features are restricted by account role or permissions. Administration tools, for example, are only available to authorised accounts.'],
      ['Can I use EcoLoop on my phone?', 'EcoLoop is designed to work through a mobile-friendly browser and supports installation as a web app on compatible devices. Installation availability and instructions depend on your browser and device.'],
    ],
  },
  {
    category: 'EcoLoop Nodes',
    icon: '📍',
    description: 'Understand collection points and local environmental participation.',
    items: [
      ['What are EcoLoop Nodes?', 'EcoLoop Nodes represent environmental collection points or stations that help connect environmental contributions with collection locations. They provide a way to identify where relevant collection activities take place.'],
      ['Why are collection stations important?', 'Collection stations help organise environmental collection activities and provide location context for recorded contributions.'],
      ['How do I find collection stations?', 'Open the EcoLoop section and select EcoLoop Nodes. Explore the available station information displayed in the application.'],
      ['What if I cannot find a suitable station?', 'Check the available station information and confirm that you are using the correct location. If the station you need is not listed, contact the EcoLoop team with the location details.'],
    ],
  },
  {
    category: 'Recording Waste Contributions',
    icon: '♻️',
    description: 'Learn about recording and submitting environmental contributions.',
    items: [
      ['What is a waste contribution?', 'A waste contribution is an environmental activity recorded on EcoLoop to document material collected or contributed through the platform.'],
      ['How do I record a contribution?', 'Open EcoLoop and select Record Waste. Follow the fields and instructions presented in the contribution form, provide the requested material and collection information, and submit the entry.'],
      ['Why does EcoLoop ask for a material type?', 'Material information helps classify contributions and makes recorded environmental activity easier to organise and understand.'],
      ['Why is weight requested?', 'Weight provides a measurable record of the amount of material associated with a contribution. Enter the information requested by the form as accurately as possible.'],
      ['What does Pending Verification mean?', 'It means a submitted contribution is awaiting the required review or verification. A pending entry should not be treated as verified environmental impact.'],
      ['When does a contribution count as verified impact?', 'A contribution counts towards verified impact only after the applicable verification process has been completed and its status updated.'],
      ['What if I submitted incorrect information?', 'Contact the EcoLoop team and provide the relevant contribution details so the issue can be reviewed. Do not submit repeated entries simply to correct an existing record.'],
    ],
  },
  {
    category: 'Collection Management',
    icon: '🚛',
    description: 'Explore the organisation of collection activities.',
    items: [
      ['What is Collection Management?', 'Collection Management is the EcoLoop area for working with collection-related information and activities associated with environmental collection stations.'],
      ['How is it different from Record Waste?', 'Record Waste is used to submit a contribution. Collection Management focuses on collection-related information and management activities.'],
      ['Who can manage collection information?', 'Access to management functions depends on the permissions available to your account. Some management actions may be restricted to authorised users.'],
      ['What if collection information appears incorrect?', 'Contact the EcoLoop team and identify the station or collection information that needs attention.'],
    ],
  },
  {
    category: 'Environmental Impact',
    icon: '🌍',
    description: 'Understand how EcoLoop presents environmental results.',
    items: [
      ['What is Environmental Impact?', 'Environmental Impact presents information about environmental contributions recorded through EcoLoop and the measurable results associated with those activities.'],
      ['What is verified waste?', 'Verified waste refers to material contributions that have completed the applicable verification process.'],
      ['Why is verified impact different from submitted contributions?', 'Submitted contributions may still be awaiting review. Verified impact reflects records that have passed the relevant verification process.'],
      ['Why might my impact figures change?', 'Figures can change as contributions are reviewed, verified or updated. The displayed information depends on the records available to the platform.'],
      ['Does a displayed figure represent all environmental activity in my community?', 'Not necessarily. Platform figures represent the records available within EcoLoop, not automatically every environmental activity taking place outside the platform.'],
    ],
  },
  {
    category: 'Community and EcoLoop Connect',
    icon: '👥',
    description: 'Discover how communities can participate and collaborate.',
    items: [
      ['What is EcoLoop Connect?', 'EcoLoop Connect is the community groups experience within EcoLoop. It provides a space for community-oriented participation and connections around environmental action.'],
      ['How do I access EcoLoop Connect?', 'Open Community from the Home page and select Community Groups, which is displayed as EcoLoop Connect.'],
      ['What are community groups for?', 'Community groups can help people connect around shared environmental interests, activities and participation. Available functions depend on the features enabled in the application.'],
      ['How can I participate in community activities?', 'Explore the Community section for available groups, challenges, activities and other participation features. Follow the instructions displayed within each feature.'],
      ['Can organisations participate?', 'EcoLoop is intended to support participation by individuals, businesses and organisations. The available account permissions determine which functions each account can use.'],
    ],
  },
  {
    category: 'Challenges and Action Gallery',
    icon: '🎯',
    description: 'Explore environmental activities and community showcases.',
    items: [
      ['What are EcoLoop Challenges?', 'Challenges provide a way to engage with environmental activities and encourage participation around shared objectives.'],
      ['Where do I find challenges?', 'Open Community and select Challenges. Review the information and participation instructions displayed for each available challenge.'],
      ['What is the Action Gallery?', 'The Action Gallery is a space for exploring environmental activities and actions represented within the EcoLoop community.'],
      ['Can I use the gallery to learn from others?', 'Yes. The gallery can help users discover examples of community environmental participation and activities.'],
    ],
  },
  {
    category: 'Points and Leaderboard',
    icon: '🏆',
    description: 'Understand platform points and community rankings.',
    items: [
      ['What is the EcoLoop Leaderboard?', 'The Leaderboard presents rankings based on eligible activity and the points recorded by EcoLoop.'],
      ['Where can I view the leaderboard?', 'Open Community and select Leaderboard.'],
      ['How are points awarded?', 'Points are governed by the platform rules and the eligibility of recorded activities. Where verification is required, an unverified contribution should not be assumed to have earned verified points.'],
      ['Why has my ranking changed?', 'Rankings can change when eligible activity or points are added or updated for participating accounts.'],
      ['Does the leaderboard measure every environmental action?', 'No. It reflects eligible activity recorded by EcoLoop and should not be interpreted as a complete measurement of every action outside the platform.'],
    ],
  },
  {
    category: 'Learn and Explore',
    icon: '📚',
    description: 'Find educational resources and learning opportunities.',
    items: [
      ['What is Explore & Learn?', 'Explore & Learn is the educational area of EcoLoop. It provides access to learning resources intended to build knowledge and awareness.'],
      ['How do I access learning resources?', 'Open Learn & Grow from the Home page and select Explore & Learn. Browse the resources available there.'],
      ['What subjects can I learn about?', 'Learning content may cover environmental awareness, sustainability, governance, civic education, business, entrepreneurship, technology, innovation and other relevant subjects.'],
      ['Is learning part of EcoLoop’s environmental mission?', 'Yes. Education and awareness help people understand environmental issues and make informed contributions to their communities.'],
    ],
  },
  {
    category: 'Eco Quizzes',
    icon: '🧠',
    description: 'Understand the quiz experience and its learning pillars.',
    items: [
      ['What are Eco Quizzes?', 'Eco Quizzes is an interactive learning feature designed to help users explore topics, test their understanding and engage with educational questions.'],
      ['Where do I find Eco Quizzes?', 'Open Learn & Grow and select Eco Quizzes.'],
      ['What are the four learning pillars?', 'The four pillars are Climate Action & Environment; Governance & Civic Education; Business & Entrepreneurship; and Technology, Innovation, Media & Arts.'],
      ['Can quizzes cover different topics?', 'Yes. The quiz experience is organised around learning topics and pillars. The available questions depend on the content published in EcoLoop.'],
      ['Can users contribute questions?', 'Question contribution and management depend on the quiz functions and permissions available in the application. Follow the options shown in the quiz interface.'],
      ['What if a quiz question appears incorrect?', 'Report the question to the EcoLoop team and include its topic and wording so it can be reviewed.'],
    ],
  },
  {
    category: 'EcoLoop Market',
    icon: '🛍️',
    description: 'Learn about materials, listings and marketplace features.',
    items: [
      ['What is EcoLoop Market?', 'EcoLoop Market is a platform area for exploring material listings and marketplace opportunities connected to the wider environmental and circular-economy ecosystem.'],
      ['How do I browse listings?', 'Open EcoLoop Market and select Browse Market. Explore the available listings and their displayed information.'],
      ['How do I create a listing?', 'Select Create Listing and follow the form instructions. Provide accurate information about the material or item being listed.'],
      ['Where can I manage my listings?', 'Select My Listings under EcoLoop Market to view the listings associated with your account.'],
      ['What are Saved Listings?', 'Saved Listings provides access to listings you have saved for later reference.'],
      ['What are Wanted Materials?', 'Wanted Materials displays material requests or interests published through the marketplace.'],
      ['Does EcoLoop guarantee a transaction?', 'No. A listing does not by itself guarantee a transaction, payment or agreement. Users should review the information and any applicable arrangements independently.'],
    ],
  },
  {
    category: 'EcoLoop Assistant',
    icon: '🤖',
    description: 'Understand the AI assistant and how it differs from this Help Centre.',
    items: [
      ['What is EcoLoop Assistant?', 'EcoLoop Assistant is the AI assistance feature within EcoLoop. It provides a conversational way to ask questions and seek guidance.'],
      ['How do I access it?', 'Select EcoLoop Assistant from the main Home navigation.'],
      ['How is it different from the Help Centre?', 'The Help Centre contains organised articles and guidance about the platform. EcoLoop Assistant offers a conversational experience for asking questions. They complement each other and serve different purposes.'],
      ['Can the assistant replace official support?', 'No. For account-specific issues, incorrect records or matters requiring review by the EcoLoop team, use the official support contact provided in this Help Centre.'],
    ],
  },
  {
    category: 'Account and Profile',
    icon: '👤',
    description: 'Manage your account and understand profile information.',
    items: [
      ['Where can I view my profile?', 'Open Account and select My Profile.'],
      ['What is the purpose of my profile?', 'Your profile contains account information associated with your EcoLoop membership. The information and settings available depend on your account.'],
      ['How do I update profile information?', 'Open My Profile and use the available profile settings. Only fields made available by the application can be edited there.'],
      ['How do I sign out?', 'Open your profile and use the sign-out option provided by EcoLoop.'],
      ['Why is some profile information unavailable?', 'Some information may be managed by the platform or restricted according to account permissions.'],
      ['Where can I learn about NGIH?', 'Open Account and select About NGIH to learn about the organisation behind EcoLoop.'],
    ],
  },
  {
    category: 'Installation and Technical Support',
    icon: '📱',
    description: 'Get help with access, installation and common technical problems.',
    items: [
      ['Can I install EcoLoop on my device?', 'EcoLoop supports installation as a web app on compatible devices and browsers. The installation process varies by device and browser.'],
      ['Why does installation look different on my phone?', 'Installation prompts and options depend on your browser and operating system. Some browsers provide an automatic installation prompt while others use a browser menu.'],
      ['I cannot sign in. What should I do?', 'Check that you are using the correct account details and that your internet connection is working. If the issue continues, contact the EcoLoop team.'],
      ['A page is not loading. What should I do?', 'Check your connection and refresh the page. If the problem continues, note which page is affected and contact the EcoLoop team.'],
      ['Why is a feature unavailable?', 'A feature may be restricted by account permissions, may not have available content, or may require further attention from the platform team.'],
      ['How do I report a technical problem?', 'Contact the EcoLoop team. Include the page name, a brief description of the problem and what you were trying to do. Never send your password or private authentication codes.'],
    ],
  },
]

export default function HelpCentre() {
  const [search, setSearch] = useState('')
  const [activeCategory, setActiveCategory] = useState('All topics')

  const filteredArticles = useMemo(() => {
    const term = search.trim().toLowerCase()

    return articles
      .filter(group => activeCategory === 'All topics' || group.category === activeCategory)
      .map(group => ({
        ...group,
        items: group.items.filter(([question, answer]) =>
          !term || `${group.category} ${group.description} ${question} ${answer}`
            .toLowerCase().includes(term)
        ),
      }))
      .filter(group => group.items.length > 0)
  }, [search, activeCategory])

  const totalArticles = articles.reduce((total, group) => total + group.items.length, 0)

  return (
    <div className="eco-help-centre">
      <header className="eco-help-hero">
        <span className="eco-help-kicker">ECOLOOP SUPPORT AND GUIDANCE</span>
        <h2>How can we help you?</h2>
        <p>
          Welcome to the EcoLoop Help Centre. Discover what EcoLoop does,
          understand its features and find guidance on using the platform.
        </p>
        <div className="eco-help-search">
          <span aria-hidden="true">🔎</span>
          <input
            type="search"
            value={search}
            onChange={event => setSearch(event.target.value)}
            placeholder="Search questions, features or topics..."
            aria-label="Search Help Centre articles"
          />
          {search && (
            <button type="button" onClick={() => setSearch('')} aria-label="Clear search">
              ×
            </button>
          )}
        </div>
        <div className="eco-help-stats">
          <span>{articles.length} help topics</span>
          <span>{totalArticles} guidance articles</span>
        </div>
      </header>

      <section className="eco-help-intro">
        <span>🌱</span>
        <div>
          <h3>One platform. Multiple ways to make an impact.</h3>
          <p>
            EcoLoop brings environmental contributions, collection activities,
            community participation, learning and marketplace opportunities
            together. Use these guides to understand each part of the platform
            and how the features fit together.
          </p>
        </div>
      </section>

      <div className="eco-help-category-heading">
        <h3>Browse help topics</h3>
        <button
          type="button"
          className={activeCategory === 'All topics' ? 'active' : ''}
          onClick={() => setActiveCategory('All topics')}
        >
          All topics
        </button>
      </div>

      <nav className="eco-help-category-list" aria-label="Help categories">
        {articles.map(group => (
          <button
            type="button"
            key={group.category}
            className={activeCategory === group.category ? 'active' : ''}
            onClick={() => setActiveCategory(group.category)}
          >
            <span>{group.icon}</span>
            {group.category}
          </button>
        ))}
      </nav>

      <div className="eco-help-results">
        {filteredArticles.map(group => (
          <section className="eco-help-group" key={group.category}>
            <div className="eco-help-group-heading">
              <span>{group.icon}</span>
              <div>
                <h3>{group.category}</h3>
                <p>{group.description}</p>
              </div>
            </div>
            {group.items.map(([question, answer]) => (
              <details className="eco-help-question" key={question}>
                <summary>{question}<span aria-hidden="true">＋</span></summary>
                <p>{answer}</p>
              </details>
            ))}
          </section>
        ))}

        {filteredArticles.length === 0 && (
          <div className="eco-help-empty">
            <span>🔎</span>
            <strong>No matching articles found</strong>
            <p>Try a different search term or select another help category.</p>
            <button type="button" onClick={() => {
              setSearch('')
              setActiveCategory('All topics')
            }}>
              View all help topics
            </button>
          </div>
        )}
      </div>

      <section className="eco-help-contact">
          <span>✉️</span>
          <div>
            <h3>Still need assistance?</h3>
            <p>
              If you cannot find the answer you need, contact the EcoLoop team.
              Include the feature you were using and a clear description of the issue.
            </p>
            <a href="https://wa.me/263776537793?text=Hello%20NGIH%20Support%20Team%2C%0A%0AI%20still%20need%20assistance%20with%20EcoLoop.%0A%0AThe%20issue%20I%20need%20help%20with%20is%3A%0A%0A%5BPlease%20describe%20your%20issue%20here.%5D%0A%0AThank%20you." target="_blank" rel="noopener noreferrer">
              WhatsApp NGIH Support
            </a>
            <a href="tel:+263776537793">
              Call NGIH Support
            </a>
            <a href="mailto:nextgenimpacthubngih@gmail.com?subject=EcoLoop%20Support%20Request&body=Hello%20NGIH%20Support%20Team%2C%0A%0AI%20still%20need%20assistance%20with%20EcoLoop.%0A%0AThe%20issue%20I%20need%20help%20with%20is%3A%0A%0A%5BPlease%20describe%20your%20issue%20here.%5D%0A%0AThank%20you.">
              Email the EcoLoop team
            </a>
            <small>WhatsApp &amp; Calls: +263 776 537 793</small>
            <small>nextgenimpacthubngih@gmail.com</small>
          </div>
        </section>
    </div>
  )
}
