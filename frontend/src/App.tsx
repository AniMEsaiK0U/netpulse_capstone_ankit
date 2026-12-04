import { useEffect, useRef, useState } from 'react'
import type { FormEvent } from 'react'
import { ApiError, apiRequest } from './apiClient'
import type { ApiRequestOptions } from './apiClient'
import { AuthProvider } from './auth'
import type { AuthUser } from './authContext'
import { useAuth } from './useAuth'
import LoginPage from './LoginPage'
import './App.css'

type DeviceStatus = 'online' | 'offline'
type DeviceType = 'router' | 'switch' | 'server'

interface Device {
  device_id: string
  name: string
  device_type: DeviceType
  ip_address: string
  status: DeviceStatus
}

interface DeviceAlertCount {
  device_id: string
  name: string
  alert_count: number
}

interface Analytics {
  total_devices: number
  online_count: number
  offline_count: number
  by_type: { device_type: string; online: number; offline: number }[]
  total_alerts: number
  alert_counts: DeviceAlertCount[]
  repeated_alert_devices: DeviceAlertCount[]
  latest_alerts: { alert_id: number; device_id: string; name: string; message: string; timestamp: string }[]
}

async function fetchAnalytics(token: string, signal?: AbortSignal): Promise<Analytics> {
  return await apiRequest<Analytics>('/analytics/devices', { token, signal })
}

const emptyForm = {
  device_id: '',
  name: '',
  device_type: 'router' as DeviceType,
  ip_address: '',
  status: 'online' as DeviceStatus,
}

function App() {
  return (
    <AuthProvider>
      <AuthenticatedApp />
    </AuthProvider>
  )
}

function AuthenticatedApp() {
  const { token, user, logout } = useAuth()

  if (!token || !user) return <LoginPage />
  return <Dashboard key={user.username} token={token} user={user} onLogout={logout} />
}

