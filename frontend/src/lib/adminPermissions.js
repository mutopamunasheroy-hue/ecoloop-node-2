export const ADMIN_ROLES = {
  PRIMARY: 'super_admin',
  SUPER_USER: 'super_user',
  ADMIN: 'admin',
  MEMBER: 'user',
}

export const ROLE_LABELS = {
  super_admin: 'Primary Super Admin',
  super_user: 'Super User',
  admin: 'Administrator / Coordinator',
  user: 'Ordinary Member',
}

const roleOf = role => String(role || 'user').trim().toLowerCase()

import { supabase } from './supabase'

export async function loadAdminContext() {
  const { data: { user }, error: authError } = await supabase.auth.getUser()
  if (authError || !user) return { user: null, profile: null, error: authError }

  const { data: profile, error: profileError } = await supabase
    .from('profiles')
    .select('*')
    .eq('id', user.id)
    .maybeSingle()

  return { user, profile, error: profileError }
}

export function isPrimarySuperAdmin(user, profile) {
  return Boolean(
    user?.id &&
    profile?.id &&
    String(user.id).toLowerCase() === String(profile.id).toLowerCase() &&
    roleOf(profile.role) === 'super_admin'
  )
}

export function isProtectedAccount(target, primaryAdminId) {
  return Boolean(
    target?.id &&
    primaryAdminId &&
    String(target.id).toLowerCase() === String(primaryAdminId).toLowerCase()
  )
}

export function canManageRoles(user, profile) {
  return Boolean(user?.id && profile?.id &&
    String(user.id) === String(profile.id) &&
    ['super_admin', 'super_user'].includes(roleOf(profile.role)))
}

export function canManageSuperUsers(user, profile) {
  return isPrimarySuperAdmin(user, profile)
}

export function allowedRolesFor(user, profile, target, primaryAdminId) {
  if (!canManageRoles(user, profile) || isProtectedAccount(target, primaryAdminId)) return []

  if (isPrimarySuperAdmin(user, profile)) {
    return ['user', 'admin', 'super_user']
  }

  if (roleOf(profile.role) === 'super_user') {
    if (['super_admin', 'super_user'].includes(roleOf(target?.role))) return []
    return ['user', 'admin']
  }

  return []
}

export function canManageContent(role) {
  return ['super_admin', 'super_user', 'admin'].includes(roleOf(role))
}

export function canManageAdvertisements(user, profile, advertisement) {
  if (isPrimarySuperAdmin(user, profile)) return true
  return Boolean(
    roleOf(profile?.role) === 'super_user' &&
    user?.id &&
    String(advertisement?.submitted_by || advertisement?.created_by) === String(user.id)
  )
}
