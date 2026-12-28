import { useState } from 'react'
import { useAuthContext } from './context/AuthContext'
import './App.css'

const ACCOUNT_TYPES = ['Individual', 'Business', 'Organisation']

const TIMEZONES = typeof Intl.supportedValuesOf === 'function'
  ? Intl.supportedValuesOf('timeZone')
  : ['Africa/Harare', 'UTC', 'Africa/Johannesburg']

const initialForm = {
  accountType: 'Individual',
  firstName: '',
  surname: '',
  displayName: '',
  username: '',
  email: '',
  password: '',
  confirmPassword: '',
  country: 'Zimbabwe',
  location: '',
  timezone: 'Africa/Harare',
}

export default function App() {
  const { user, loading, signIn, registerAccount, signOut } = useAuthContext()
  const [mode, setMode] = useState('login')
  const [form, setForm] = useState(initialForm)
  const [message, setMessage] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  function update(event) {
    const { name, value } = event.target
    setForm(current => ({ ...current, [name]: value }))
  }

  async function submit(event) {
    event.preventDefault()
    setError('')
    setMessage('')
    setBusy(true)

    try {
      if (mode === 'login') {
        await signIn(form.email, form.password)
        setMessage('Welcome back to EcoLoop.')
      } else {
        const displayName = form.accountType === 'Individual'
          ? `${form.firstName.trim()} ${form.surname.trim()}`.trim()
          : form.displayName.trim()

        await registerAccount({
          ...form,
          fullName: displayName,
          accountType: form.accountType,
        })
        setMessage('Your EcoLoop account has been created. Check your email if verification is required.')
      }
    } catch (err) {
      setError(err.message || 'Something went wrong. Please try again.')
    } finally {
      setBusy(false)
    }
  }

  if (loading) {
    return <main className="loading-screen">Loading EcoLoop...</main>
  }

  if (user) {
    return (
      <main className="auth-page">
        <section className="auth-panel welcome-panel">
          <img className="ecoloop-logo" src="/ecoloop-icon-512.png" alt="EcoLoop icon" />
          <h1>Welcome to EcoLoop</h1>
          <p>{user.email}</p>
          <button className="primary-button" onClick={signOut}>Sign out</button>
        </section>
      </main>
    )
  }

  return (
    <main className="auth-page">
      <section className="auth-panel">
        <header className="brand-header">
          <img className="ecoloop-logo" src="/ecoloop-icon-512.png" alt="EcoLoop icon" />
          <h1>EcoLoop</h1>
          <p>Turning everyday environmental action into measurable community impact.</p>
        </header>

        <nav className="auth-tabs" aria-label="Account access">
          <button
            type="button"
            className={mode === 'login' ? 'active' : ''}
            onClick={() => { setMode('login'); setError(''); setMessage('') }}
          >
            Sign in
          </button>
          <button
            type="button"
            className={mode === 'register' ? 'active' : ''}
            onClick={() => { setMode('register'); setError(''); setMessage('') }}
          >
            Create account
          </button>
        </nav>

        <form onSubmit={submit} className="auth-form">
          <h2>{mode === 'login' ? 'Sign in to EcoLoop' : 'Create an EcoLoop account'}</h2>

          {mode === 'register' && (
            <>
              <label htmlFor="accountType">Choose account type</label>
              <select id="accountType" name="accountType" value={form.accountType} onChange={update}>
                {ACCOUNT_TYPES.map(type => <option key={type}>{type}</option>)}
              </select>

              {form.accountType === 'Individual' ? (
                <div className="field-grid">
                  <div>
                    <label htmlFor="firstName">First name</label>
                    <input id="firstName" name="firstName" value={form.firstName} onChange={update} required />
                  </div>
                  <div>
                    <label htmlFor="surname">Surname</label>
                    <input id="surname" name="surname" value={form.surname} onChange={update} required />
                  </div>
                </div>
              ) : (
                <>
                  <label htmlFor="displayName">{form.accountType} name</label>
                  <input id="displayName" name="displayName" value={form.displayName} onChange={update} required />
                </>
              )}

              <label htmlFor="username">Username</label>
              <input id="username" name="username" value={form.username} onChange={update} minLength="3" pattern="[^\s]+" required />
              <small>Your username identifies you in EcoLoop Connect.</small>
            </>
          )}

          <label htmlFor="email">Email address</label>
          <input id="email" type="email" name="email" value={form.email} onChange={update} autoComplete="email" required />

          <label htmlFor="password">{mode === 'login' ? 'Password' : 'Create password'}</label>
          <input id="password" type="password" name="password" value={form.password} onChange={update} minLength="8" autoComplete={mode === 'login' ? 'current-password' : 'new-password'} required />

          {mode === 'register' && (
            <>
              <label htmlFor="confirmPassword">Confirm password</label>
              <input id="confirmPassword" type="password" name="confirmPassword" value={form.confirmPassword} onChange={update} minLength="8" autoComplete="new-password" required />

              <div className="form-divider" />
              <h3>Location preferences</h3>

              <label htmlFor="country">Current country</label>
              <input id="country" name="country" value={form.country} onChange={update} required />

              <label htmlFor="location">City or current location</label>
              <input id="location" name="location" value={form.location} onChange={update} required />

              <label htmlFor="timezone">Time zone</label>
              <select id="timezone" name="timezone" value={form.timezone} onChange={update}>
                {!TIMEZONES.includes(form.timezone) && <option>{form.timezone}</option>}
                {TIMEZONES.map(zone => <option key={zone}>{zone}</option>)}
              </select>
            </>
          )}

          {error && <p className="form-error" role="alert">{error}</p>}
          {message && <p className="form-message" role="status">{message}</p>}

          <button className="primary-button" type="submit" disabled={busy}>
            {busy ? 'Please wait...' : mode === 'login' ? 'Sign in' : 'Create account'}
          </button>
        </form>

        <footer className="auth-footer">
          EcoLoop — An initiative of Next Gen Impact Hub
        </footer>
      </section>
    </main>
  )
}
