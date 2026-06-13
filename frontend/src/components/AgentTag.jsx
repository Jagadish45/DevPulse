const AGENT_STYLES = {
  triaging: { bg: '#58A6FF15', color: '#58A6FF', text: '🤖 triaging' },
  nudging:  { bg: '#D2992215', color: '#D29922', text: '🤖 nudging' },
  resolved: { bg: '#3FB95015', color: '#3FB950', text: '🤖 resolved' },
  skipped:  { bg: '#48495815', color: '#484F58', text: '🤖 skipped' },
}

export default function AgentTag({ state }) {
  if (!state || state === 'pending') return null
  const style = AGENT_STYLES[state] || AGENT_STYLES.skipped
  return (
    <span
      className="text-xs px-2 py-0.5 rounded font-medium"
      style={{ background: style.bg, color: style.color }}
    >
      {style.text}
    </span>
  )
}
