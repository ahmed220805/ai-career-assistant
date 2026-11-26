import { useState } from 'react'
import { Link, NavLink, Outlet, useLocation, useNavigate } from 'react-router-dom'
import {
  Activity, ArrowLeftRight, BarChart3, Bell, BookOpenText, ChevronDown, CircleHelp, FileSearch,
  FileText, FolderOpen, GraduationCap, LayoutDashboard, LogOut, Menu, MessageSquareText,
  Settings as SettingsIcon, Sparkles, Target, UploadCloud, UserRound, WandSparkles, X,
} from 'lucide-react'
import { useAuth } from '../context/AuthContext'

const NAV = [
  { label: 'WORKSPACE', items: [
    { to: '/app/dashboard', label: 'Dashboard', icon: LayoutDashboard },
    { to: '/app/profile', label: 'My Profile', icon: UserRound },
    { to: '/app/resumes', label: 'My Resumes', icon: FolderOpen },
    { to: '/app/resumes/upload', label: 'Upload Resume', icon: UploadCloud },
  ]},
  { label: 'INTELLIGENCE', items: [
    { to: '/app/ats', label: 'ATS Analyzer', icon: FileSearch },
    { to: '/app/ats/history', label: 'ATS Score History', icon: BarChart3 },
    { to: '/app/career', label: 'Career Recommendations', icon: Sparkles },
    { to: '/app/career/skill-gap', label: 'Skill Gap Analysis', icon: Target },
    { to: '/app/career/roadmap', label: 'Career Roadmap', icon: GraduationCap },
  ]},
  { label: 'GROWTH', items: [
    { to: '/app/enhancement', label: 'Resume Enhancement', icon: WandSparkles },
    { to: '/app/interview', label: 'Interview Preparation', icon: MessageSquareText },
  ]},
  { label: 'SUPPORT', items: [
    { to: '/app/settings', label: 'Settings', icon: SettingsIcon },
    { to: '/app/help', label: 'Help & Support', icon: CircleHelp },
  ]},
]

const TITLES = {
  dashboard: 'Dashboard', profile: 'My Profile', resumes: 'My Resumes', upload: 'Upload Resume',
  ats: 'ATS Analyzer', history: 'ATS Score History', career: 'Career Recommendations', 'skill-gap': 'Skill Gap Analysis',
  roadmap: 'Career Roadmap', enhancement: 'Resume Enhancement', interview: 'Interview Preparation',
  settings: 'Settings', help: 'Help & Support', questions: 'Interview Questions', results: 'Analysis Results',
}

function SidebarContent({ onNavigate }) {
  return (
    <div className="flex h-full flex-col">
      <Link to="/app/dashboard" onClick={onNavigate} className="flex items-center gap-3 px-6 py-6">
        <div className="flex h-10 w-10 items-center justify-center rounded-2xl gradient-bg text-white shadow-glow">
          <Sparkles size={20} />
        </div>
        <div className="leading-tight">
          <p className="text-sm font-extrabold text-ink">Career<span className="text-primary-500">AI</span></p>
          <p className="text-[10px] font-medium tracking-wide text-slate-400">ATS RESUME ANALYZER</p>
        </div>
      </Link>
      <nav className="flex-1 space-y-5 overflow-y-auto px-3 pb-4">
        {NAV.map((group) => (
          <div key={group.label}>
            <p className="px-3 pb-2 text-[10px] font-bold tracking-[0.18em] text-slate-400">{group.label}</p>
            <div className="space-y-0.5">
              {group.items.map(({ to, label, icon: Icon }) => (
                <NavLink key={to} to={to} onClick={onNavigate}
                  className={({ isActive }) => `group flex items-center gap-3 rounded-xl px-3 py-2.5 text-[13px] font-semibold transition-all ${
                    isActive ? 'bg-primary-50 text-primary-700' : 'text-slate-500 hover:bg-slate-50 hover:text-ink'
                  }`}>
                  {({ isActive }) => (
                    <>
                      <Icon size={17} className={isActive ? 'text-primary-600' : 'text-slate-400 group-hover:text-primary-500'} />
                      <span className="truncate">{label}</span>
                      {isActive && <span className="ml-auto h-1.5 w-1.5 rounded-full bg-primary-500" />}
                    </>
                  )}
                </NavLink>
              ))}
            </div>
          </div>
        ))}
      </nav>
      <div className="m-3 rounded-2xl gradient-bg p-4 text-white">
        <div className="flex items-center gap-2 text-xs font-bold"><Sparkles size={15} /> Unlock your potential</div>
        <p className="mt-1.5 text-[11px] leading-relaxed text-white/80">Run an ATS analysis for tailored, data-driven career guidance.</p>
        <Link to="/app/ats" onClick={onNavigate} className="mt-3 inline-flex items-center gap-1 rounded-lg bg-white/20 px-3 py-1.5 text-[11px] font-bold backdrop-blur hover:bg-white/30">
          Analyze resume <ArrowLeftRight size={13} />
        </Link>
      </div>
    </div>
  )
}

