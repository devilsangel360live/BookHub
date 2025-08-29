import { BookOpen, Search, Settings } from 'lucide-react'
import { Link } from 'react-router-dom'

export default function Header() {
  return (
    <div className="sticky top-0 z-40">
      <div className="backdrop-blur bg-white/70 dark:bg-zinc-900/60 border-b border-black/10 dark:border-white/10">
        <div className="mx-auto max-w-7xl px-3 py-2 flex items-center justify-between gap-2">
          {/* Logo and Brand */}
          <Link to="/" className="flex items-center gap-2">
            <div className="shrink-0 w-7 h-7 rounded-md bg-slate-900 text-white flex items-center justify-center">
              <BookOpen size={14} />
            </div>
            <div>
              <h1 className="text-base font-semibold tracking-tight text-slate-900 dark:text-slate-100">BookHub</h1>
              <p className="text-[10px] text-black/60 dark:text-white/60">Elegant catalogue</p>
            </div>
          </Link>

          {/* Search Bar */}
          <div className="relative w-full md:w-72">
            <Search className="absolute left-2.5 top-1/2 -translate-y-1/2 text-black/50 dark:text-white/60" size={14} />
            <input 
              placeholder="Search books, authors, or series..." 
              className="w-full h-8 rounded-md pl-8 pr-2 bg-white/60 dark:bg-white/10 text-black dark:text-white placeholder-black/50 dark:placeholder-white/50 focus:outline-none focus:ring-1 focus:ring-slate-900 text-sm" 
            />
          </div>

          {/* Settings Link */}
          <Link 
            to="/settings"
            className="p-2 rounded-md hover:bg-black/5 dark:hover:bg-white/10 transition-colors duration-200"
          >
            <Settings size={16} className="text-slate-700 dark:text-slate-300" />
          </Link>
        </div>
      </div>
    </div>
  )
}
