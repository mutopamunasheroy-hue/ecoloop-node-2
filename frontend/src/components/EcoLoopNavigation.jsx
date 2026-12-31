import { useEffect, useState } from 'react'
import { supabase } from '../lib/supabase'
import { MAIN_NAVIGATION, SECTION_DETAILS, PAGE_DETAILS } from '../data/navigation'
import AdSlot from './AdSlot'
import EcoQuizzes from './EcoQuizzes'
import HomeDashboard from './HomeDashboard'
import LearnLibrary from './LearnLibrary'
import AdCenter from './AdCenter'
import AboutNGIH from './AboutNGIH'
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
  const [profile, setProfile] = useState(null)
  const [roleLoading, setRoleLoading] = useState(true)
  const [signOutError, setSignOutError] = useState('')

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
        <div className="eco-user-controls">
          <span>{displayName}</span>
          <button
            type="button"
            onClick={async () => {
              setSignOutError('')
              try {
                await onSignOut?.()
              } catch (error) {
                setSignOutError(error?.message || 'Could not sign out. Please try again.')
              }
            }}
          >
            Log Out
          </button>
          {signOutError && <span role="alert">{signOutError}</span>}
        </div>
      </header>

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
          page === 'Community Groups' ? <CommunityGroups user={user} role={role} /> :
          page === 'Challenges' ? <Challenges user={user} role={role} /> :
          page === 'Notifications Centre' ? <NotificationsCentre user={user} role={role} /> :
          ['Browse Market','Create Listing','My Listings','Saved Listings','Wanted Materials'].includes(page) ? <EcoLoopMarket user={user} role={role} page={page} /> :
          page === 'EcoLoop Assistant' ? <EcoLoopAssistant user={user} role={role} /> :
          page === 'My Profile' ? <MyProfile user={user} role={role} /> :
          page === 'About NGIH' ? <AboutNGIH /> :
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