export default function AppLayout() {
  const [mobileOpen, setMobileOpen] = useState(false)
  const [menuOpen, setMenuOpen] = useState(false)
  const { user, logout } = useAuth()
  const location = useLocation()
  const navigate = useNavigate()
  const parts = location.pathname.split('/').filter(Boolean)
  const title = TITLES[parts[1]] || (parts[2] in TITLES ? TITLES[parts[2]] : 'Dashboard')

  const doLogout = async () => {
    await logout()
    navigate('/login')
  }

  return (
    <div className="min-h-screen bg-canvas">
      {/* Desktop sidebar */}
      <aside className="fixed inset-y-0 left-0 z-40 hidden w-[260px] border-r border-slate-100 bg-white lg:block">
        <SidebarContent />
      </aside>

      {/* Mobile drawer */}
      {mobileOpen && (
        <div className="fixed inset-0 z-50 lg:hidden">
          <div className="absolute inset-0 bg-ink/40 backdrop-blur-sm" onClick={() => setMobileOpen(false)} />
          <aside className="absolute inset-y-0 left-0 w-[270px] bg-white shadow-2xl">
            <button onClick={() => setMobileOpen(false)} className="absolute right-3 top-4 rounded-lg p-2 text-slate-500 hover:bg-slate-100" aria-label="Close menu"><X size={18} /></button>
            <SidebarContent onNavigate={() => setMobileOpen(false)} />
          </aside>
        </div>
      )}

      <div className="lg:pl-[260px]">
        <header className="sticky top-0 z-30 border-b border-slate-100 bg-white/85 backdrop-blur-xl">
          <div className="flex h-16 items-center gap-3 px-4 sm:px-7">
            <button onClick={() => setMobileOpen(true)} className="rounded-xl p-2 text-slate-600 hover:bg-slate-100 lg:hidden" aria-label="Open menu"><Menu size={21} /></button>
            <div className="min-w-0 flex-1">
              <p className="text-[11px] font-medium text-slate-400">CareerAI / {title}</p>
              <h2 className="truncate text-sm font-bold text-ink sm:text-base">{title}</h2>
            </div>
            <button onClick={() => navigate('/app/help')} className="relative rounded-xl p-2 text-slate-500 transition hover:bg-primary-50 hover:text-primary-600" aria-label="Notifications">
              <Bell size={19} /><span className="absolute right-1.5 top-1.5 h-2 w-2 rounded-full bg-primary-500 ring-2 ring-white" />
            </button>
            <div className="relative">
              <button onClick={() => setMenuOpen(!menuOpen)} className="flex items-center gap-2 rounded-xl border border-slate-100 bg-white py-1.5 pl-1.5 pr-2.5 transition hover:border-primary-200">
                <span className="flex h-8 w-8 items-center justify-center rounded-lg gradient-bg text-xs font-bold text-white">
                  {(user?.full_name || 'U').split(' ').map((x) => x[0]).slice(0, 2).join('').toUpperCase()}
                </span>
                <span className="hidden max-w-[120px] truncate text-xs font-semibold text-ink sm:block">{user?.full_name}</span>
                <ChevronDown size={14} className="text-slate-400" />
              </button>
              {menuOpen && (
                <div className="absolute right-0 top-12 w-52 overflow-hidden rounded-2xl border border-slate-100 bg-white p-1.5 shadow-soft">
                  <Link onClick={() => setMenuOpen(false)} to="/app/profile" className="flex items-center gap-2 rounded-xl px-3 py-2 text-xs font-semibold text-slate-600 hover:bg-slate-50"><UserRound size={15} /> My Profile</Link>
                  <Link onClick={() => setMenuOpen(false)} to="/app/settings" className="flex items-center gap-2 rounded-xl px-3 py-2 text-xs font-semibold text-slate-600 hover:bg-slate-50"><SettingsIcon size={15} /> Settings</Link>
                  <Link onClick={() => setMenuOpen(false)} to="/app/help" className="flex items-center gap-2 rounded-xl px-3 py-2 text-xs font-semibold text-slate-600 hover:bg-slate-50"><BookOpenText size={15} /> Help & Support</Link>
                  <div className="my-1 border-t border-slate-100" />
                  <button onClick={doLogout} className="flex w-full items-center gap-2 rounded-xl px-3 py-2 text-xs font-semibold text-rose-600 hover:bg-rose-50"><LogOut size={15} /> Sign out</button>
                </div>
              )}
            </div>
          </div>
        </header>
        <main className="mx-auto max-w-[1500px] px-4 py-6 sm:px-7 sm:py-8">
          <Outlet />
        </main>
        <footer className="px-7 pb-6 text-center text-[11px] text-slate-400">
          © {new Date().getFullYear()} CareerAI · ATS scores are estimates, not guarantees of employer ATS outcomes.
        </footer>
      </div>
    </div>
  )
}
