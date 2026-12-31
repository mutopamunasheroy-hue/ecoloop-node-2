export const IDLE_TIMEOUT_MS = 3 * 60 * 60 * 1000

const LAST_ACTIVITY_KEY = 'ecoloop_last_activity_at'

export function getLastActivity() {
  try {
    return Number(window.localStorage.getItem(LAST_ACTIVITY_KEY)) || 0
  } catch {
    return 0
  }
}

export function recordActivity() {
  try {
    window.localStorage.setItem(LAST_ACTIVITY_KEY, String(Date.now()))
  } catch {
    // Continue using the active Supabase session if storage is unavailable.
  }
}

export function clearLastActivity() {
  try {
    window.localStorage.removeItem(LAST_ACTIVITY_KEY)
  } catch {
    // Nothing else is required.
  }
}
