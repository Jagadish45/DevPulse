import { useNavigate } from 'react-router-dom'
import LabelBadge from './LabelBadge'
import CIBadge from './CIBadge'
import AgentTag from './AgentTag'

export default function PRCard({ pr }) {
  const navigate = useNavigate()
  const [owner, repo] = (pr.repo || '').split('/')

  return (
    <div
      onClick={() => navigate(`/pr/${owner}/${repo}/${pr.github_pr_id}`)}
      className="rounded-lg p-4 mb-3 cursor-pointer transition-colors"
      style={{
        background: '#161B22',
        border: '1px solid #30363D',
      }}
      onMouseOver={e => e.currentTarget.style.borderColor = '#58A6FF'}
      onMouseOut={e => e.currentTarget.style.borderColor = '#30363D'}
    >
      <p className="text-xs mb-1" style={{ color: '#484F58' }}>{pr.repo}</p>

      <p className="text-sm font-semibold mb-3 leading-snug" style={{ color: '#C9D1D9' }}>
        {pr.title}
      </p>

      <div className="flex items-center gap-2 mb-2 flex-wrap">
        <LabelBadge label={pr.label} />
        <CIBadge status={pr.ci_status} />
      </div>

      <div className="flex items-center justify-between">
        <p className="text-xs" style={{ color: '#484F58' }}>
          #{pr.github_pr_id} · {pr.days_open}d open
        </p>
        <AgentTag state={pr.agent_state} />
      </div>
    </div>
  )
}
