import { useEffect, useState } from 'react'
import { restoreSession } from '../lib/auth'
import { watchSession } from '../lib/session'

export function useAuth() {
  const [session, setSession] = useState(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    let active = true

    restoreSession()
      .then((currentSession) => {
        if (active) setSession(currentSession)
      })
      .catch((error) => {
        console.error('Session restoration failed:', error)
      })
      .finally(() => {
        if (active) setLoading(false)
      })

    const unsubscribe = watchSession((nextSession) => {
      if (active) setSession(nextSession)
    })

    return () => {
      active = false
      unsubscribe()
    }
  }, [])

  return {
    session,
    user: session?.user ?? null,
    loading,
  }
}
