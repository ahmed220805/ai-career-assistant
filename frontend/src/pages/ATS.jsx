import { useEffect, useState } from 'react'
import { Link, useLocation, useNavigate, useParams } from 'react-router-dom'
import {
  Area, AreaChart, CartesianGrid, Radar, RadarChart, PolarGrid, PolarAngleAxis,
  ResponsiveContainer, Tooltip, XAxis, YAxis,
} from 'recharts'
import {
  AlertCircle, ArrowLeft, BarChart3, CheckCircle2, ChevronRight, Download,
  FileSearch, Info, Lightbulb, Sparkles, Target,
} from 'lucide-react'
import api, { getErrorMessage } from '../lib/api'
import { useToast } from '../context/ToastContext'
import { Badge, Card, EmptyState, ErrorState, Loading, PageHeader, ProgressBar, ScoreRing, SectionTitle } from '../components/ui'

const SAMPLE_JD = `We are hiring a Full Stack Developer with 3+ years of experience building web applications.
Required skills: Python, FastAPI, React, TypeScript, SQL, MySQL, Docker, AWS, REST APIs and Git.
You will design scalable REST APIs, build responsive front-end interfaces, write tests, and work with CI/CD pipelines.
Experience with machine learning and data analysis is a plus. A bachelor's degree in computer science or related field is preferred.`

