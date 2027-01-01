import { useEffect, useState } from 'react'
import { supabase } from '../lib/supabase'
import { MAIN_NAVIGATION, SECTION_DETAILS, PAGE_DETAILS } from '../data/navigation'
import AdSlot from './AdSlot'
import EcoQuizzes from './EcoQuizzes'
import HomeDashboard from './HomeDashboard'
import InstallEcoLoop from './InstallEcoLoop'
import LearnLibrary from './LearnLibrary'
import AdCenter from './AdCenter'
import AboutNGIH from './AboutNGIH'
import HelpCentre from './HelpCentre'
import SystemDiagnostics from './SystemDiagnostics'
import AdminStudio from './AdminStudio'
import EnvironmentalImpact from './EnvironmentalImpact'
import CollectionStations from './CollectionStations'
import NotificationsCentre from './NotificationsCentre'
import EcoLoopMarket from './EcoLoopMarket'
import VerifyContributions from './VerifyContributions'
import MyProfile from './MyProfile'
import WasteContribution from './WasteContribution'
import EcoLoopAssistant from './EcoLoopAssistant'
import ActionGallery from './ActionGallery'
import CommunityGroups from './CommunityGroups'
import Challenges from './Challenges'
import Leaderboard from './Leaderboard'
import './EcoLoopNavigation.css'

