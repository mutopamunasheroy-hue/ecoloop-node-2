import { createContext, useContext } from 'react'
import { useAuth } from '../hooks/useAuth'
import { signIn, registerAccount, signOut } from '../lib/auth'

const AuthContext = createContext(null)

export function AuthProvider({ children }) {
  const auth = useAuth()

  const value = {
    ...auth,
    signIn,
    registerAccount,
    signOut,
  }

  return (
    <AuthContext.Provider value={value}>
      {children}
    </AuthContext.Provider>
  )
}

export function useAuthContext() {
  const context = useContext(AuthContext)

  if (!context) {
    throw new Error('useAuthContext must be used inside AuthProvider')
  }

  return context
}
