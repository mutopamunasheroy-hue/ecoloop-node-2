export const MAIN_NAVIGATION = [
  {
    id: 'home',
    label: 'Home',
    icon: '🏠',
    type: 'dashboard',
    pages: ['Home'],
  },
  {
    id: 'ecoloop',
    label: 'EcoLoop',
    icon: '♻️',
    pages: [
      'EcoLoop Nodes',
      'Record Waste',
      'Collection Management',
      'Environmental Impact',
    ],
  },
  {
    id: 'community',
    label: 'Community',
    icon: '👥',
    pages: [
      'Community Groups',
      'Challenges',
      'Action Gallery',
      'Leaderboard',
      'Notifications Centre',
    ],
  },
  {
    id: 'learn',
    label: 'Learn & Grow',
    icon: '📚',
    pages: [
      'Explore & Learn',
      'Eco Quizzes',
    ],
  },
  {
    id: 'market',
    label: 'EcoLoop Market',
    icon: '🛍️',
    category: 'EcoLoop Market',
    pages: [
      'Browse Market',
      'Create Listing',
      'My Listings',
      'Saved Listings',
      'Wanted Materials',
    ],
  },
  {
    id: 'assistant',
    label: 'EcoLoop Assistant',
    icon: '🤖',
    directPage: 'EcoLoop Assistant',
    pages: ['EcoLoop Assistant'],
  },
  {
    id: 'account',
    label: 'Account',
    icon: '👤',
    pages: [
      'My Profile',
      'About NGIH',
      'Help Centre',
    ],
  },
  {
    id: 'administration',
    label: 'Administration',
    icon: '🛡️',
    adminOnly: true,
    pages: [
      'Verify Contributions',
      'System Diagnostics',
      'Admin Studio',
      'Ad Center',
    ],
  },
]

export const SECTION_DETAILS = {
  EcoLoop: {
    icon: '♻️',
    colour: '#16864B',
    description: 'Manage your environmental activities and track your impact.',
  },
  Community: {
    icon: '👥',
    colour: '#E34B91',
    description: 'Connect, participate and make an impact alongside your community.',
  },
  'Learn & Grow': {
    icon: '📚',
    colour: '#3188D8',
    description: 'Discover learning resources and grow your environmental knowledge.',
  },
  'EcoLoop Market': {
    icon: '🛍️',
    colour: '#E69A27',
    description: 'Explore materials, listings and marketplace opportunities.',
  },
  Account: {
    icon: '👤',
    colour: '#8B5CC7',
    description: 'Manage your account and explore NGIH information.',
  },
  Administration: {
    icon: '🛡️',
    colour: '#C58A24',
    description: 'Authorised management and administration tools.',
  },
}

export const PAGE_DETAILS = {
  'EcoLoop Nodes': { icon: '📍', description: 'Explore environmental collection stations.' },
  'Record Waste': { icon: '♻️', description: 'Submit your environmental contributions.' },
  'Collection Management': { icon: '🚛', description: 'Manage collection activities.' },
  'Environmental Impact': { icon: '🌍', description: 'View environmental impact information.' },
  'Community Groups': { icon: '👥', description: 'Connect with environmental groups.' },
  Challenges: { icon: '🎯', description: 'Participate in environmental challenges.' },
  'Action Gallery': { icon: '📸', description: 'Explore community environmental activities.' },
  Leaderboard: { icon: '🏆', description: 'View community rankings.' },
  'Notifications Centre': { icon: '🔔', description: 'View your notifications.' },
  'Explore & Learn': { icon: '📚', description: 'Access environmental learning resources.' },
  'Eco Quizzes': { icon: '🧠', description: 'Test your environmental knowledge.' },
  'Browse Market': { icon: '🛍️', description: 'Explore marketplace listings.' },
  'Create Listing': { icon: '➕', description: 'Create a marketplace listing.' },
  'My Listings': { icon: '📋', description: 'Manage your listings.' },
  'Saved Listings': { icon: '🔖', description: 'View your saved listings.' },
  'Wanted Materials': { icon: '🔎', description: 'Explore requested materials.' },
  'EcoLoop Assistant': { icon: '🤖', description: 'Get help from your EcoLoop Assistant.' },
  'My Profile': { icon: '👤', description: 'View and manage your profile.' },
  'About NGIH': { icon: '🌱', description: 'Learn about Next Gen Impact Hub.' },
  'Help Centre': { icon: '❔', description: 'Find guidance and answers about using EcoLoop.' },
  'Verify Contributions': { icon: '✅', description: 'Review and verify contributions.' },
  'System Diagnostics': { icon: '⚙️', description: 'Monitor application systems.' },
  'Admin Studio': { icon: '🛠️', description: 'Manage authorised administration tools.' },
  'Ad Center': { icon: '📢', description: 'Manage EcoLoop advertisements.' },
}
