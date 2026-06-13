import { useNavigate, useLocation } from 'react-router-dom'

const NAV_ITEMS = [
  { label: 'Dashboard', path: '/' },
  { label: 'Agent Log', path: '/agents' },
  { label: 'Settings', path: '/settings' },
]

export default function Sidebar({ user }) {
  const navigate = useNavigate()
  const location = useLocation()

  return (
    <aside
      className="w-52 flex-shrink-0 flex flex-col justify-between p-4"
      style={{ background: '#161B22', borderRight: '1px solid #21262D', minHeight: '100vh' }}
    >
      <div>
        <h1 className="text-lg font-bold mb-6" style={{ color: '#58A6FF' }}>⚡ DevPulse</h1>

        <nav className="space-y-1">
          {NAV_ITEMS.map(item => {
            const active = location.pathname === item.path
            return (
              <button
                key={item.label}
                onClick={() => navigate(item.path)}
                className="w-full text-left text-sm px-3 py-2 rounded transition-colors"
                style={{
                  color: active ? '#58A6FF' : '#8B949E',
                  background: active ? '#1F6FEB22' : 'transparent',
                }}
              >
                {item.label}
              </button>
            )
          })}
        </nav>
      </div>

      {user && (
        <div
          className="flex items-center gap-2 px-2 py-2 rounded"
          style={{ background: '#21262D' }}
        >
          <img
            src={user.avatar_url}
            alt={user.username}
            className="w-6 h-6 rounded-full"
          />
          <span className="text-xs truncate" style={{ color: '#C9D1D9' }}>
            {user.username}
          </span>
        </div>
      )}
    </aside>
  )
}
