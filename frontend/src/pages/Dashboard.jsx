import { useEffect, useState } from 'react'
import { fetchDashboard, fetchMe } from '../api/client'
import PRCard from '../components/PRCard'
import Sidebar from '../components/Sidebar'

const COLUMNS = [
  { key: 'act_now', label: '🔴  Act Now', color: '#F85149' },
  { key: 'watch',   label: '🟡  Watch',   color: '#D29922' },
  { key: 'ignore',  label: '⚫  Ignore',  color: '#484F58' },
]

const STATS = [
  { key: 'open_prs',     label: 'Open PRs',     color: '#58A6FF' },
  { key: 'failing_ci',   label: 'Failing CI',   color: '#F85149' },
  { key: 'stale',        label: 'Stale',        color: '#D29922' },
  { key: 'merged_today', label: 'Merged Today', color: '#3FB950' },
]

export default function Dashboard() {
  const [data, setData]     = useState(null)
  const [user, setUser]     = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError]   = useState(null)

  useEffect(() => {
    Promise.all([fetchDashboard(), fetchMe()])
      .then(([dashRes, userRes]) => {
        setData(dashRes.data)
        setUser(userRes.data)
      })
      .catch(err => setError(err.message))
      .finally(() => setLoading(false))
  }, [])

  if (loading) return (
    <div className="min-h-screen flex items-center justify-center" style={{ background: '#0D1117' }}>
      <p style={{ color: '#8B949E' }}>Loading your PRs...</p>
    </div>
  )

  if (error) return (
    <div className="min-h-screen flex items-center justify-center" style={{ background: '#0D1117' }}>
      <p style={{ color: '#F85149' }}>Error: {error}</p>
    </div>
  )

  const stats = data?.stats || {}
  const columns = data?.columns || {}

  return (
    <div className="flex min-h-screen" style={{ background: '#0D1117' }}>
      <Sidebar user={user} />

      <main className="flex-1 p-6 overflow-auto">
        <div className="mb-6">
          <h2 className="text-xl font-semibold" style={{ color: '#E6EDF3' }}>
            Good morning{user ? `, ${user.username}` : ''}
          </h2>
          <p className="text-sm mt-1" style={{ color: '#8B949E' }}>
            {(columns.act_now?.length || 0)} things need your attention right now
          </p>
        </div>

        <div className="grid grid-cols-4 gap-4 mb-8">
          {STATS.map(s => (
            <div
              key={s.key}
              className="rounded-lg p-4"
              style={{ background: '#161B22', border: '1px solid #21262D' }}
            >
              <p className="text-2xl font-bold" style={{ color: s.color }}>
                {stats[s.key] ?? 0}
              </p>
              <p className="text-xs mt-1" style={{ color: '#8B949E' }}>{s.label}</p>
            </div>
          ))}
        </div>

        <div className="grid grid-cols-3 gap-6">
          {COLUMNS.map(col => (
            <div key={col.key}>
              <div className="flex items-center gap-2 mb-3">
                <h3 className="text-sm font-semibold" style={{ color: col.color }}>
                  {col.label}
                </h3>
                <span
                  className="text-xs px-1.5 py-0.5 rounded font-semibold"
                  style={{ color: col.color, background: col.color + '20' }}
                >
                  {columns[col.key]?.length ?? 0}
                </span>
              </div>

              <div className="mb-3" style={{ borderTop: '1px solid #21262D' }} />

              {columns[col.key]?.length === 0 && (
                <p className="text-xs text-center py-6" style={{ color: '#484F58' }}>
                  Nothing here
                </p>
              )}
              {columns[col.key]?.map(pr => (
                <PRCard key={pr.id} pr={pr} />
              ))}
            </div>
          ))}
        </div>
      </main>
    </div>
  )
}
