import { supabase } from './supabase'

export function watchSession(callback) {
  const { data } = supabase.auth.onAuthStateChange(
    (_event, session) => {
      callback(session)
    }
  )

  return () => data.subscription.unsubscribe()
}
