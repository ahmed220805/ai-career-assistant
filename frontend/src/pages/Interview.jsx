import { useEffect, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import {
  ArrowLeft, BookOpenText, CheckCircle2, ChevronRight, Clock, Lightbulb,
  MessageSquareText, Play, Sparkles, Target, TrendingUp,
} from 'lucide-react'
import api, { getErrorMessage } from '../lib/api'
import { useToast } from '../context/ToastContext'
import { Badge, Card, EmptyState, ErrorState, Loading, PageHeader, ProgressBar, SectionTitle, StatCard } from '../components/ui'

const TYPES = [
  { id: 'technical', label: 'Technical', icon: Target },
  { id: 'hr', label: 'HR', icon: MessageSquareText },
  { id: 'behavioral', label: 'Behavioral', icon: Lightbulb },
  { id: 'job_specific', label: 'Job-specific', icon: BookOpenText },
]

export function InterviewPrep() {
  const [sessions, setSessions] = useState([])
  const [progress, setProgress] = useState(null)
  const [form, setForm] = useState({ role_title: 'Full Stack Developer', count_per_type: 4, types: ['technical', 'hr', 'behavioral'] })
  const [busy, setBusy] = useState(false)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const toast = useToast()
  const navigate = useNavigate()

  const load = () => Promise.all([api.get('/interview/sessions'), api.get('/interview/progress')])
    .then(([s, p]) => { setSessions(s.data); setProgress(p.data); setError('') })
    .catch((e) => setError(getErrorMessage(e)))
    .finally(() => setLoading(false))
  useEffect(() => { load() }, [])

  const generate = async (e) => {
    e.preventDefault()
    setBusy(true)
    try {
      const { data } = await api.post('/interview/generate', {
        role_title: form.role_title,
        question_types: form.types,
        count_per_type: form.count_per_type,
      })
      toast(`${data.questions.length} interview questions generated`)
      navigate(`/app/interview/questions/${data.session.id}`)
    } catch (err) { toast(getErrorMessage(err), 'error') } finally { setBusy(false) }
  }

  const toggleType = (id) => setForm((f) => ({
    ...f, types: f.types.includes(id) ? f.types.filter((t) => t !== id) : [...f.types, id],
  }))

  if (error) return <ErrorState message={error} onRetry={load} />
  if (loading) return <Loading label="Loading interview workspace…" />

  return (
    <div className="space-y-6">
      <PageHeader eyebrow="Module 05" title="Interview Preparation"
        description="Practice resume-specific technical, HR and behavioral questions with real answer feedback." />

      <div className="grid gap-4 sm:grid-cols-4">
        <StatCard icon={MessageSquareText} label="Sessions" value={progress.sessions} tone="primary" />
        <StatCard icon={Target} label="Questions" value={progress.total_questions} tone="violet" />
        <StatCard icon={CheckCircle2} label="Answered" value={progress.answered} tone="green" />
        <StatCard icon={TrendingUp} label="Average score" value={progress.average_score ?? '—'} hint="Across all answers" tone="amber" />
      </div>

      <div className="grid gap-5 lg:grid-cols-[1fr_1.2fr]">
        <Card>
          <SectionTitle title="Start a practice session" subtitle="Questions are generated from your primary resume" />
          <form onSubmit={generate} className="space-y-4">
            <div>
              <label className="label">Role title</label>
              <input className="input" required minLength={2} value={form.role_title}
                placeholder="e.g. Full Stack Developer"
                onChange={(e) => setForm({ ...form, role_title: e.target.value })} />
            </div>
            <div>
              <label className="label">Question categories</label>
              <div className="grid grid-cols-2 gap-2">
                {TYPES.map(({ id, label, icon: Icon }) => (
                  <button key={id} type="button" onClick={() => toggleType(id)} disabled={form.types.length === 1}
                    className={`flex items-center gap-2 rounded-xl border px-3 py-2.5 text-xs font-semibold transition ${form.types.includes(id) ? 'border-primary-300 bg-primary-50 text-primary-700' : 'border-slate-200 text-slate-500 hover:border-primary-200'}`}>
                    <Icon size={14} /> {label}
                    {form.types.includes(id) && <CheckCircle2 size={13} className="ml-auto" />}
                  </button>
                ))}
              </div>
            </div>
            <div>
              <label className="label">Questions per category</label>
              <input className="input" type="number" min={1} max={8} value={form.count_per_type}
                onChange={(e) => setForm({ ...form, count_per_type: Number(e.target.value) })} />
            </div>
            <button className="btn-primary w-full py-3" disabled={busy || form.types.length === 0}>
              {busy ? 'Generating questions…' : <><Play size={16} /> Start practice session</>}
            </button>
          </form>
        </Card>

        <Card>
          <SectionTitle title="Your sessions" subtitle={`${sessions.length} total · ${progress.progress_pct}% of questions answered`} />
          {sessions.length === 0 ? (
            <EmptyState icon={MessageSquareText} title="No sessions yet" description="Generate your first set of questions to start practising." />
          ) : (
            <div className="max-h-[430px] space-y-3 overflow-y-auto pr-1">
              {sessions.map((s) => (
                <button key={s.id} onClick={() => navigate(`/app/interview/questions/${s.id}`)}
                  className="flex w-full items-center gap-3 rounded-2xl border border-slate-100 p-4 text-left transition hover:border-primary-200 hover:bg-primary-50/30">
                  <div className="flex h-11 w-11 shrink-0 items-center justify-center rounded-2xl bg-primary-50 text-primary-600"><MessageSquareText size={19} /></div>
                  <div className="min-w-0 flex-1">
                    <p className="truncate text-sm font-bold text-ink">{s.role_title}</p>
                    <p className="text-[11px] text-slate-400">{s.question_count} questions · {new Date(s.created_at).toLocaleDateString()}</p>
                    <ProgressBar value={s.progress_pct} className="mt-2" />
                  </div>
                  <div className="text-right">
                    {s.score != null && <p className="text-lg font-extrabold text-primary-600">{s.score}</p>}
                    <p className="text-[10px] font-semibold text-slate-400">{s.answered_count}/{s.question_count} answered</p>
                    <Badge tone={s.status === 'completed' ? 'green' : 'amber'} className="mt-1">{s.status.replace('_', ' ')}</Badge>
                  </div>
                  <ChevronRight size={16} className="text-slate-300" />
                </button>
              ))}
            </div>
          )}
        </Card>
      </div>
    </div>
  )
}

export function InterviewQuestions() {
  const { id } = useParams()
  const [data, setData] = useState(null)
  const [active, setActive] = useState(0)
  const [answer, setAnswer] = useState('')
  const [feedback, setFeedback] = useState(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const toast = useToast()

  const load = () => api.get(`/interview/${id}`).then((r) => {
    setData(r.data)
    const firstUnanswered = r.data.questions.findIndex((q) => !q.answer)
    setActive(firstUnanswered >= 0 ? firstUnanswered : 0)
  }).catch((e) => setError(getErrorMessage(e)))
  useEffect(() => { load() }, [id])

  const select = (index) => {
    setActive(index)
    const q = data.questions[index]
    setAnswer(q.answer?.answer || '')
    setFeedback(q.answer ? { score: q.answer.score, feedback: q.answer.feedback } : null)
  }
  useEffect(() => {
    if (!data) return
    const q = data.questions[active]
    setAnswer(q?.answer?.answer || '')
    setFeedback(q?.answer ? { score: q.answer.score, feedback: q.answer.feedback } : null)
  }, [active, data?.session?.id])

  const submit = async (e) => {
    e.preventDefault()
    if (answer.trim().length < 10) { toast('Write at least 10 characters', 'error'); return }
    setBusy(true)
    try {
      const { data: evaluation } = await api.post('/interview/answer', { question_id: data.questions[active].id, answer })
      setFeedback(evaluation)
      await load()
      toast('Answer evaluated')
    } catch (err) { toast(getErrorMessage(err), 'error') } finally { setBusy(false) }
  }

  if (error) return <ErrorState message={error} onRetry={load} />
  if (!data) return <Loading label="Loading questions…" />
  const { session, questions } = data
  const q = questions[active]
  const answered = questions.filter((x) => x.answer).length

  return (
    <div className="space-y-6">
      <PageHeader eyebrow="Live practice" title={session.role_title}
        description={`${answered}/${questions.length} questions answered · ${session.progress_pct}% complete`}
        actions={<Link to="/app/interview" className="btn-outline"><ArrowLeft size={15} /> All sessions</Link>} />

      <div className="grid gap-5 lg:grid-cols-[280px_1fr]">
        <Card className="h-fit">
          <SectionTitle title="Questions" />
          <div className="max-h-[620px] space-y-1.5 overflow-y-auto pr-1">
            {questions.map((item, i) => (
              <button key={item.id} onClick={() => { setActive(i); select(i) }}
                className={`flex w-full items-start gap-2.5 rounded-xl px-3 py-2.5 text-left transition ${i === active ? 'bg-primary-50 ring-1 ring-primary-100' : 'hover:bg-slate-50'}`}>
                <span className={`flex h-6 w-6 shrink-0 items-center justify-center rounded-lg text-[10px] font-bold ${item.answer ? 'bg-emerald-500 text-white' : i === active ? 'bg-primary-500 text-white' : 'bg-slate-100 text-slate-500'}`}>
                  {item.answer ? <CheckCircle2 size={13} /> : i + 1}
                </span>
                <span className="min-w-0">
                  <span className="block truncate text-[11px] font-bold text-ink">{item.question}</span>
                  <span className="text-[10px] capitalize text-slate-400">{item.question_type.replace('_', ' ')} · {item.difficulty}</span>
                </span>
              </button>
            ))}
          </div>
        </Card>

        <div className="space-y-5">
          <Card>
            <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
              <div className="flex gap-2">
                <Badge tone="violet">{q.question_type.replace('_', ' ')}</Badge>
                <Badge tone="slate">{q.difficulty}</Badge>
              </div>
              <div className="flex items-center gap-2 text-[11px] font-semibold text-slate-500"><Clock size={13} /> Question {active + 1} of {questions.length}</div>
            </div>
            <ProgressBar value={(answered / questions.length) * 100} className="mb-5" color="bg-emerald-500" />
            <h2 className="text-lg font-bold leading-snug text-ink">{q.question}</h2>
            {q.guidance && <div className="mt-3 flex gap-2 rounded-xl bg-primary-50 p-3 text-[11px] leading-relaxed text-primary-800"><Lightbulb size={15} className="mt-0.5 shrink-0" /> {q.guidance}</div>}

            <form onSubmit={submit} className="mt-5 space-y-3">
              <label className="label">Your answer</label>
              <textarea className="input min-h-[190px] resize-y leading-relaxed" value={answer} maxLength={10000}
                placeholder="Use the STAR structure: Situation, Task, Action, Result. Aim for 40–100 words…"
                onChange={(e) => setAnswer(e.target.value)} />
              <div className="flex items-center justify-between gap-3">
                <p className="text-[11px] text-slate-400">{answer.trim().split(/\s+/).filter(Boolean).length} words · minimum 10 characters</p>
                <button className="btn-primary" disabled={busy}>{busy ? 'Evaluating…' : <><Sparkles size={15} /> Submit answer</>}</button>
              </div>
            </form>
          </Card>

          {feedback && <Card className="animate-fadeUp">
            <div className="flex items-center justify-between gap-3">
              <SectionTitle title="Answer feedback" subtitle="Scored from relevance, detail and structure" />
              <div className={`flex h-14 w-14 flex-col items-center justify-center rounded-2xl ${feedback.score >= 70 ? 'bg-emerald-50 text-emerald-600' : feedback.score >= 40 ? 'bg-amber-50 text-amber-600' : 'bg-rose-50 text-rose-600'}`}>
                <span className="text-lg font-extrabold">{Math.round(feedback.score)}</span><span className="text-[9px] font-bold uppercase">/ 100</span>
              </div>
            </div>
            <div className="grid gap-4 sm:grid-cols-2">
              <div className="rounded-2xl border border-emerald-100 bg-emerald-50/40 p-4">
                <p className="text-xs font-bold text-emerald-800">What worked</p>
                <ul className="mt-2 space-y-1.5">{(feedback.feedback?.strengths || []).map((s, i) => <li key={i} className="flex gap-2 text-[11px] leading-relaxed text-emerald-900/75"><CheckCircle2 size={13} className="mt-0.5 shrink-0" />{s}</li>)}</ul>
              </div>
              <div className="rounded-2xl border border-amber-100 bg-amber-50/40 p-4">
                <p className="text-xs font-bold text-amber-800">Improve next time</p>
                <ul className="mt-2 space-y-1.5">{(feedback.feedback?.improvements || []).map((s, i) => <li key={i} className="flex gap-2 text-[11px] leading-relaxed text-amber-900/75"><Target size={13} className="mt-0.5 shrink-0" />{s}</li>)}</ul>
              </div>
            </div>
            <div className="mt-4 rounded-2xl bg-slate-50 p-4">
              <p className="text-xs font-bold text-ink">Suggested approach</p>
              <p className="mt-1.5 text-[11px] leading-relaxed text-slate-600">{q.sample_answer}</p>
            </div>
          </Card>}

          <div className="flex justify-between">
            <button className="btn-outline" disabled={active === 0} onClick={() => setActive(active - 1)}><ArrowLeft size={15} /> Previous</button>
            <button className="btn-outline" disabled={active === questions.length - 1} onClick={() => setActive(active + 1)}>Next <ChevronRight size={15} /></button>
          </div>
        </div>
      </div>
    </div>
  )
}
