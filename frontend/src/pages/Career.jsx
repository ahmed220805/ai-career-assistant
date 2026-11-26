import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import {
  Award, BookOpen, Check, CheckCircle2, ChevronRight, Clock, GraduationCap,
  Lightbulb, ListChecks, Sparkles, Target, TrendingUp,
} from 'lucide-react'
import api, { getErrorMessage } from '../lib/api'
import { useToast } from '../context/ToastContext'
import { Badge, Card, EmptyState, ErrorState, Loading, PageHeader, ProgressBar, SectionTitle, StatCard } from '../components/ui'

const ROLES = ['Full Stack Developer', 'Frontend Developer', 'Backend Developer', 'Data Analyst',
  'Data Scientist', 'Machine Learning Engineer', 'DevOps Engineer', 'Cybersecurity Analyst',
  'Mobile App Developer', 'UI/UX Designer', 'Cloud Engineer']

function RoleForm({ role, setRole, busy, onSubmit, buttonLabel = 'Generate' }) {
  return (
    <form onSubmit={onSubmit} className="flex flex-col gap-3 sm:flex-row sm:items-end">
      <div className="flex-1"><label className="label">Target role</label>
        <select className="input" value={role} onChange={(e) => setRole(e.target.value)}>
          {ROLES.map((r) => <option key={r} value={r}>{r}</option>)}
        </select></div>
      <button className="btn-primary" disabled={busy}>{busy ? 'Working…' : <><Sparkles size={15} /> {buttonLabel}</>}</button>
    </form>
  )
}