export default function EcoLoopNavigation({ user, onSignOut }) {
  const [role, setRole] = useState('user')
  const [section, setSection] = useState(null)
  const [page, setPage] = useState('Home')
  const [marketContactUser, setMarketContactUser] = useState(null)
  const [profile, setProfile] = useState(null)
  const [roleLoading, setRoleLoading] = useState(true)
  // ecoloop-attention-badges-v1
  const [attention, setAttention] = useState({
    chats: 0, notifications: 0, gallery: 0, verification: 0
  })

  useEffect(() => {
    let active = true

    async function loadAttention() {
      try {
        const uid = user.id
        const [conversations, personal, announcements, reads, pending, posts] =
          await Promise.all([
            supabase.from('direct_conversations').select('id,user_one_id,user_two_id')
              .or(`user_one_id.eq.${uid},user_two_id.eq.${uid}`),
            supabase.from('notifications').select('id')
              .eq('user_id', uid).eq('is_announcement', false),
            supabase.from('notifications').select('id')
              .is('user_id', null).eq('is_announcement', true),
            supabase.from('notification_reads').select('notification_id')
              .eq('user_id', uid),
            ['admin','super_admin','super_user'].includes(String(role).toLowerCase())
              ? supabase.from('waste_contributions').select('id', {count:'exact',head:true})
                  .eq('verification_status','pending')
              : Promise.resolve({count:0}),
            supabase.from('action_posts').select('id,created_at')
              .eq('status','published').order('created_at',{ascending:false}).limit(100)
          ])

        const readIds = new Set((reads.data || []).map(x => String(x.notification_id)))
        const unreadNotifications = [
          ...(personal.data || []), ...(announcements.data || [])
        ].filter(x => !readIds.has(String(x.id))).length

        let unreadChats = 0
        for (const c of conversations.data || []) {
          const latest = await supabase.from('direct_messages')
            .select('sender_id,created_at')
            .eq('conversation_id', c.id)
            .order('created_at', {ascending:false}).limit(50)

          const key = `ecoloop_chat_read_${uid}_${c.id}`
          const lastRead = localStorage.getItem(key) || ''
          const unread = (latest.data || []).filter(m =>
            m.sender_id !== uid && String(m.created_at || '') > lastRead
          ).length
          unreadChats += unread
        }

        const galleryKey = `ecoloop_gallery_seen_${uid}`
        const gallerySeen = localStorage.getItem(galleryKey) || new Date().toISOString()
        const newPosts = (posts.data || []).filter(p =>
          String(p.created_at || '') > gallerySeen
        ).length

        if (active) setAttention({
          chats: unreadChats,
          notifications: unreadNotifications,
          gallery: newPosts,
          verification: pending.count || 0
        })
      } catch (error) {
        console.warn('EcoLoop attention indicators could not refresh:', error)
      }
    }

    loadAttention()
    const timer = window.setInterval(loadAttention, 30000)
    return () => {
      active = false
      window.clearInterval(timer)
    }
  }, [user.id, role])


  useEffect(() => {
    let active = true

    async function loadProfile() {
      try {
        const { data, error } = await supabase
          .from('profiles')
          .select('role, full_name')
          .eq('id', user.id)
          .maybeSingle()

        if (error) throw error

        if (active && data) {
          const { data: isPrimary } = await supabase.rpc('is_primary_super_admin')
          setRole(data.role || 'user')
          setProfile({ ...data, is_primary_super_admin: isPrimary === true })
        }
      } catch (error) {
        console.error('Could not load EcoLoop profile:', error)
      } finally {
        if (active) setRoleLoading(false)
      }
    }

    loadProfile()
    return () => { active = false }
  }, [user.id])

  const isAdmin = ['admin', 'super_admin', 'super_user'].includes(
    String(role).toLowerCase()
  )

  const visibleNavigation = MAIN_NAVIGATION.filter(
    item => !item.adminOnly || isAdmin
  )

  const activeItem = MAIN_NAVIGATION.find(
    item => (item.category || item.label) === section
  )

  const activeSection = section ? SECTION_DETAILS[section] : null
  const displayName = profile?.full_name || user.user_metadata?.full_name || 'EcoLoop Member'

  function openSection(item) {
    if (item.adminOnly && !isAdmin) return

    if (item.id === 'home') {
      setSection(null)
      setPage('Home')
      return
    }

    if (item.directPage) {
      setSection(null)
      setPage(item.directPage)
      return
    }

    setSection(item.category || item.label)
    setPage('Home')
  }

  function openPage(name) {
    if (name === 'Action Gallery') {
      localStorage.setItem(`ecoloop_gallery_seen_${user.id}`, new Date().toISOString())
      setAttention(old => ({...old, gallery: 0}))
    }
    const currentRole = String(role || 'user').toLowerCase()
    const isAdminRole = ['admin', 'super_admin', 'super_user'].includes(currentRole)
    const canManageAds = ['super_admin', 'super_user'].includes(currentRole)

    if (
      ['Verify Contributions', 'System Diagnostics', 'Admin Studio'].includes(name)
      && !isAdminRole
    ) return

    if (name === 'Ad Center' && !canManageAds) return

    setPage(name)
  }

  function backToSection() {
    setPage('Home')
  }

  function backHome() {
    setSection(null)
    setPage('Home')
  }

  function contactMarketSeller(sellerId) {
    setMarketContactUser(sellerId)
    setSection(null)
    setPage('Community Groups')
  }

  function navigateTo(name) {
    setSection(null)
    setPage(name)
  }

  if (roleLoading) {
    return <main className="loading-screen">Loading EcoLoop...</main>
  }

  return (
    <main className="eco-app">
      <header className="eco-app-header">
        <div className="eco-brand">
          <img src="/IMG-20261028-WA0000.jpg" alt="EcoLoop icon" />
          <div>
            <strong>EcoLoop</strong>
            <span>Powered by Next Gen Impact Hub (NGIH)</span>
            <span>Turning everyday environmental action into measurable community impact.</span>
          </div>
        </div>
      </header>

      {!section && page === 'Home' && <InstallEcoLoop />}

      {/* ORIGINAL HOME DASHBOARD ENTRY */}
      {!section && page === 'Home' && (
        <>
          <section className="eco-home-hero">
            <span className="eco-hero-tag">NEXT GEN IMPACT HUB</span>
            <h1>♻️ Welcome to EcoLoop</h1>
            <p>Turning everyday environmental action into measurable community impact.</p>
          </section>

          <section className="eco-navigation">
            <h2>Explore EcoLoop</h2>
            <div className="eco-main-grid">
              {visibleNavigation.map(item => (
                <button
                  key={item.id}
                  type="button"
                  className={`eco-main-card eco-${item.id}`}
                  onClick={() => openSection(item)}
                >
                  <span>{item.icon}</span>
                  <strong>{item.label}</strong>
                  {item.id === 'community' && attention.chats > 0 &&
                    <span className="eco-attention-badge">{attention.chats > 99 ? '99+' : attention.chats}</span>}
                  {item.id === 'administration' && attention.verification > 0 &&
                    <span className="eco-attention-badge eco-attention-orange">{attention.verification > 99 ? '99+' : attention.verification}</span>}
                </button>
              ))}
            </div>
          </section>

          <HomeDashboard user={user} navigateTo={navigateTo} onSignOut={onSignOut} />
        </>
      )}

      {/* SECTION LANDING: ONLY VISIBLE UNTIL A SUBSECTION IS SELECTED */}
      {section && page === 'Home' && activeSection && (
        <section className="eco-section-view">
          <div className="eco-section-hero" style={{ background: activeSection.colour }}>
            <span>{activeSection.icon}</span>
            <h1>{section}</h1>
            <p>{activeSection.description}</p>
          </div>

          <button type="button" className="eco-back-button" onClick={backHome}>
            ← Back to Home
          </button>


          <h2 className="eco-subsection-heading">Explore this section</h2>

          <div className="eco-subsection-grid">
            {(activeItem?.pages || [])
              .filter(name => name !== 'Ad Center' || ['super_admin', 'super_user'].includes(String(role).toLowerCase()))
              .map(name => {
              const details = PAGE_DETAILS[name] || {}
              const displayName = name === 'Community Groups' ? 'EcoLoop Connect' : name

              return (
                <button
                  key={name}
                  type="button"
                  className="eco-subsection-card"
                  style={{ background: activeSection.colour }}
                  onClick={() => openPage(name)}
                >
                  <span>{details.icon || '📌'}</span>
                  <span>
                    <strong>{displayName}</strong>
                    <small>{details.description || 'Open this section.'}</small>
                    {name === 'Community Groups' && attention.chats > 0 &&
                      <span className="eco-attention-badge">{attention.chats} unread</span>}
                    {name === 'Notifications Centre' && attention.notifications > 0 &&
                      <span className="eco-attention-badge">{attention.notifications} unread</span>}
                    {name === 'Action Gallery' && attention.gallery > 0 &&
                      <span className="eco-attention-badge eco-attention-green">NEW · {attention.gallery}</span>}
                    {name === 'Verify Contributions' && attention.verification > 0 &&
                      <span className="eco-attention-badge eco-attention-orange">{attention.verification} pending</span>}
                  </span>
                </button>
              )
            })}
          </div>
        </section>
      )}

      {/* SELECTED SUBSECTION: LANDING CARDS ARE HIDDEN HERE */}
      {page !== 'Home' && (
        <section className="eco-module-placeholder">
          <button
            type="button"
            className="eco-back-button"
            onClick={section ? backToSection : backHome}
          >
            ← Back to {section || 'Home'}
          </button>

          <h1>{page === 'Community Groups' ? 'EcoLoop Connect' : page}</h1>
          <p>{PAGE_DETAILS[page]?.description || 'EcoLoop section.'}</p>

          {page === 'Community Groups' && (
            <AdSlot placement="community" user={user} onNavigate={navigateTo} />
          )}
          {page === 'Explore & Learn' && (
            <AdSlot placement="learn_grow" user={user} onNavigate={navigateTo} />
          )}
          {page.startsWith('Browse') && (
            <AdSlot placement="ecoloop_market" user={user} onNavigate={navigateTo} />
          )}

          {page === 'Leaderboard' ? <Leaderboard onBack={backToSection} /> :
          page === 'Action Gallery' ? <ActionGallery user={{...user,role}} role={role} /> :
          page === 'Explore & Learn' ? <LearnLibrary user={user} role={role} /> :
          page === 'Eco Quizzes' ? <><EcoQuizzes user={{...user,role}} /></> :
          ['EcoLoop Nodes','Collection Management'].includes(page) ? <CollectionStations user={user} role={role} /> :
          page === 'Record Waste' ? <WasteContribution user={user} role={role} /> :
          page === 'Environmental Impact' ? <EnvironmentalImpact user={user} role={role} /> :
          page === 'Community Groups' ? <CommunityGroups user={user} role={role} initialChatUserId={marketContactUser} onInitialChatHandled={() => setMarketContactUser(null)} /> :
          page === 'Challenges' ? <Challenges user={user} role={role} /> :
          page === 'Notifications Centre' ? <NotificationsCentre user={user} role={role} /> :
          ['Browse Market','Create Listing','My Listings','Saved Listings','Wanted Materials'].includes(page) ? <EcoLoopMarket user={user} role={role} page={page} onContactSeller={contactMarketSeller} /> :
          page === 'EcoLoop Assistant' ? <EcoLoopAssistant user={user} role={role} /> :
          page === 'My Profile' ? <MyProfile user={user} role={role} onSignOut={onSignOut} /> :
          page === 'About NGIH' ? <AboutNGIH /> :
          page === 'Help Centre' ? <HelpCentre /> :
          page === 'Verify Contributions' ? <VerifyContributions user={user} role={role} /> :
          page === 'System Diagnostics' ? <SystemDiagnostics user={user} role={role} /> :
          page === 'Admin Studio' ? <AdminStudio user={user} role={role} profile={profile} /> :
          page === 'Ad Center' ? <AdCenter user={user} role={role} profile={profile} /> :
          <div className="eco-module-connection-notice"><strong>{page}</strong><p>This feature has no matching React component yet.</p></div>}
        </section>
      )}

      <footer className="eco-app-footer">
        <div className="eco-footer-logos">
          <img src="/IMG-20261028-WA0000.jpg" alt="Next Gen Impact Hub logo" />
          <img src="/ecoloop-icon-512.png" alt="EcoLoop icon" />
        </div>
        <strong>♻️ EcoLoop</strong>
        <span>Powered by Next Gen Impact Hub (NGIH)</span>
        <span>Designed by Munashe Roy Mutopa — Founder &amp; General Coordinator</span>
        <span>Version 2.0</span>
        <span>© 2026 Next Gen Impact Hub. All rights reserved.</span>
      </footer>
    </main>
  )
}
