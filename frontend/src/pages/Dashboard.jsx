import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import {
  Area, AreaChart, Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip,
  XAxis, YAxis,
} from 'recharts'
import {
  ArrowRight, BarChart3, FileText, Layers3, Lightbulb, MessageSquareText,
  Sparkles, Target, TrendingUp, UploadCloud,
} from 'lucide-react'
import api, { getErrorMessage } from '../lib/api'
import { useToast } from '../context/ToastContext'
import { useAuth } from '../context/AuthContext'
import { Badge, Card, EmptyState, ErrorState, Loading, PageHeader, ProgressBar, ScoreRing, SectionTitle, StatCard } from '../components/ui'

export default function Dashboard() {
  const [data, setData] = useState(null)
  const [error, setError] = useState('')
  const toast = useToast()
  const { user } = useAuth()

  const load = () => api.get('/dashboard').then((r) => { setData(r.data); setError('') })
    .catch((e) => setError(getErrorMessage(e)))
  useEffect(() => { load() }, [])

  if (error) return <ErrorState message={error} onRetry={load} />
  if (!data) return <Loading label="Building your dashboard…" />

  const chartData = data.score_history.map((h) => ({
    name: new Date(h.date).toLocaleDateString(undefined, { month: 'short', day: 'numeric' }),
    score: h.score, role: h.job_title,
  }))
  const skillData = (data.skill_frequency || []).slice(0, 8).map((s) => ({ name: s.name, value: s.count }))

  return (
    <div className="space-y-6">
      <PageHeader eyebrow="Overview" title={`Good to see you, ${user?.full_name?.split(' ')[0] || 'there'} 👋`}
        description="Here's what's happening across your career workspace."
        actions={<><Link to="/app/resumes/upload" className="btn-outline"><UploadCloud size={16} /> Upload resume</Link>
          <Link to="/app/ats" className="btn-primary"><Sparkles size={16} /> Analyze resume</Link></>} />

      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <StatCard icon={FileText} label="Resumes uploaded" value={data.total_resumes} hint="In your private library" tone="primary" />
        <StatCard icon={BarChart3} label="ATS analyses" value={data.total_analyses} hint="Across all roles" tone="violet" />
        <StatCard icon={TrendingUp} label="Latest ATS score" value={data.latest_score ?? '—'} hint={data.average_score != null ? `Average ${data.average_score}` : 'No analyses yet'} tone="green" />
        <StatCard icon={MessageSquareText} label="Interview practice" value={`${data.interview_progress.answered}/${data.interview_progress.questions}`}
          hint={`${data.interview_progress.progress_pct}% complete`} tone="amber" />
      </div>

      <div className="grid gap-5 xl:grid-cols-3">
        <Card className="xl:col-span-2">
          <SectionTitle title="ATS score history" subtitle="How your compatibility changes across analyses"
            action={<Link to="/app/ats/history" className="text-xs font-bold text-primary-600 hover:underline">View all →</Link>} />
          {chartData.length ? (
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <AreaChart data={chartData} margin={{ top: 8, right: 8, left: -22, bottom: 0 }}>
                  <defs><linearGradient id="scoreFill" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stopColor="#6E4BF1" stopOpacity={0.35} /><stop offset="100%" stopColor="#6E4BF1" stopOpacity={0} /></linearGradient></defs>
                  <CartesianGrid strokeDasharray="4 4" vertical={false} stroke="#EFEDF5" />
                  <XAxis dataKey="name" tick={{ fontSize: 11, fill: '#94A3B8' }} axisLine={false} tickLine={false} />
                  <YAxis domain={[0, 100]} tick={{ fontSize: 11, fill: '#94A3B8' }} axisLine={false} tickLine={false} />
                  <Tooltip contentStyle={{ borderRadius: 12, border: '1px solid #EEEAF7', fontSize: 12 }} />
                  <Area type="monotone" dataKey="score" name="ATS score" stroke="#6E4BF1" strokeWidth={3} fill="url(#scoreFill)" dot={{ r: 4, fill: '#6E4BF1' }} />
                </AreaChart>
              </ResponsiveContainer>
            </div>
          ) : <EmptyState icon={BarChart3} title="No scores yet" description="Run your first ATS analysis to start tracking progress." action={<Link to="/app/ats" className="btn-primary">Start analysis</Link>} />}
        </Card>

        <Card className="flex flex-col items-center justify-center text-center">
          <SectionTitle title="Compatibility snapshot" />
          <ScoreRing score={data.latest_score ?? 0} size={168} />
          <p className="mt-3 text-xs text-slate-500">{data.latest_score != null ? 'Your most recent analysis' : 'Analyze a resume to see your score'}</p>
          <div className="mt-5 w-full space-y-3">
            <div><div className="mb-1 flex justify-between text-[11px] font-semibold text-slate-500"><span>Interview readiness</span><span>{data.interview_progress.progress_pct}%</span></div><ProgressBar value={data.interview_progress.progress_pct} color="bg-violet-500" /></div>
            <div><div className="mb-1 flex justify-between text-[11px] font-semibold text-slate-500"><span>Profile completeness</span><span>{data.total_resumes ? 'Resume uploaded' : 'Waiting for resume'}</span></div><ProgressBar value={data.total_resumes ? 100 : 15} color="bg-emerald-500" /></div>
          </div>
        </Card>
      </div>

      <div className="grid gap-5 lg:grid-cols-2">
        <Card>
          <SectionTitle title="Skills identified" subtitle="Extracted from your uploaded resumes" />
          {data.identified_skills.length ? <div className="flex flex-wrap gap-2">{data.identified_skills.map((s) => <Badge key={s} tone="primary">{s}</Badge>)}</div>
            : <EmptyState title="No skills identified" description="Upload a resume to extract your skills automatically." action={<Link to="/app/resumes/upload" className="btn-ghost">Upload now</Link>} />}
          {data.missing_skills.length > 0 && <div className="mt-5 border-t border-slate-100 pt-4">
            <p className="mb-2 text-xs font-bold text-amber-700">Skills requested by target roles</p>
            <div className="flex flex-wrap gap-2">{data.missing_skills.map((s) => <Badge key={s} tone="amber">{s}</Badge>)}</div>
          </div>}
        </Card>

        <Card>
          <SectionTitle title="Career recommendations" subtitle="Ranked by your actual skill match"
            action={<Link to="/app/career" className="text-xs font-bold text-primary-600 hover:underline">Explore →</Link>} />
          {data.recommendations.length ? <div className="space-y-3">{data.recommendations.map((r) => (
            <div key={r.id} className="flex items-center gap-3 rounded-xl border border-slate-100 p-3">
              <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-primary-50 text-primary-600"><Target size={17} /></div>
              <div className="min-w-0 flex-1"><p className="truncate text-sm font-bold text-ink">{r.role_title}</p><p className="truncate text-[11px] text-slate-500">{r.reason}</p></div>
              <Badge tone={r.match_score >= 60 ? 'green' : 'amber'}>{r.match_score}%</Badge>
            </div>))}</div>
            : <EmptyState icon={Sparkles} title="No recommendations yet" description="Generate role recommendations from your real profile." action={<Link to="/app/career" className="btn-ghost">Generate now</Link>} />}
        </Card>
      </div>

      <div className="grid gap-5 lg:grid-cols-3">
        <Card className="lg:col-span-2">
          <SectionTitle title="Recent activity" subtitle="Your latest actions in the workspace" />
          {data.recent_activity.length ? <div className="space-y-1">{data.recent_activity.map((a) => (
            <div key={a.id} className="flex items-start gap-3 rounded-xl px-2 py-2.5 hover:bg-slate-50">
              <span className="mt-1 h-2 w-2 shrink-0 rounded-full bg-primary-400" />
              <div className="min-w-0 flex-1"><p className="text-xs font-semibold capitalize text-ink">{a.action.replace(/_/g, ' ')}</p>
                <p className="text-[11px] text-slate-400">{a.entity_type || 'system'} · {new Date(a.created_at).toLocaleString()}</p></div>
            </div>))}</div>
            : <EmptyState title="No activity yet" description="Your actions will appear here." />}
        </Card>

        <div className="space-y-5">
          <Card className="gradient-bg border-0 text-white">
            <div className="flex items-center gap-2 text-sm font-bold"><Lightbulb size={18} /> Personalized for you</div>
            <ul className="mt-3 space-y-2.5">{data.personalized_recommendations.map((tip, i) => (
              <li key={i} className="flex gap-2 text-[12px] leading-relaxed text-white/90"><span className="mt-1 h-1.5 w-1.5 shrink-0 rounded-full bg-white" />{tip}</li>))}</ul>
            <Link to="/app/career/roadmap" className="mt-4 inline-flex items-center gap-1.5 rounded-xl bg-white/20 px-3 py-2 text-xs font-bold backdrop-blur hover:bg-white/30">Build my roadmap <ArrowRight size={14} /></Link>
          </Card>
          {skillData.length > 0 && <Card>
            <SectionTitle title="Top skill areas" />
            <div className="h-40"><ResponsiveContainer width="100%" height="100%">
              <BarChart data={skillData} layout="vertical" margin={{ left: 0, right: 12 }}>
                <XAxis type="number" hide /><YAxis type="category" dataKey="name" width={95} tick={{ fontSize: 10, fill: '#64748B' }} axisLine={false} tickLine={false} />
                <Tooltip cursor={{ fill: '#F5F3FB' }} contentStyle={{ borderRadius: 10, fontSize: 11 }} />
                <Bar dataKey="value" fill="#8E6EF5" radius={[0, 6, 6, 0]} />
              </BarChart>
            </ResponsiveContainer></div>
          </Card>}
        </div>
      </div>
    </div>
  )
}
