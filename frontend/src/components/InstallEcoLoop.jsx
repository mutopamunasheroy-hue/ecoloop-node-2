import { useEffect, useState } from 'react'
import './InstallEcoLoop.css'

export default function InstallEcoLoop() {
  const [installPrompt, setInstallPrompt] = useState(() => window.__ecoInstallPrompt || null)
  const [installed, setInstalled] = useState(
    window.matchMedia('(display-mode: standalone)').matches ||
    window.navigator.standalone === true
  )
  const [showInstructions, setShowInstructions] = useState(false)
  const [notice, setNotice] = useState('')

  useEffect(() => {
    let noticeTimer

    function handleBeforeInstall(event) {
      event.preventDefault()
      setInstallPrompt(event)
    }

    function handleInstalled() {
      setInstalled(true)
      setInstallPrompt(null)
      setShowInstructions(false)
      setNotice('EcoLoop has been installed and added to your home screen!')
      noticeTimer = window.setTimeout(() => setNotice(''), 4500)
    }

    window.addEventListener('beforeinstallprompt', handleBeforeInstall)
    window.addEventListener('ecoloop-beforeinstallprompt', () => setInstallPrompt(window.__ecoInstallPrompt || null))
    window.addEventListener('appinstalled', handleInstalled)

    return () => {
      window.removeEventListener('beforeinstallprompt', handleBeforeInstall)
      window.removeEventListener('appinstalled', handleInstalled)
      window.clearTimeout(noticeTimer)
    }
  }, [])

  async function installEcoLoop() {
    if (installPrompt) {
      await installPrompt.prompt()
      const choice = await installPrompt.userChoice
      setInstallPrompt(null)

      if (choice.outcome === 'accepted') {
        setNotice('Installation started. EcoLoop will be available on your home screen.')
        window.setTimeout(() => setNotice(''), 4500)
      }
      return
    }

    const isAppleDevice = /iphone|ipad|ipod/i.test(window.navigator.userAgent)

    if (isAppleDevice) {
      setShowInstructions(current => !current)
    } else {
      setShowInstructions(current => !current)
    }
  }

  if (installed) {
    return notice ? (
      <div className="eco-install-notice" role="status">{notice}</div>
    ) : null
  }

  return (
    <section className="eco-install-banner">
      <div className="eco-install-copy">
        <span className="eco-install-lightning" aria-hidden="true">⚡</span>
        <div>
          <h2>Install EcoLoop</h2>
          <p>Get quick access to your environmental journey from your home screen.</p>
        </div>
      </div>

      <button type="button" className="eco-install-button" onClick={installEcoLoop}>
        Install EcoLoop
      </button>

      {showInstructions && (
        <div className="eco-install-instructions">
          <strong>How to add EcoLoop to your home screen</strong>
          <p>
            { /iphone|ipad|ipod/i.test(window.navigator.userAgent)
              ? 'Open this page in Safari, tap the Share button, then choose “Add to Home Screen” and confirm.'
              : 'Open your browser menu and choose “Install app” or “Add to Home screen”.'
            }
          </p>
          <button type="button" onClick={() => setShowInstructions(false)}>
            Close
          </button>
        </div>
      )}
    </section>
  )
}