export function ATSAnalyzer() {
  const location = useLocation()
  const navigate = useNavigate()
  const toast = useToast()
  const [resumes, setResumes] = useState([])
  const [loading, setLoading] = useState(true)
  const [form, setForm] = useState({ resume_id: location.state?.resumeId || '', job_title: '', company: '', job_description: '' })
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  useEffect(() => {
    api.get('/resumes').then((r) => {
      const items = r.data.items
      setResumes(items)
      const preset = location.state?.resumeId
      setForm((f) => ({ ...f, resume_id: String(f.resume_id || preset || items.find((x) => x.is_primary)?.id || items[0]?.id || '') }))
    }).catch((e) => setError(getErrorMessage(e))).finally(() => setLoading(false))
  }, [])

  const submit = async (e) => {
    e.preventDefault()
    setBusy(true)
    try {
      const { data } = await api.post('/ats/analyze', {
        resume_id: Number(form.resume_id), job_title: form.job_title || 'Target role',
        company: form.company || null, job_description: form.job_description,
      })
      toast('Analysis complete')
      navigate(`/app/ats/results/${data.id}`)
    } catch (err) { toast(getErrorMessage(err), 'error') } finally { setBusy(false) }
  }

  if (error) return <ErrorState message={error} />
  if (loading) return <Loading label="Loading resumes…" />

  return (
    <div className="space-y-6">
      <PageHeader eyebrow="Module 02" title="ATS Resume Analyzer" description="Paste a job description to measure real keyword, skill and semantic compatibility with your resume." />
      {resumes.length === 0 ? (
        <EmptyState icon={FileSearch} title="Upload a resume first" description="ATS analysis needs a parsed resume to compare against the job description."
          action={<Link to="/app/resumes/upload" className="btn-primary">Upload resume</Link>} />
      ) : (
        <div className="grid gap-5 lg:grid-cols-[1.4fr_1fr]">
          <Card>
            <form onSubmit={submit} className="space-y-5">
              <div>
                <label className="label">Select resume</label>
                <select className="input" required value={form.resume_id} onChange={(e) => setForm({ ...form, resume_id: e.target.value })}>
                  <option value="">Choose a resume…</option>
                  {resumes.map((r) => <option key={r.id} value={r.id}>{r.original_filename}{r.is_primary ? ' (primary)' : ''}</option>)}
                </select>
              </div>
              <div className="grid gap-4 sm:grid-cols-2">
                <div><label className="label">Job title</label><input className="input" value={form.job_title} placeholder="e.g. Full Stack Developer" onChange={(e) => setForm({ ...form, job_title: e.target.value })} /></div>
                <div><label className="label">Company (optional)</label><input className="input" value={form.company} placeholder="e.g. Acme Corp" onChange={(e) => setForm({ ...form, company: e.target.value })} /></div>
              </div>
              <div>
                <div className="mb-1.5 flex items-center justify-between">
                  <label className="label !mb-0">Job description</label>
                  <button type="button" onClick={() => setForm({ ...form, job_description: SAMPLE_JD })} className="text-[11px] font-bold text-primary-600 hover:underline">Use sample</button>
                </div>
                <textarea className="input min-h-[260px] resize-y leading-relaxed" required minLength={40} maxLength={30000}
                  value={form.job_description} placeholder="Paste the full job description here (at least 40 characters)…"
                  onChange={(e) => setForm({ ...form, job_description: e.target.value })} />
                <p className="mt-1 text-[11px] text-slate-400">{form.job_description.length} / 30000 characters</p>
              </div>
              <button className="btn-primary w-full py-3" disabled={busy || form.job_description.trim().length < 40}>
                {busy ? 'Analyzing resume…' : <><Sparkles size={17} /> Analyze resume</>}
              </button>
            </form>
          </Card>
          <div className="space-y-4">
            <Card>
              <SectionTitle title="How the score works" />
              <div className="space-y-3">
                {[
                  ['Keyword coverage', '32%', 'Weighted terms found in your resume'],
                  ['Skills match', '24%', 'Taxonomy skills required vs present'],
                  ['Semantic similarity', '14%', 'TF-IDF with synonym expansion'],
                  ['Experience relevance', '14%', 'Experience and project text overlap'],
                  ['Education relevance', '6%', 'Required education terms found'],
                  ['Formatting & sections', '10%', 'Structure, contact details and bullets'],
                ].map(([label, weight, desc]) => (
                  <div key={label} className="flex items-start gap-3">
                    <Badge tone="violet">{weight}</Badge>
                    <div><p className="text-xs font-bold text-ink">{label}</p><p className="text-[11px] text-slate-500">{desc}</p></div>
                  </div>
                ))}
              </div>
            </Card>
            <div className="rounded-2xl border border-amber-100 bg-amber-50 p-4 text-xs leading-relaxed text-amber-800">
              <p className="flex items-center gap-2 font-bold"><Info size={15} /> Important</p>
              <p className="mt-1.5">The score is an estimated compatibility indicator based on your data — not a guarantee of passing an employer's ATS. Employers use different systems and human review.</p>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}

export function ATSResults() {
  const { id } = useParams()
  const [analysis, setAnalysis] = useState(null)
  const [error, setError] = useState('')
  const load = () => api.get(`/ats/${id}`).then((r) => setAnalysis(r.data)).catch((e) => setError(getErrorMessage(e)))
  useEffect(() => { load() }, [id])
  if (error) return <ErrorState message={error} onRetry={load} />
  if (!analysis) return <Loading label="Loading analysis…" />

  const scores = analysis.scores || {}
  const radarData = [
    { subject: 'Keywords', value: analysis.keyword_match_pct },
    { subject: 'Skills', value: analysis.skills_match_pct },
    { subject: 'Semantic', value: analysis.semantic_similarity_pct },
    { subject: 'Experience', value: analysis.experience_relevance },
    { subject: 'Education', value: analysis.education_relevance },
    { subject: 'Formatting', value: analysis.formatting_score },
  ]
  const sectionData = Object.values(analysis.section_analysis || {}).map((s) => ({ name: s.label, score: s.score }))
  const tone = (v) => v >= 75 ? 'green' : v >= 50 ? 'amber' : 'red'

  return (
    <div className="space-y-6">
      <PageHeader eyebrow="Analysis results" title={`ATS analysis · ${analysis.job_title}`}
        description={`Analyzed ${analysis.resume_filename || 'your resume'} on ${new Date(analysis.created_at).toLocaleString()}.`}
        actions={<><Link to="/app/ats/history" className="btn-outline"><ArrowLeft size={15} /> History</Link>
          <Link to="/app/enhancement" className="btn-primary"><Sparkles size={15} /> Enhance resume</Link></>} />

      <div className="grid gap-5 lg:grid-cols-3">
        <Card className="flex flex-col items-center justify-center text-center lg:col-span-1">
          <ScoreRing score={analysis.overall_score} size={200} />
          <Badge tone={tone(analysis.overall_score)} className="mt-3">{analysis.overall_score >= 75 ? 'Strong match' : analysis.overall_score >= 50 ? 'Good potential' : 'Needs improvement'}</Badge>
          <p className="mt-4 text-sm leading-relaxed text-slate-600">{analysis.summary}</p>
          <div className="mt-4 w-full rounded-xl bg-amber-50 p-3 text-left text-[11px] leading-relaxed text-amber-800"><Info size={13} className="mb-1" /> {analysis.disclaimer}</div>
        </Card>

        <Card className="lg:col-span-2">
          <SectionTitle title="Score breakdown" subtitle="Calculated from your resume and job description" />
          <div className="grid gap-5 sm:grid-cols-2">
            <div className="h-64"><ResponsiveContainer width="100%" height="100%">
              <RadarChart data={radarData} outerRadius="72%"><PolarGrid stroke="#E9E5F5" /><PolarAngleAxis dataKey="subject" tick={{ fontSize: 10, fill: '#64748B' }} />
                <Radar name="Score" dataKey="value" stroke="#6E4BF1" fill="#8E6EF5" fillOpacity={0.4} />
                <Tooltip contentStyle={{ borderRadius: 10, fontSize: 11 }} />
              </RadarChart>
            </ResponsiveContainer></div>
            <div className="space-y-3">
              {[['Keyword match', analysis.keyword_match_pct], ['Skills match', analysis.skills_match_pct],
                ['Semantic similarity', analysis.semantic_similarity_pct], ['Experience relevance', analysis.experience_relevance],
                ['Education relevance', analysis.education_relevance], ['Formatting', analysis.formatting_score]].map(([label, value]) => (
                <div key={label}>
                  <div className="mb-1 flex justify-between text-[11px] font-semibold text-slate-600"><span>{label}</span><span>{value}%</span></div>
                  <ProgressBar value={value} color={value >= 75 ? 'bg-emerald-500' : value >= 50 ? 'bg-primary-500' : 'bg-amber-500'} />
                </div>
              ))}
            </div>
          </div>
        </Card>
      </div>

      <div className="grid gap-5 lg:grid-cols-3">
        <Card>
          <SectionTitle title={`Matched keywords (${analysis.matched_keywords.length})`} />
          <div className="flex flex-wrap gap-2">{analysis.matched_keywords.length ? analysis.matched_keywords.map((k) => <Badge key={k} tone="green"><CheckCircle2 size={11} /> {k}</Badge>)
            : <p className="text-xs text-slate-500">No matched keywords detected.</p>}</div>
        </Card>
        <Card>
          <SectionTitle title={`Missing keywords (${analysis.missing_keywords.length})`} />
          <div className="flex flex-wrap gap-2">{analysis.missing_keywords.length ? analysis.missing_keywords.map((k) => <Badge key={k} tone="amber"><AlertCircle size={11} /> {k}</Badge>)
            : <p className="text-xs text-slate-500">No important keywords missing.</p>}</div>
        </Card>
        <Card>
          <SectionTitle title={`Technical skill gaps (${analysis.technical_gaps.length})`} />
          <div className="flex flex-wrap gap-2">{analysis.technical_gaps.length ? analysis.technical_gaps.map((k) => <Badge key={k} tone="red"><Target size={11} /> {k}</Badge>)
            : <p className="text-xs text-slate-500">No technical gaps detected.</p>}</div>
        </Card>
      </div>

      <div className="grid gap-5 lg:grid-cols-2">
        <Card>
          <SectionTitle title="Actionable suggestions" subtitle="Derived from the gaps detected in your analysis" />
          <div className="max-h-[520px] space-y-3 overflow-y-auto pr-1">
            {analysis.suggestions.length ? analysis.suggestions.map((s, i) => (
              <div key={i} className="rounded-xl border border-slate-100 p-3.5">
                <div className="flex items-start justify-between gap-2"><p className="text-xs font-bold text-ink">{s.title}</p><Badge tone={s.priority === 'high' ? 'red' : s.priority === 'medium' ? 'amber' : 'slate'}>{s.priority}</Badge></div>
                <p className="mt-1.5 text-[11px] leading-relaxed text-slate-500">{s.detail}</p>
              </div>)) : <p className="text-sm text-slate-500">No suggestions — strong alignment.</p>}
          </div>
        </Card>
        <div className="space-y-5">
          <Card>
            <SectionTitle title="Section-wise analysis" />
            <div className="space-y-3">{Object.entries(analysis.section_analysis || {}).map(([key, s]) => (
              <div key={key}>
                <div className="flex items-center justify-between text-xs"><span className="font-semibold text-ink">{s.label}</span><span className="text-slate-500">{s.score}/100</span></div>
                <ProgressBar value={s.score} className="my-1.5" />
                <p className="text-[11px] text-slate-400">{s.note} · {s.word_count} words</p>
              </div>))}</div>
          </Card>
          <Card>
            <SectionTitle title="Section scores" />
            <div className="h-52"><ResponsiveContainer width="100%" height="100%">
              <AreaChart data={sectionData} margin={{ top: 6, right: 10, left: -25, bottom: 0 }}>
                <CartesianGrid strokeDasharray="4 4" vertical={false} stroke="#EFEDF5" />
                <XAxis dataKey="name" tick={{ fontSize: 9, fill: '#94A3B8' }} axisLine={false} tickLine={false} />
                <YAxis domain={[0, 100]} tick={{ fontSize: 10, fill: '#94A3B8' }} axisLine={false} tickLine={false} />
                <Tooltip contentStyle={{ borderRadius: 10, fontSize: 11 }} />
                <Area type="monotone" dataKey="score" stroke="#8E6EF5" strokeWidth={2} fill="#8E6EF5" fillOpacity={0.16} />
              </AreaChart>
            </ResponsiveContainer></div>
          </Card>
        </div>
      </div>
      <div className="flex justify-center"><Link to="/app/ats" className="btn-outline"><ChevronRight size={15} /> Analyze another resume</Link></div>
    </div>
  )
}

export function ATSHistory() {
  const [items, setItems] = useState([])
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(true)
  const toast = useToast()
  const load = () => api.get('/ats/history').then((r) => setItems(r.data)).catch((e) => setError(getErrorMessage(e))).finally(() => setLoading(false))
  useEffect(() => { load() }, [])
  const remove = async (id) => {
    if (!window.confirm('Delete this analysis?')) return
    try { await api.delete(`/ats/${id}`); toast('Analysis deleted'); load() } catch (e) { toast(getErrorMessage(e), 'error') }
  }

  if (error) return <ErrorState message={error} onRetry={load} />
  if (loading) return <Loading label="Loading score history…" />
  const chart = items.slice().reverse().map((a) => ({ name: new Date(a.created_at).toLocaleDateString(undefined, { month: 'short', day: 'numeric' }), score: a.overall_score }))

  return (
    <div className="space-y-6">
      <PageHeader eyebrow="Progress" title="ATS Score History" description="Every analysis you've run, with real scores over time."
        actions={<Link to="/app/ats" className="btn-primary"><Sparkles size={15} /> New analysis</Link>} />
      {items.length === 0 ? <EmptyState icon={BarChart3} title="No history yet" description="Run an ATS analysis to build your score timeline."
        action={<Link to="/app/ats" className="btn-primary">Analyze resume</Link>} /> : <>
        <Card>
          <SectionTitle title="Score trend" />
          <div className="h-64"><ResponsiveContainer width="100%" height="100%">
            <AreaChart data={chart} margin={{ top: 8, right: 12, left: -22, bottom: 0 }}>
              <CartesianGrid strokeDasharray="4 4" vertical={false} stroke="#EFEDF5" />
              <XAxis dataKey="name" tick={{ fontSize: 11, fill: '#94A3B8' }} axisLine={false} tickLine={false} />
              <YAxis domain={[0, 100]} tick={{ fontSize: 11, fill: '#94A3B8' }} axisLine={false} tickLine={false} />
              <Tooltip contentStyle={{ borderRadius: 10, fontSize: 11 }} />
              <Area type="monotone" dataKey="score" stroke="#6E4BF1" strokeWidth={3} fill="#6E4BF1" fillOpacity={0.15} />
            </AreaChart>
          </ResponsiveContainer></div>
        </Card>
        <Card className="overflow-x-auto">
          <SectionTitle title={`All analyses (${items.length})`} />
          <table className="w-full min-w-[700px] text-left text-xs">
            <thead className="border-b border-slate-100 text-slate-400"><tr><th className="py-2 font-semibold">Role</th><th className="py-2 font-semibold">Score</th><th className="py-2 font-semibold">Keywords</th><th className="py-2 font-semibold">Skills</th><th className="py-2 font-semibold">Date</th><th className="py-2" /></tr></thead>
            <tbody className="divide-y divide-slate-50">
              {items.map((a) => <tr key={a.id} className="hover:bg-slate-50/60">
                <td className="py-3 font-semibold text-ink">{a.job_title}</td>
                <td className="py-3"><Badge tone={a.overall_score >= 75 ? 'green' : a.overall_score >= 50 ? 'amber' : 'red'}>{a.overall_score}</Badge></td>
                <td className="py-3 text-slate-600">{a.keyword_match_pct}%</td>
                <td className="py-3 text-slate-600">{a.skills_match_pct}%</td>
                <td className="py-3 text-slate-400">{new Date(a.created_at).toLocaleString()}</td>
                <td className="py-3 text-right"><Link to={`/app/ats/results/${a.id}`} className="font-bold text-primary-600 hover:underline">View</Link> <button onClick={() => remove(a.id)} className="ml-3 font-bold text-rose-500 hover:underline">Delete</button></td>
              </tr>)}
            </tbody>
          </table>
        </Card>
      </>}
    </div>
  )
}
