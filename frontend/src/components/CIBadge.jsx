const CI_STYLES = {
  success:     { color: '#3FB950', text: '✓ CI Passed' },
  failure:     { color: '#F85149', text: '✗ CI Failed' },
  pending:     { color: '#D29922', text: '⏳ Pending' },
  in_progress: { color: '#D29922', text: '⏳ Running' },
}

export default function CIBadge({ status }) {
  const style = CI_STYLES[status] || { color: '#484F58', text: '• No CI' }
  return (
    <span className="text-xs font-medium" style={{ color: style.color }}>
      {style.text}
    </span>
  )
}
