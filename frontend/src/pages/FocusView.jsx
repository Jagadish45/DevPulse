import { useEffect, useState } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import { fetchPRDetail } from '../api/client'
import Sidebar from '../components/Sidebar'
import LabelBadge from '../components/LabelBadge'
import CIBadge from '../components/CIBadge'

const AGENT_STATES = ['pending', 'triaging', 'nudging', 'resolved']

export default function FocusView() {
  const { owner, repo, number } = useParams()
  const navigate = useNavigate()
  const [pr, setPr] = useState(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    fetchPRDetail(owner, repo, number)
      .then(res => setPr(res.data))
      .finally(() => setLoading(false))
  }, [owner, repo, number])

  if (loading) return (
    <div className="min-h-screen flex items-center justify-center" style={{ background: '#0D1117' }}>
      <p style={{ color: '#8B949E' }}>Loading PR...</p>
    </div>
  )

  if (!pr) return (
    <div className="min-h-screen flex items-center justify-center" style={{ background: '#0D1117' }}>
      <p style={{ color: '#F85149' }}>PR not found</p>
    </div>
  )

  const currentStateIndex = AGENT_STATES.indexOf(pr.agent_state)

  return (
    <div className="flex min-h-screen" style={{ background: '#0D1117' }}>
      <Sidebar />

      <main className="flex-1 p-6 overflow-auto">
        <button
          onClick={() => navigate('/')}
          className="text-sm mb-4 flex items-center gap-1 transition-colors"
          style={{ color: '#484F58' }}
          onMouseOver={e => e.currentTarget.style.color = '#8B949E'}
          onMouseOut={e => e.currentTarget.style.color = '#484F58'}
        >
          ← Back to Dashboard
        </button>

        <h1 className="text-2xl font-bold mb-2" style={{ color: '#E6EDF3' }}>{pr.title}</h1>
        <p className="text-sm mb-4" style={{ color: '#8B949E' }}>
          {pr.repo} · #{pr.github_pr_id} · opened {pr.days_open}d ago by {pr.author}
        </p>

        <div className="flex items-center gap-2 mb-6 flex-wrap">
          <LabelBadge label={pr.label} />
          <CIBadge status={pr.ci_status} />
          {pr.is_stale && (
            <span className="text-xs px-2 py-0.5 rounded border font-semibold"
              style={{ background: '#D2992220', color: '#D29922', borderColor: '#D2992240' }}>
              ⏰ Stale
            </span>
          )}
        </div>

        <div className="grid grid-cols-2 gap-6">
          <div className="space-y-4">
            {pr.ci_log_summary && (
              <div className="rounded-lg p-4" style={{ background: '#161B22', border: '1px solid #F8514930' }}>
                <h3 className="text-sm font-semibold mb-3" style={{ color: '#F85149' }}>
                  ⚠ CI Failure — Root Cause
                </h3>
                <pre
                  className="text-xs rounded p-3 overflow-auto"
                  style={{ background: '#0D1117', color: '#F85149', fontFamily: 'monospace' }}
                >
                  {pr.ci_log_summary}
                </pre>
              </div>
            )}

            {pr.blocking_reasons?.length > 0 && (
              <div className="rounded-lg p-4" style={{ background: '#161B22', border: '1px solid #21262D' }}>
                <h3 className="text-sm font-semibold mb-3" style={{ color: '#D29922' }}>
                  🔒 What's Blocking Merge
                </h3>
                <ul className="space-y-2">
                  {pr.blocking_reasons.map((reason, i) => (
                    <li key={i} className="flex items-start gap-2 text-sm" style={{ color: '#8B949E' }}>
                      <span style={{ color: '#D29922', marginTop: 2 }}>•</span>
                      {reason}
                    </li>
                  ))}
                </ul>
              </div>
            )}

            {pr.body && (
              <div className="rounded-lg p-4" style={{ background: '#161B22', border: '1px solid #21262D' }}>
                <h3 className="text-sm font-semibold mb-3" style={{ color: '#8B949E' }}>
                  📋 Description
                </h3>
                <p className="text-sm" style={{ color: '#8B949E' }}>{pr.body}</p>
              </div>
            )}
          </div>

          <div>
            <div
              className="rounded-lg overflow-hidden"
              style={{ background: '#161B22', border: '1px solid #21262D' }}
            >
              <div style={{ height: 3, background: '#1F6FEB' }} />

              <div className="p-4">
                <h3 className="text-sm font-semibold mb-4" style={{ color: '#58A6FF' }}>
                  🤖 Agent Triage Summary
                </h3>

                {pr.agent_summary ? (
                  <div className="text-sm whitespace-pre-line mb-4" style={{ color: '#C9D1D9' }}>
                    {pr.agent_summary}
                  </div>
                ) : (
                  <p className="text-sm mb-4" style={{ color: '#484F58' }}>
                    No agent summary yet. Agent runs on stale or failing PRs.
                  </p>
                )}

                <div
                  className="rounded p-3"
                  style={{ background: '#0D1117' }}
                >
                  <p className="text-xs mb-3" style={{ color: '#484F58' }}>Agent State Machine</p>
                  <div className="flex items-center gap-1 flex-wrap">
                    {AGENT_STATES.map((state, i) => {
                      const done = i <= currentStateIndex
                      const current = i === currentStateIndex
                      return (
                        <div key={state} className="flex items-center gap-1">
                          <span
                            className="text-xs px-2 py-1 rounded font-medium"
                            style={{
                              background: done ? '#3FB95020' : '#48495820',
                              color: done ? '#3FB950' : '#484F58',
                              border: current ? '1px solid #3FB950' : '1px solid transparent'
                            }}
                          >
                            {state}
                          </span>
                          {i < AGENT_STATES.length - 1 && (
                            <span style={{ color: '#484F58', fontSize: 10 }}>→</span>
                          )}
                        </div>
                      )
                    })}
                  </div>
                </div>

                {pr.agent_ran_at && (
                  <p className="text-xs mt-3" style={{ color: '#484F58' }}>
                    Last run: {new Date(pr.agent_ran_at).toLocaleString()}
                  </p>
                )}
              </div>
            </div>

            <a
              href={pr.url}
              target="_blank"
              rel="noreferrer"
              className="mt-3 flex items-center justify-center gap-2 w-full py-2 rounded text-sm font-medium transition-colors"
              style={{ background: '#21262D', color: '#8B949E', border: '1px solid #30363D' }}
            >
              Open on GitHub ↗
            </a>
          </div>
        </div>
      </main>
    </div>
  )
}
