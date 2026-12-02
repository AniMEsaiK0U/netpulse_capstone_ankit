import { useEffect, useState } from 'react'
import './App.css'

type DeviceStatus = 'online' | 'offline'

interface Device {
  device_id: string
  name: string
  device_type: 'router' | 'switch' | 'server'
  ip_address: string
  status: DeviceStatus
}

function App() {
  const [devices, setDevices] = useState<Device[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    const loadDevices = async () => {
      try {
        const response = await fetch('/devices')
        if (!response.ok) {
          throw new Error(`Device API returned ${response.status}`)
        }
        const data: Device[] = await response.json()
        setDevices(data)
      } catch (requestError) {
        setError(
          requestError instanceof Error
            ? requestError.message
            : 'Unable to load devices',
        )
      } finally {
        setLoading(false)
      }
    }

    void loadDevices()
  }, [])

  const onlineCount = devices.filter((device) => device.status === 'online').length
  const offlineCount = devices.filter((device) => device.status === 'offline').length

  return (
    <main className="dashboard">
      <header className="dashboard-header">
        <div>
          <p className="eyebrow">Network operations</p>
          <h1>NetPulse</h1>
        </div>
        <span className="live-status"><span aria-hidden="true" /> Backend live</span>
      </header>

      <section className="summary-grid" aria-label="Device summary">
        <article className="summary-card">
          <p>Total Devices</p>
          <strong>{loading ? '—' : devices.length}</strong>
        </article>
        <article className="summary-card online">
          <p>Online Devices</p>
          <strong>{loading ? '—' : onlineCount}</strong>
        </article>
        <article className="summary-card offline">
          <p>Offline Devices</p>
          <strong>{loading ? '—' : offlineCount}</strong>
        </article>
      </section>

      <section className="inventory" aria-labelledby="inventory-heading">
        <div className="inventory-heading">
          <div>
            <p className="eyebrow">Inventory</p>
            <h2 id="inventory-heading">Device list</h2>
          </div>
          {!loading && !error && <span>{devices.length} records</span>}
        </div>

        {loading && <p className="state-message" role="status">Loading devices...</p>}
        {error && <p className="state-message error" role="alert">Unable to load devices: {error}</p>}
        {!loading && !error && devices.length === 0 && (
          <p className="state-message">No devices are registered.</p>
        )}

        {!loading && !error && devices.length > 0 && (
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th scope="col">ID</th>
                  <th scope="col">Name</th>
                  <th scope="col">Type</th>
                  <th scope="col">IP address</th>
                  <th scope="col">Status</th>
                </tr>
              </thead>
              <tbody>
                {devices.map((device) => (
                  <tr key={device.device_id}>
                    <td><span className="device-id">{device.device_id}</span></td>
                    <td>{device.name}</td>
                    <td><span className="type-label">{device.device_type}</span></td>
                    <td>{device.ip_address}</td>
                    <td><span className={`status ${device.status}`}><span aria-hidden="true" />{device.status}</span></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
    </main>
  )
}

export default App