function Dashboard({
  token,
  user,
  onLogout,
}: {
  token: string
  user: AuthUser
  onLogout: () => void
}) {
  const activeRequests = useRef(new Set<AbortController>())
  const [devices, setDevices] = useState<Device[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [search, setSearch] = useState('')
  const [statusFilter, setStatusFilter] = useState('')
  const [typeFilter, setTypeFilter] = useState('')
  const [showForm, setShowForm] = useState(false)
  const [form, setForm] = useState(emptyForm)
  const [submitting, setSubmitting] = useState(false)
  const [formError, setFormError] = useState<string | null>(null)
  const [successMessage, setSuccessMessage] = useState<string | null>(null)
  const [analytics, setAnalytics] = useState<Analytics | null>(null)
  const [analyticsError, setAnalyticsError] = useState<string | null>(null)

  async function authenticatedRequest<T>(
    path: string,
    options: ApiRequestOptions = {},
  ): Promise<T> {
    const controller = new AbortController()
    activeRequests.current.add(controller)
    try {
      return await apiRequest<T>(path, { ...options, signal: controller.signal })
    } finally {
      activeRequests.current.delete(controller)
    }
  }

  useEffect(() => () => {
    activeRequests.current.forEach((controller) => controller.abort())
    activeRequests.current.clear()
  }, [])

  const loadAnalytics = async () => {
    try {
      setAnalytics(await authenticatedRequest<Analytics>('/analytics/devices', { token }))
      setAnalyticsError(null)
    } catch (requestError) {
      if (requestError instanceof ApiError && requestError.status === 401) {
        onLogout()
        return
      }
      setAnalyticsError(requestError instanceof Error ? requestError.message : 'Unable to load analytics')
    }
  }

  useEffect(() => {
    const controller = new AbortController()
    void fetchAnalytics(token, controller.signal).then(setAnalytics).catch((requestError: unknown) => {
      if (controller.signal.aborted) return
      if (requestError instanceof ApiError && requestError.status === 401) {
        onLogout()
        return
      }
      setAnalyticsError(requestError instanceof Error ? requestError.message : 'Unable to load analytics')
    })
    return () => controller.abort()
  }, [token, onLogout])

  useEffect(() => {
    const controller = new AbortController()
    const loadFilteredDevices = async () => {
      setLoading(true)
      setError(null)
      const params = new URLSearchParams()
      if (search.trim()) params.set('search', search.trim())
      if (statusFilter) params.set('status', statusFilter)
      if (typeFilter) params.set('device_type', typeFilter)

      try {
        const path = `/devices${params.size ? `?${params}` : ''}`
        setDevices(await apiRequest<Device[]>(path, { token, signal: controller.signal }))
      } catch (requestError) {
        if (controller.signal.aborted) return
        if (requestError instanceof ApiError && requestError.status === 401) {
          onLogout()
          return
        }
        setError(requestError instanceof Error ? requestError.message : 'Unable to load devices')
      } finally {
        if (!controller.signal.aborted) setLoading(false)
      }
    }

    const timer = window.setTimeout(() => void loadFilteredDevices(), 180)
    return () => {
      window.clearTimeout(timer)
      controller.abort()
    }
  }, [search, statusFilter, typeFilter, token, onLogout])

  const clearFilters = () => {
    setSearch('')
    setStatusFilter('')
    setTypeFilter('')
  }

  const submitDevice = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    setSubmitting(true)
    setFormError(null)

    try {
      const registered = await authenticatedRequest<Device>('/devices', {
        method: 'POST',
        body: JSON.stringify(form),
        token,
      })
      setSuccessMessage(`${registered.name} was registered successfully.`)
      setForm(emptyForm)
      setShowForm(false)
      await Promise.all([loadAnalytics(), (async () => {
        const params = new URLSearchParams()
        if (search.trim()) params.set('search', search.trim())
        if (statusFilter) params.set('status', statusFilter)
        if (typeFilter) params.set('device_type', typeFilter)
        const path = `/devices${params.size ? `?${params}` : ''}`
        setDevices(await authenticatedRequest<Device[]>(path, { token }))
      })()])
    } catch (requestError) {
      if (requestError instanceof ApiError && requestError.status === 401) {
        onLogout()
        return
      }
      setFormError(requestError instanceof Error ? requestError.message : 'Unable to register device')
    } finally {
      setSubmitting(false)
    }
  }

  const updateDeviceStatus = async (device: Device) => {
    setError(null)
    try {
      const updated = await authenticatedRequest<Device>(
        `/devices/${encodeURIComponent(device.device_id)}/status`,
        {
          method: 'PATCH',
          body: JSON.stringify({ status: device.status === 'online' ? 'offline' : 'online' }),
          token,
        },
      )
      setDevices((current) => current.map((item) => item.device_id === updated.device_id ? updated : item))
      setSuccessMessage(`${updated.name} is now ${updated.status}.`)
      await loadAnalytics()
    } catch (requestError) {
      if (requestError instanceof ApiError && requestError.status === 401) {
        onLogout()
        return
      }
      setError(requestError instanceof Error ? requestError.message : 'Unable to update device status')
    }
  }

  return (
    <main className="dashboard">
      <header className="dashboard-header">
        <div>
          <p className="eyebrow">Network operations</p>
          <h1>NetPulse</h1>
        </div>
        <div className="account-actions">
          <div className="account-label"><strong>{user.username}</strong><span>{user.role}</span></div>
          <button className="clear-button" type="button" onClick={onLogout}>Log out</button>
          {user.role === 'admin' && <button className="primary-button" type="button" onClick={() => setShowForm(true)}>+ Add Device</button>}
        </div>
      </header>

      {successMessage && <p className="success-message" role="status">{successMessage}</p>}

      <section className="summary-grid" aria-label="Device summary">
        <article className="summary-card"><p>Total Devices</p><strong>{analyticsError ? '—' : analytics?.total_devices ?? '...'}</strong></article>
        <article className="summary-card online"><p>Online Devices</p><strong>{analyticsError ? '—' : analytics?.online_count ?? '...'}</strong></article>
        <article className="summary-card offline"><p>Offline Devices</p><strong>{analyticsError ? '—' : analytics?.offline_count ?? '...'}</strong></article>
      </section>

      <section className="analytics" aria-label="Analytics">
        {analyticsError && <p className="analytics-state error" role="alert">Unable to load analytics: {analyticsError}</p>}
        {!analytics && !analyticsError && <p className="analytics-state" role="status">Loading analytics...</p>}
        {analytics && !analyticsError && <div className="analytics-grid">
          <section className="analytics-panel" aria-labelledby="device-analytics-heading">
            <p className="eyebrow">Device breakdown</p><h2 id="device-analytics-heading">Device Analytics</h2>
            {analytics.by_type.length === 0 && <p className="analytics-state">No devices yet.</p>}
            {analytics.by_type.map((group) => {
              const total = group.online + group.offline
              return <div className="type-breakdown" key={group.device_type}>
                <div className="type-heading"><strong>{group.device_type}</strong><strong>{total}</strong></div>
                <div className="stacked-bar" aria-label={`${group.online} online, ${group.offline} offline`}>
                  <span className="bar-online" style={{ width: `${total ? group.online / total * 100 : 0}%` }} />
                  <span className="bar-offline" style={{ width: `${total ? group.offline / total * 100 : 0}%` }} />
                </div>
                <p className="bar-legend"><span>{group.online} online</span><span>{group.offline} offline</span></p>
              </div>
            })}
          </section>
          <section className="analytics-panel" aria-labelledby="alert-analytics-heading">
            <p className="eyebrow">Alert activity</p><h2 id="alert-analytics-heading">Alert Analytics</h2>
            <div className="alert-totals"><div><span>Total alerts</span><strong>{analytics.total_alerts}</strong></div><div><span>Devices with repeated alerts</span><strong>{analytics.repeated_alert_devices.length}</strong></div></div>
            <h3>Repeated-alert devices</h3>
            {analytics.repeated_alert_devices.length === 0 ? <p className="analytics-state">No repeated alerts.</p> : <div className="table-wrap"><table><thead><tr><th>Device ID</th><th>Device name</th><th>Alerts</th></tr></thead><tbody>{analytics.repeated_alert_devices.map((device) => <tr key={device.device_id}><td>{device.device_id}</td><td>{device.name}</td><td>{device.alert_count}</td></tr>)}</tbody></table></div>}
            <h3>Latest alerts</h3>
            {analytics.latest_alerts.length === 0 ? <p className="analytics-state">No alerts yet.</p> : <div className="latest-alerts">{analytics.latest_alerts.map((alert) => <article className="latest-alert" key={alert.alert_id}><div><strong>{alert.name}</strong><time dateTime={alert.timestamp}>{new Date(alert.timestamp.endsWith('Z') || /[+-]\d\d:\d\d$/.test(alert.timestamp) ? alert.timestamp : `${alert.timestamp}Z`).toLocaleString()}</time></div><p>{alert.message}</p><small>{alert.device_id}</small></article>)}</div>}
          </section>
        </div>}
      </section>

      <section className="inventory" aria-labelledby="inventory-heading">
        <div className="inventory-heading">
          <div><p className="eyebrow">Inventory</p><h2 id="inventory-heading">Device list</h2></div>
          <span>{loading ? 'Loading...' : `${devices.length} records`}</span>
        </div>

        <div className="filter-bar" aria-label="Device filters">
          <label className="search-field">
            <span>Search</span>
            <input value={search} onChange={(event) => setSearch(event.target.value)} placeholder="Name or IP address" />
          </label>
          <label><span>Status</span><select value={statusFilter} onChange={(event) => setStatusFilter(event.target.value)}><option value="">All</option><option value="online">Online</option><option value="offline">Offline</option></select></label>
          <label><span>Device type</span><select value={typeFilter} onChange={(event) => setTypeFilter(event.target.value)}><option value="">All</option><option value="router">Router</option><option value="switch">Switch</option><option value="server">Server</option></select></label>
          <button className="clear-button" type="button" onClick={clearFilters}>Clear Filters</button>
        </div>

        {loading && <p className="state-message" role="status">Loading devices...</p>}
        {error && <p className="state-message error" role="alert">{error}</p>}
        {!loading && !error && devices.length === 0 && <p className="state-message">No devices match the selected filters.</p>}

        {!loading && !error && devices.length > 0 && (
          <div className="table-wrap"><table><thead><tr><th scope="col">ID</th><th scope="col">Name</th><th scope="col">Type</th><th scope="col">IP address</th><th scope="col">Status</th>{user.role === 'admin' && <th scope="col">Action</th>}</tr></thead><tbody>
            {devices.map((device) => <tr key={device.device_id}><td><span className="device-id">{device.device_id}</span></td><td>{device.name}</td><td><span className="type-label">{device.device_type}</span></td><td>{device.ip_address}</td><td><span className={`status ${device.status}`}><span aria-hidden="true" />{device.status}</span></td>{user.role === 'admin' && <td><button className="row-action" type="button" onClick={() => void updateDeviceStatus(device)}>Set {device.status === 'online' ? 'offline' : 'online'}</button></td>}</tr>)}
          </tbody></table></div>
        )}
      </section>

      {showForm && (
        <div className="modal-backdrop" role="presentation" onMouseDown={(event) => { if (event.target === event.currentTarget) setShowForm(false) }}>
          <section className="device-modal" role="dialog" aria-modal="true" aria-labelledby="add-device-heading">
            <div className="modal-heading"><div><p className="eyebrow">Device registration</p><h2 id="add-device-heading">Add Device</h2></div><button className="icon-button" type="button" aria-label="Close registration form" onClick={() => setShowForm(false)}>×</button></div>
            <form onSubmit={submitDevice}>
              <label><span>Device ID</span><input required value={form.device_id} onChange={(event) => setForm({ ...form, device_id: event.target.value })} placeholder="RTR-106" /></label>
              <label><span>Device name</span><input required value={form.name} onChange={(event) => setForm({ ...form, name: event.target.value })} placeholder="Chennai-Edge-Router" /></label>
              <label><span>Device type</span><select value={form.device_type} onChange={(event) => setForm({ ...form, device_type: event.target.value as DeviceType })}><option value="router">Router</option><option value="switch">Switch</option><option value="server">Server</option></select></label>
              <label><span>IP address</span><input required value={form.ip_address} onChange={(event) => setForm({ ...form, ip_address: event.target.value })} placeholder="192.168.80.10" /></label>
              <label><span>Status</span><select value={form.status} onChange={(event) => setForm({ ...form, status: event.target.value as DeviceStatus })}><option value="online">Online</option><option value="offline">Offline</option></select></label>
              {formError && <p className="form-error" role="alert">{formError}</p>}
              <div className="modal-actions"><button className="clear-button" type="button" onClick={() => setShowForm(false)}>Cancel</button><button className="primary-button" type="submit" disabled={submitting}>{submitting ? 'Registering...' : 'Register Device'}</button></div>
            </form>
          </section>
        </div>
      )}
    </main>
  )
}

export default App
