const LABEL_STYLES = {
  bug:     { bg: '#F8514920', color: '#F85149', border: '#F8514940', text: '🐛 bug' },
  feature: { bg: '#58A6FF20', color: '#58A6FF', border: '#58A6FF40', text: '✨ feature' },
  chore:   { bg: '#8B949E20', color: '#8B949E', border: '#8B949E40', text: '🔧 chore' },
  blocked: { bg: '#D2992220', color: '#D29922', border: '#D2992240', text: '🚫 blocked' },
  unknown: { bg: '#48495820', color: '#484F58', border: '#48495840', text: '• unknown' },
}

export default function LabelBadge({ label }) {
  const style = LABEL_STYLES[label] || LABEL_STYLES.unknown
  return (
    <span
      className="text-xs px-2 py-0.5 rounded border font-semibold"
      style={{ background: style.bg, color: style.color, borderColor: style.border }}
    >
      {style.text}
    </span>
  )
}
