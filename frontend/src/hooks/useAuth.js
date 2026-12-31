import { useEffect, useState } from 'react'
import { restoreSession, signOut } from '../lib/auth'
import { watchSession } from '../lib/session'
import {
  IDLE_TIMEOUT_MS,
  getLastActivity,
  recordActivity,
  clearLastActivity,
} from '../lib/sessionTimeout'

export function useAuth() {
  const [session, setSession] = useState(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    let active = true
    let ready = false
    let currentSession = null
    let signingOut = false
    let lastWrite = 0

    async function expireSession() {
      if (signingOut) return
      signingOut = true
      clearLastActivity()

      try {
        await signOut()
      } catch (error) {
        console.error('Automatic sign-out failed:', error)
      } finally {
        currentSession = null
        if (active) setSession(null)
        signingOut = false
      }
    }

    async function checkExpiry() {
      if (!currentSession || signingOut) return false

      const lastActivity = getLastActivity()
      if (lastActivity && Date.now() - lastActivity >= IDLE_TIMEOUT_MS) {
        await expireSession()
        return true
      }
      return false
    }

    function handleActivity() {
      if (!ready || !currentSession || signingOut) return

      const lastActivity = getLastActivity()
      if (lastActivity && Date.now() - lastActivity >= IDLE_TIMEOUT_MS) {
        void expireSession()
        return
      }

      if (Date.now() - lastWrite >= 30000 || !lastActivity) {
        recordActivity()
        lastWrite = Date.now()
      }
    }

    function handleResume() {
      if (!ready || !currentSession) return
      void checkExpiry().then((expired) => {
        if (!expired) handleActivity()
      })
    }

    const unsubscribe = watchSession((nextSession, event) => {
      currentSession = nextSession

      if (event === 'SIGNED_IN' && nextSession) {
        recordActivity()
        lastWrite = Date.now()
      }

      if (event === 'SIGNED_OUT' || !nextSession) {
        clearLastActivity()
      }

      if (active) setSession(nextSession)
    })

    const activityEvents = ['pointerdown', 'keydown', 'scroll', 'touchstart', 'click']
    activityEvents.forEach((event) =>
      window.addEventListener(event, handleActivity, { passive: true })
    )
    window.addEventListener('focus', handleResume)
    document.addEventListener('visibilitychange', () => {
      if (document.visibilityState === 'visible') handleResume()
    })

    let expiryTimer

    async function initialise() {
      try {
        const restoredSession = await restoreSession()

        if (!active) return

        currentSession = restoredSession

        if (restoredSession) {
          const lastActivity = getLastActivity()

          if (lastActivity && Date.now() - lastActivity >= IDLE_TIMEOUT_MS) {
            await expireSession()
          } else if (!lastActivity) {
            recordActivity()
            lastWrite = Date.now()
          }

          if (active) setSession(currentSession)
        } else {
          clearLastActivity()
          setSession(null)
        }
      } catch (error) {
        console.error('Session restoration failed:', error)
      } finally {
        if (active) {
          ready = true
          setLoading(false)
          expiryTimer = window.setInterval(() => {
            void checkExpiry()
          }, 30000)
        }
      }
    }

    void initialise()

    return () => {
      active = false
      unsubscribe()
      activityEvents.forEach((event) =>
        window.removeEventListener(event, handleActivity)
      )
      window.removeEventListener('focus', handleResume)
      document.removeEventListener('visibilitychange', handleResume)
      if (expiryTimer) window.clearInterval(expiryTimer)
    }
  }, [])

  return {
    session,
    user: session?.user ?? null,
    loading,
  }
}
