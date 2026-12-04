import { useState } from 'react'
import type { FormEvent } from 'react'
import { ApiError } from './apiClient'
import { useAuth } from './useAuth'

export default function LoginPage() {
  const { login } = useAuth()
  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')
  const [passwordVisible, setPasswordVisible] = useState(false)
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState<string | null>(null)

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setSubmitting(true)
    setError(null)
    try {
      await login(username, password)
      setPassword('')
    } catch (requestError) {
      setError(
        requestError instanceof ApiError && requestError.status === 401
          ? 'Username or password is incorrect.'
          : requestError instanceof Error
            ? requestError.message
            : 'Unable to sign in. Please try again.',
      )
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <main className="login-page">
      <section className="login-panel" aria-labelledby="login-heading">
        <div className="login-brand">
          <span className="brand-mark" aria-hidden="true">N</span>
          <div>
            <p className="eyebrow">Network operations</p>
            <h1>NetPulse</h1>
          </div>
        </div>
        <div className="login-copy">
          <p className="login-kicker">Secure workspace</p>
          <h2 id="login-heading">Sign in to NetPulse</h2>
          <p>Use your network operations account to continue.</p>
        </div>
        <form className="login-form" onSubmit={submit}>
          <label htmlFor="login-username">Username</label>
          <input
            id="login-username"
            autoComplete="username"
            required
            maxLength={64}
            value={username}
            onChange={(event) => setUsername(event.target.value)}
          />
          <label htmlFor="login-password">Password</label>
          <div className="password-input-wrap">
            <input
              id="login-password"
              type={passwordVisible ? 'text' : 'password'}
              autoComplete="current-password"
              required
              maxLength={128}
              value={password}
              onChange={(event) => setPassword(event.target.value)}
            />
            <button
              className="password-toggle"
              type="button"
              aria-label={passwordVisible ? 'Hide password' : 'Show password'}
              onClick={() => setPasswordVisible((visible) => !visible)}
            >
              {passwordVisible ? 'Hide' : 'Show'}
            </button>
          </div>
          {error && <p className="login-error" role="alert">{error}</p>}
          <button className="login-submit" type="submit" disabled={submitting}>
            {submitting ? 'Signing in...' : 'Sign in'}
          </button>
        </form>
      </section>
      <aside className="login-aside" aria-label="NetPulse security status">
        <div className="aside-grid" aria-hidden="true" />
        <div className="aside-content">
          <span className="aside-status"><span /> Access controlled</span>
          <p>Device inventory</p>
          <p>Operational visibility, with access matched to your role.</p>
        </div>
        <span className="aside-index">NP / AUTH 01</span>
      </aside>
    </main>
  )
}