export function CareerRecommendations() {
  const [role, setRole] = useState('Full Stack Developer')
  const [data, setData] = useState(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(true)
  const toast = useToast()
  const load = () => api.get('/career/recommendations').then((r) => setData(r.data)).catch((e) => setError(getErrorMessage(e))).finally(() => setLoading(false))
  useEffect(() => { load() }, [])
  const generate = async (e) => {
    e.preventDefault(); setBusy(true)
    try { const { data: d } = await api.post('/career/recommendations', { target_role: role }); setData(d); toast('Recommendations generated from your resume') }
    catch (err) { toast(getErrorMessage(err), 'error') } finally { setBusy(false) }
  }
  if (error) return <ErrorState message={error} onRetry={load} />
  if (loading) return <Loading label="Loading recommendations…" />

  return (
    <div className="space-y-6">
      <PageHeader eyebrow="Module 03" title="AI Career Recommendations" description="Role suggestions and learning plans built from the skills actually found in your resume." />
      <Card><RoleForm role={role} setRole={setRole} busy={busy} onSubmit={generate} buttonLabel="Generate recommendations" /></Card>
      {!data?.recommendations?.length ? <EmptyState icon={Sparkles} title="No recommendations yet" description="Choose a target role above to generate your personalized career paths."
        action={<Link to="/app/resumes/upload" className="btn-outline">Upload a resume first</Link>} /> : <>
        <div className="grid gap-4 sm:grid-cols-3">
          <StatCard icon={Target} label="Target role" value={data.gap?.target_role} tone="primary" />
          <StatCard icon={TrendingUp} label="Requirement coverage" value={data.gap?.coverage_pct != null ? `${data.gap.coverage_pct}%` : '—'} hint={data.gap?.analysis?.estimated_effort ? `Estimated effort: ${data.gap.analysis.estimated_effort}` : 'Run an analysis to see coverage'} tone="violet" />
          <StatCard icon={ListChecks} label="Roles evaluated" value={data.recommendations.length} tone="green" />
        </div>
        <div className="grid gap-4 lg:grid-cols-2">
          {data.recommendations.map((rec) => (
            <Card key={rec.id} className="flex flex-col">
              <div className="flex items-start justify-between gap-3">
                <div><h3 className="text-base font-extrabold text-ink">{rec.role_title}</h3><p className="mt-1 text-xs leading-relaxed text-slate-500">{rec.reason}</p></div>
                <div className="text-right"><p className="text-2xl font-extrabold text-primary-600">{rec.match_score}%</p><p className="text-[10px] font-semibold uppercase text-slate-400">skill match</p></div>
              </div>
              <div className="mt-4"><ProgressBar value={rec.match_score} /></div>
              <div className="mt-4 space-y-3 text-xs">
                <div><p className="mb-1.5 font-bold text-ink">Missing skills</p><div className="flex flex-wrap gap-1.5">{rec.missing_skills.length ? rec.missing_skills.map((s) => <Badge key={s} tone="amber">{s}</Badge>) : <Badge tone="green">All core skills present</Badge>}</div></div>
                <div><p className="mb-1.5 font-bold text-ink">Certifications</p><div className="flex flex-wrap gap-1.5">{rec.certifications.map((c) => <Badge key={c} tone="violet"><Award size={11} /> {c}</Badge>)}</div></div>
                <div><p className="mb-1.5 font-bold text-ink">Suggested projects</p><ul className="space-y-1 text-slate-600">{rec.projects.map((p, i) => <li key={i} className="flex gap-2"><CheckCircle2 size={13} className="mt-0.5 shrink-0 text-emerald-500" />{p}</li>)}</ul></div>
              </div>
              <div className="mt-auto flex items-center justify-between gap-2 border-t border-slate-100 pt-4">
                <span className="flex items-center gap-1.5 text-[11px] text-slate-500"><Clock size={13} /> {rec.estimated_duration}</span>
                <button onClick={() => window.open(rec.resources?.[0]?.url || 'https://www.google.com/search?q=learning+resources', '_blank', 'noopener,noreferrer')} className="btn-ghost !px-3 !py-2"><BookOpen size={14} /> Resources</button>
              </div>
            </Card>
          ))}
        </div>
      </>}
    </div>
  )
}

export function SkillGap() {
  const [role, setRole] = useState('Full Stack Developer')
  const [gap, setGap] = useState(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const toast = useToast()
  const generate = async (e) => {
    e.preventDefault(); setBusy(true)
    try { const { data } = await api.post('/career/skill-gap', { target_role: role }); setGap(data); setError(''); toast('Skill gap analysis complete') }
    catch (err) { setError(getErrorMessage(err)); toast(getErrorMessage(err), 'error') } finally { setBusy(false) }
  }
  return (
    <div className="space-y-6">
      <PageHeader eyebrow="Diagnostics" title="Skill Gap Analysis" description="Compare the skills detected in your resume with a target role's core requirements." />
      <Card><RoleForm role={role} setRole={setRole} busy={busy} onSubmit={generate} buttonLabel="Analyze skill gap" /></Card>
      {error && <ErrorState message={error} />}
      {gap && <div className="grid gap-5 lg:grid-cols-3">
        <Card className="flex flex-col items-center justify-center text-center">
          <div className="relative flex h-32 w-32 items-center justify-center rounded-full" style={{ background: `conic-gradient(#6E4BF1 ${gap.coverage_pct ?? 0}%, #EFECF8 0)` }}>
            <div className="flex h-24 w-24 flex-col items-center justify-center rounded-full bg-white"><span className="text-2xl font-extrabold text-ink">{gap.coverage_pct ?? 0}%</span><span className="text-[10px] font-semibold text-slate-400">COVERAGE</span></div>
          </div>
          <p className="mt-4 text-sm font-semibold text-ink">{gap.analysis.summary}</p>
          <p className="mt-2 text-xs text-slate-500">Estimated effort: <strong>{gap.analysis.estimated_effort}</strong></p>
          <Link to="/app/career/roadmap" className="btn-primary mt-4">Build roadmap <ChevronRight size={15} /></Link>
        </Card>
        <Card><SectionTitle title={`Current skills (${gap.current_skills.length})`} />
          <div className="flex flex-wrap gap-2">{gap.current_skills.length ? gap.current_skills.map((s) => <Badge key={s} tone="green"><Check size={11} /> {s}</Badge>) : <p className="text-xs text-slate-500">No skills detected yet.</p>}</div>
        </Card>
        <Card><SectionTitle title={`Missing skills (${gap.missing_skills.length})`} />
          <div className="flex flex-wrap gap-2">{gap.missing_skills.length ? gap.missing_skills.map((s) => <Badge key={s} tone={gap.priority_skills.includes(s) ? 'red' : 'amber'}>{s}</Badge>) : <p className="text-xs text-slate-500">All required skills present.</p>}</div>
          {gap.priority_skills.length > 0 && <p className="mt-4 rounded-xl bg-rose-50 p-3 text-[11px] leading-relaxed text-rose-700"><strong>Priority focus:</strong> {gap.priority_skills.join(', ')}</p>}
        </Card>
      </div>}
      {!gap && <EmptyState icon={Target} title="No analysis yet" description="Select a target role and run the analysis to see your gap." />}
    </div>
  )
}

export function CareerRoadmap() {
  const [role, setRole] = useState('Full Stack Developer')
  const [level, setLevel] = useState('beginner')
  const [weeks, setWeeks] = useState(12)
  const [roadmaps, setRoadmaps] = useState([])
  const [selected, setSelected] = useState(null)
  const [busy, setBusy] = useState(false)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const toast = useToast()

  const load = () => api.get('/career/roadmap').then((r) => { setRoadmaps(r.data); setSelected(r.data[0] || null) })
    .catch((e) => setError(getErrorMessage(e))).finally(() => setLoading(false))
  useEffect(() => { load() }, [])
  const create = async (e) => {
    e.preventDefault(); setBusy(true)
    try { const { data } = await api.post('/career/roadmap', { target_role: role, current_level: level, duration_weeks: weeks }); setRoadmaps((r) => [data, ...r]); setSelected(data); toast('Roadmap created') }
    catch (err) { toast(getErrorMessage(err), 'error') } finally { setBusy(false) }
  }
  const toggle = async (milestone) => {
    try {
      await api.patch(`/career/roadmap/${selected.id}/milestones/${milestone.id}`, { completed: !milestone.completed })
      setSelected({ ...selected, milestones: selected.milestones.map((m) => m.id === milestone.id ? { ...m, completed: !m.completed } : m) })
      toast('Milestone updated')
    } catch (err) { toast(getErrorMessage(err), 'error') }
  }
  if (error) return <ErrorState message={error} onRetry={load} />
  if (loading) return <Loading label="Loading roadmaps…" />

  const completed = selected?.milestones?.filter((m) => m.completed).length || 0
  return (
    <div className="space-y-6">
      <PageHeader eyebrow="Learning plan" title="Career Roadmap" description="A week-by-week plan based on your missing skills and chosen pace." />
      <Card>
        <form onSubmit={create} className="grid gap-3 sm:grid-cols-4 sm:items-end">
          <div className="sm:col-span-2"><label className="label">Career goal</label><select className="input" value={role} onChange={(e) => setRole(e.target.value)}>{ROLES.map((r) => <option key={r}>{r}</option>)}</select></div>
          <div><label className="label">Current level</label><select className="input" value={level} onChange={(e) => setLevel(e.target.value)}><option value="beginner">Beginner</option><option value="intermediate">Intermediate</option><option value="advanced">Advanced</option></select></div>
          <div><label className="label">Weeks</label><input className="input" type="number" min={4} max={52} value={weeks} onChange={(e) => setWeeks(Number(e.target.value))} /></div>
          <div className="sm:col-span-4"><button className="btn-primary" disabled={busy}>{busy ? 'Building…' : <><GraduationCap size={16} /> Generate roadmap</>}</button></div>
        </form>
      </Card>

      {!selected ? <EmptyState icon={GraduationCap} title="No roadmap yet" description="Create one above to get weekly milestones tailored to your skill gap." /> : <>
        <div className="grid gap-4 lg:grid-cols-3">
          <StatCard icon={Target} label="Career goal" value={selected.career_goal} tone="primary" />
          <StatCard icon={TrendingUp} label="Level" value={`${selected.current_level} → ${selected.target_level}`} tone="violet" />
          <StatCard icon={Clock} label="Duration" value={`${selected.duration_weeks} weeks`} hint={`${completed}/${selected.milestones.length} milestones done`} tone="green" />
        </div>
        {roadmaps.length > 1 && <div className="flex flex-wrap gap-2">{roadmaps.map((r) => <button key={r.id} onClick={() => setSelected(r)} className={`chip ${selected.id === r.id ? 'bg-primary-500 text-white' : 'bg-white text-slate-600 ring-1 ring-slate-200'}`}>{r.career_goal} · {r.duration_weeks}w</button>)}</div>}
        <Card>
          <SectionTitle title={`Weekly milestones (${completed}/${selected.milestones.length} complete)`} />
          <div className="mb-4"><ProgressBar value={selected.milestones.length ? completed / selected.milestones.length * 100 : 0} color="bg-emerald-500" /></div>
          <div className="relative space-y-4 pl-8">
            <div className="absolute bottom-3 left-[11px] top-3 w-0.5 bg-slate-100" />
            {selected.milestones.map((m) => (
              <div key={m.id} className="relative">
                <button onClick={() => toggle(m)} className={`absolute -left-8 top-1 flex h-6 w-6 items-center justify-center rounded-full ring-4 ring-white ${m.completed ? 'bg-emerald-500 text-white' : 'bg-slate-200 text-slate-400'}`} aria-label="Toggle milestone">{m.completed ? <Check size={13} /> : <span className="text-[9px] font-bold">{m.week_number}</span>}</button>
                <div className={`rounded-2xl border p-4 transition ${m.completed ? 'border-emerald-100 bg-emerald-50/40' : 'border-slate-100'}`}>
                  <div className="flex items-center justify-between gap-2"><p className="text-sm font-bold text-ink">Week {m.week_number} · {m.title}</p><Badge tone={m.completed ? 'green' : 'slate'}>{m.completed ? 'Done' : 'Pending'}</Badge></div>
                  <p className="mt-1 text-xs leading-relaxed text-slate-500">{m.description}</p>
                  <div className="mt-2 flex flex-wrap gap-1.5">{m.skills.map((s) => <Badge key={s} tone="violet">{s}</Badge>)}</div>
                  {m.resources?.length > 0 && <div className="mt-3 flex flex-wrap gap-2">{m.resources.map((r, i) => (
                    <a key={i} href={r.url} target="_blank" rel="noopener noreferrer" className="inline-flex items-center gap-1 text-[11px] font-bold text-primary-600 hover:underline"><BookOpen size={12} /> {r.title}</a>
                  ))}</div>}
                </div>
              </div>
            ))}
          </div>
        </Card>
        <div className="grid gap-5 md:grid-cols-2">
          <Card><SectionTitle title="Recommended courses" />{selected.courses?.length ? <div className="space-y-2">{selected.courses.map((c, i) => <a key={i} href={c.url} target="_blank" rel="noopener noreferrer" className="flex items-center gap-2 rounded-xl bg-slate-50 p-3 text-xs font-semibold text-ink hover:bg-primary-50"><BookOpen size={15} className="text-primary-500" /> {c.title} <ChevronRight size={13} className="ml-auto" /></a>)}</div> : <p className="text-xs text-slate-500">No courses listed.</p>}</Card>
          <Card><SectionTitle title="Certifications" />{selected.certifications?.length ? <div className="space-y-2">{selected.certifications.map((c) => <div key={c} className="flex items-center gap-2 rounded-xl bg-violet-50 p-3 text-xs font-semibold text-violet-800"><Award size={15} /> {c}</div>)}</div> : <p className="text-xs text-slate-500">No certifications listed for this role.</p>}</Card>
        </div>
      </>}
    </div>
  )
}
