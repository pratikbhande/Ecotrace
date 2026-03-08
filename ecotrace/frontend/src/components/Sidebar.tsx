import { NavLink } from 'react-router-dom'
import { LayoutDashboard, FolderKanban, Server, Bell, Leaf } from 'lucide-react'
import { clsx } from 'clsx'

const links = [
  { to: '/projects', icon: FolderKanban, label: 'Projects' },
  { to: '/servers', icon: Server, label: 'Servers' },
  { to: '/alerts', icon: Bell, label: 'Alerts' },
]

export default function Sidebar() {
  return (
    <aside className="w-60 bg-gray-900 border-r border-gray-800 flex flex-col min-h-screen">
      <div className="flex items-center gap-2 px-5 py-5 border-b border-gray-800">
        <Leaf className="text-brand-400" size={22} />
        <span className="text-lg font-bold text-white tracking-tight">EcoTrace</span>
      </div>
      <nav className="flex-1 px-3 py-4 space-y-1">
        {links.map(({ to, icon: Icon, label }) => (
          <NavLink
            key={to}
            to={to}
            className={({ isActive }) =>
              clsx(
                'flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition-colors',
                isActive
                  ? 'bg-brand-900/40 text-brand-400'
                  : 'text-gray-400 hover:text-white hover:bg-gray-800',
              )
            }
          >
            <Icon size={18} />
            {label}
          </NavLink>
        ))}
      </nav>
      <div className="px-5 py-4 border-t border-gray-800 text-xs text-gray-600">
        v1.0.0 · Carbon Tracker
      </div>
    </aside>
  )
}
