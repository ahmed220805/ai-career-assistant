import { AlertTriangle, Inbox, Loader2, RefreshCw } from 'lucide-react'

export function Card({ className = '', children, ...props }) {
  return <div className={`card p-5 sm:p-6 ${className}`} {...props}>{children}</div>
}

export function PageHeader({ eyebrow, title, description, actions }) {
  return (
    <div className="mb-6 flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
      <div className="animate-fadeUp">
        {eyebrow && <p className="mb-1 text-xs font-bold uppercase tracking-[0.16em] text-primary-500">{eyebrow}</p>}
        <h1 className="text-2xl font-extrabold tracking-tight text-ink sm:text-3xl">{title}</h1>
        {description && <p className="mt-1.5 max-w-2xl text-sm leading-relaxed text-slate-500">{description}</p>}
      </div>
      {actions && <div className="flex flex-wrap items-center gap-2">{actions}</div>}
    </div>
  )
}

export function SectionTitle({ title, subtitle, action }) {
  return (
    <div className="mb-4 flex items-center justify-between gap-3">
      <div>
        <h2 className="text-base font-bold text-ink">{title}</h2>
        {subtitle && <p className="mt-0.5 text-xs text-slate-500">{subtitle}</p>}
      </div>
      {action}
    </div>
  )
}

export function Loading({ label = 'Loading…' }) {
  return (
    <div className="flex min-h-[220px] flex-col items-center justify-center gap-3 text-slate-500">
      <Loader2 className="animate-spin text-primary-500" size={30} />
      <p className="text-sm font-medium">{label}</p>
    </div>
  )
}

export function Skeleton({ className = '' }) {
  return <div className={`skeleton rounded-xl ${className}`} />
}

export function EmptyState({ icon: Icon = Inbox, title, description, action }) {
  return (
    <div className="flex min-h-[240px] flex-col items-center justify-center rounded-2xl border border-dashed border-slate-200 bg-slate-50/60 px-6 py-10 text-center">
      <div className="mb-3 flex h-12 w-12 items-center justify-center rounded-2xl bg-primary-50 text-primary-500"><Icon size={22} /></div>
      <h3 className="text-sm font-bold text-ink">{title}</h3>
      {description && <p className="mt-1 max-w-sm text-xs leading-relaxed text-slate-500">{description}</p>}
      {action && <div className="mt-4">{action}</div>}
    </div>
  )
}

export function ErrorState({ message, onRetry }) {
  return (
    <div className="flex min-h-[220px] flex-col items-center justify-center gap-3 rounded-2xl border border-rose-100 bg-rose-50/60 p-6 text-center">
      <AlertTriangle className="text-rose-500" size={26} />
      <p className="max-w-md text-sm font-medium text-rose-800">{message}</p>
      {onRetry && <button className="btn-outline" onClick={onRetry}><RefreshCw size={15} /> Retry</button>}
    </div>
  )
}

export function ScoreRing({ score = 0, size = 180, label = 'ATS Score', stroke = 13, color }) {
  const radius = (size - stroke) / 2
  const circumference = 2 * Math.PI * radius
  const progress = Math.max(0, Math.min(100, score)) / 100
  const accent = color || (score >= 75 ? '#20A878' : score >= 50 ? '#6E4BF1' : '#F59E0B')
  return (
    <div className="relative inline-flex items-center justify-center" style={{ width: size, height: size }}>
      <svg width={size} height={size} className="-rotate-90">
        <circle cx={size / 2} cy={size / 2} r={radius} stroke="#EEEAF7" strokeWidth={stroke} fill="none" />
        <circle cx={size / 2} cy={size / 2} r={radius} stroke={accent} strokeWidth={stroke} fill="none"
          strokeLinecap="round" strokeDasharray={circumference}
          strokeDashoffset={circumference * (1 - progress)}
          style={{ transition: 'stroke-dashoffset 1s cubic-bezier(.4,0,.2,1)' }} />
      </svg>
      <div className="absolute inset-0 flex flex-col items-center justify-center">
        <span className="text-4xl font-extrabold tracking-tight text-ink">{Math.round(score)}</span>
        <span className="text-[11px] font-semibold uppercase tracking-widest text-slate-400">/ 100</span>
        <span className="mt-1 text-[11px] font-semibold text-slate-500">{label}</span>
      </div>
    </div>
  )
}

export function ProgressBar({ value = 0, color = 'bg-primary-500', className = '' }) {
  return (
    <div className={`h-2 w-full overflow-hidden rounded-full bg-slate-100 ${className}`}>
      <div className={`h-full rounded-full transition-all duration-700 ${color}`} style={{ width: `${Math.max(0, Math.min(100, value))}%` }} />
    </div>
  )
}

export function Badge({ children, tone = 'primary', className = '' }) {
  const tones = {
    primary: 'bg-primary-50 text-primary-700', green: 'bg-emerald-50 text-emerald-700',
    amber: 'bg-amber-50 text-amber-700', red: 'bg-rose-50 text-rose-700',
    slate: 'bg-slate-100 text-slate-600', violet: 'bg-violet-50 text-violet-700',
  }
  return <span className={`chip ${tones[tone] || tones.primary} ${className}`}>{children}</span>
}

export function StatCard({ icon: Icon, label, value, hint, tone = 'primary' }) {
  const tones = {
    primary: 'bg-primary-50 text-primary-600', violet: 'bg-violet-50 text-violet-600',
    green: 'bg-emerald-50 text-emerald-600', amber: 'bg-amber-50 text-amber-600',
    blue: 'bg-sky-50 text-sky-600', rose: 'bg-rose-50 text-rose-600',
  }
  return (
    <Card className="group transition duration-300 hover:-translate-y-0.5 hover:shadow-soft">
      <div className="flex items-start justify-between gap-3">
        <div>
          <p className="text-xs font-semibold text-slate-500">{label}</p>
          <p className="mt-2 text-2xl font-extrabold tracking-tight text-ink">{value ?? '—'}</p>
          {hint && <p className="mt-1 text-[11px] text-slate-400">{hint}</p>}
        </div>
        <div className={`flex h-11 w-11 shrink-0 items-center justify-center rounded-2xl ${tones[tone] || tones.primary}`}>
          <Icon size={20} />
        </div>
      </div>
    </Card>
  )
}

export function Tabs({ tabs, active, onChange }) {
  return (
    <div className="mb-5 flex gap-1 overflow-x-auto rounded-xl bg-slate-100/80 p-1">
      {tabs.map((tab) => (
        <button key={tab.id} onClick={() => onChange(tab.id)}
          className={`whitespace-nowrap rounded-lg px-4 py-2 text-xs font-semibold transition ${active === tab.id ? 'bg-white text-primary-700 shadow-sm' : 'text-slate-500 hover:text-ink'}`}>
          {tab.label}
        </button>
      ))}
    </div>
  )
}
