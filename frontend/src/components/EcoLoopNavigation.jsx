import { useEffect, useState } from 'react'
import { supabase } from '../lib/supabase'
import { MAIN_NAVIGATION, SECTION_DETAILS, PAGE_DETAILS } from '../data/navigation'
import './EcoLoopNavigation.css'

const HOME_COLOUR = '#7544D8'

export default function EcoLoopNavigation({ user, onSignOut }) {
  const [role, setRole] = useState('user')
  const [section, setSection] = useState(null)
  const [page, setPage] = useState('Home')

  useEffect(() => {
    let active = true

    async function loadRole() {
      const { data } = await supabase
        .from('profiles')
        .select('role')
        .eq('id', user.id)
        .maybeSingle()

      if (active && data?.role) setRole(data.role)
    }

    loadRole()
    return () => { active = false }
  }, [user.id])

  const isAdmin = ['admin', 'super_admin'].includes(role)

  function openSection(item) {
    if (item.id === 'home') {
      setSection(null)
      setPage('Home')
      return
    }

    if (item.adminOnly && !isAdmin) return

    if (item.directPage) {
      setSection(null)
      setPage(item.directPage)
      return
    }

    setSection(item.category || item.label)
    setPage('Home')
  }

  function openPage(name) {
    if (name === 'Community Groups') name = 'Community Groups'
    setPage(name)
  }

  function backHome() {
    setSection(null)
    setPage('Home')
  }

  const activeSection = section
    ? SECTION_DETAILS[section]
    : null

  const activeItem = MAIN_NAVIGATION.find(
    item => (item.category || item.label) === section
  )

  const visibleNavigation = MAIN_NAVIGATION.filter(
    item => !item.adminOnly || isAdmin
  )

  return (
    <main className="eco-app">
      <header className="eco-app-header">
        <div className="eco-brand">
          <img src="/ecoloop-icon-512.png" alt="EcoLoop" />
          <div>
            <strong>EcoLoop</strong>
            <span>Turning everyday environmental action into measurable community impact.</span>
          </div>
        </div>
        <div className="eco-user-controls">
          <span>{user.email}</span>
          <button onClick={onSignOut}>Sign out</button>
        </div>
      </header>

      {page === 'Home' && !section && (
        <>
          <section className="eco-home-hero">
            <span className="eco-hero-tag">YOUR COMMUNITY. YOUR IMPACT.</span>
            <h1>Welcome to EcoLoop</h1>
            <p>Turning everyday environmental action into measurable community impact.</p>
          </section>

          <section className="eco-navigation">
            <h2>Explore EcoLoop</h2>
            <div className="eco-main-grid">
              {visibleNavigation.map(item => (
                <button
                  key={item.id}
                  className={`eco-main-card eco-${item.id}`}
                  onClick={() => openSection(item)}
                >
                  <span>{item.icon}</span>
                  <strong>{item.label}</strong>
                </button>
              ))}
            </div>
          </section>
        </>
      )}

      {section && activeSection && (
        <section className="eco-section-view">
          <div
            className="eco-section-hero"
            style={{ background: activeSection.colour }}
          >
            <span>{activeSection.icon}</span>
            <h1>{section}</h1>
            <p>{activeSection.description}</p>
          </div>

          <button className="eco-back-button" onClick={backHome}>
            ← Back to Home
          </button>

          <h2 className="eco-subsection-heading">Explore this section</h2>

          <div className="eco-subsection-grid">
            {(activeItem?.pages || []).map(name => {
              const details = PAGE_DETAILS[name] || {}
              const displayName = name === 'Community Groups'
                ? 'EcoLoop Connect'
                : name

              return (
                <button
                  key={name}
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

      {page !== 'Home' && (
        <section className="eco-module-placeholder">
          <button className="eco-back-button" onClick={backHome}>
            ← Back to Home
          </button>
          <h1>{page === 'Community Groups' ? 'EcoLoop Connect' : page}</h1>
          <p>This module is being connected to the existing EcoLoop functionality.</p>
        </section>
      )}

      <footer className="eco-app-footer">
        <strong>Powered by Next Gen Impact Hub (NGIH)</strong>
        <span>EcoLoop · An initiative of NGIH</span>
      </footer>
    </main>
  )
}
