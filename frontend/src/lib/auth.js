import { supabase } from './supabase'
import { clearLastActivity } from './sessionTimeout'

export async function signIn(email, password) {
  const { data, error } = await supabase.auth.signInWithPassword({
    email: email.trim(),
    password,
  })

  if (error) throw error
  return data
}

export async function registerAccount(form) {
  if (form.password !== form.confirmPassword) {
    throw new Error('Passwords do not match.')
  }

  if (form.password.length < 8) {
    throw new Error('Password must contain at least 8 characters.')
  }

  if (form.username.trim().length < 3 || /\s/.test(form.username)) {
    throw new Error('Username must contain at least 3 characters and no spaces.')
  }

  const { data, error } = await supabase.auth.signUp({
    email: form.email.trim(),
    password: form.password,
    options: {
      data: {
        full_name: form.fullName.trim(),
        name: form.fullName.trim(),
        display_name: form.fullName.trim(),
        username: form.username.trim(),
        account_type: form.accountType.toLowerCase(),
        country: form.country,
        location: form.location,
        timezone: form.timezone,
      },
    },
  })

  if (error) throw error
  return data
}

export async function restoreSession() {
  const { data, error } = await supabase.auth.getSession()
  if (error) throw error
  return data.session
}

export async function signOut() {
  clearLastActivity()
  const { error } = await supabase.auth.signOut()
  if (error) throw error
}
