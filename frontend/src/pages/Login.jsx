export default function Login() {
  return (
    <div className="min-h-screen flex items-center justify-center" style={{ background: '#0D1117' }}>
      <div className="text-center">
        <div className="text-5xl mb-4">⚡</div>
        <h1 className="text-4xl font-bold mb-2" style={{ color: '#E6EDF3' }}>DevPulse</h1>
        <p className="mb-8" style={{ color: '#8B949E' }}>
          Your GitHub triage command center
        </p>
        <a href={`${import.meta.env.VITE_API_URL || 'http://localhost:8000'}/auth/login`}>
          <button
            className="px-6 py-3 rounded-lg font-semibold text-white transition-colors"
            style={{ background: '#238636' }}
            onMouseOver={e => e.target.style.background = '#2ea043'}
            onMouseOut={e => e.target.style.background = '#238636'}
          >
            Sign in with GitHub
          </button>
        </a>
      </div>
    </div>
  )
}
