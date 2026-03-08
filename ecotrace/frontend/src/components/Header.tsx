import { Link } from 'react-router-dom'
import { Bell } from 'lucide-react'

interface HeaderProps {
  title: string
  alertCount?: number
}

export default function Header({ title, alertCount = 0 }: HeaderProps) {
  return (
    <header className="h-14 border-b border-gray-800 bg-gray-900/60 backdrop-blur flex items-center justify-between px-6">
      <h1 className="text-base font-semibold text-white">{title}</h1>
      <Link to="/alerts" className="relative p-2 rounded-lg hover:bg-gray-800 transition-colors">
        <Bell size={20} className="text-gray-400" />
        {alertCount > 0 && (
          <span className="absolute top-1 right-1 w-4 h-4 bg-red-500 rounded-full text-[10px] font-bold text-white flex items-center justify-center">
            {alertCount > 9 ? '9+' : alertCount}
          </span>
        )}
      </Link>
    </header>
  )
}
