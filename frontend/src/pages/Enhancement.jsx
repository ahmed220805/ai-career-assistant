import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import {
  Check, ChevronRight, Download, FileText, RotateCcw, Save, Sparkles,
  WandSparkles,
} from 'lucide-react'
import api, { downloadFile, getErrorMessage } from '../lib/api'
import { useToast } from '../context/ToastContext'
import { Badge, Card, EmptyState, ErrorState, Loading, PageHeader, SectionTitle } from '../components/ui'

const TIPS = [
  'Use action verbs and quantify your impact with numbers.',
  'Mirror the job description’s exact keywords where truthful.',
  'Keep bullets to one or two lines and avoid generic filler.',
  'Never add qualifications you cannot back up in an interview.',
]

export default function ResumeEnhancement() {
  const [resumes, setResumes] = useState([])
  const [resumeId, setResumeId] = useState('')
  const [jobTitle, setJobTitle] = useState('')
  const [jobDescription, setJobDescription] = useState('')
  const [result, setResult] = useState(null)
  const [edits, setEdits] = useState({})
  const [accepted, setAccepted] = useState([])
  const [history, setHistory] = useState([])
  const [saved, setSaved] = useState(null)
  const [busy, setBusy] = useState(false)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const toast = useToast()

  useEffect(() => {
    Promise.all([api.get('/resumes'), api.get('/resume/enhancements')])
      .then(([r, h]) => {
        setResumes(r.data.items)
        setHistory(h.data)
        setResumeId(String(r.data.items.find((x) => x.is_primary)?.id || r.data.items[0]?.id || ''))
      })
      .catch((e) => setError(getErrorMessage(e)))
      .finally(() => setLoading(false))
  }, [])

  const enhance = async (e) => {
    e.preventDefault()
    setBusy(true)
    setSaved(null)
    try {
      const { data } = await api.post('/resume/enhance', {
        resume_id: Number(resumeId),
        job_title: jobTitle || null,
        job_description: jobDescription || null,
      })
      setResult(data)
      setEdits(data.enhanced_content || {})
      setAccepted((data.suggestions || []).filter((s) => s.improved).map((s) => s.id))
      toast('Enhancement suggestions generated')
    } catch (err) { toast(getErrorMessage(err), 'error') } finally { setBusy(false) }
  }

  const save = async () => {
    if (!result) return
    setBusy(true)
    try {
      const { data } = await api.post('/resume/enhance/save', {
        enhancement_id: result.id, accepted_ids: accepted, edited_content: edits, generate_files: true,
      })
      setSaved(data)
      const { data: h } = await api.get('/resume/enhancements')
      setHistory(h)
      toast(data.message)
    } catch (err) { toast(getErrorMessage(err), 'error') } finally { setBusy(false) }
  }

  const download = async (id, fmt) => {
    try { await downloadFile(`/resume/enhancements/${id}/download/${fmt}`, `enhanced_resume.${fmt}`) }
    catch (e) { toast(getErrorMessage(e), 'error') }
  }

  if (error) return <ErrorState message={error} />
  if (loading) return <Loading label="Loading enhancement workspace…" />

  return (
    <div className="space-y-6">
      <PageHeader eyebrow="Module 04" title="AI Resume Enhancement"
        description="Rewrite summaries and bullet points for clarity and ATS alignment — grounded only in content already in your resume." />

      {resumes.length === 0 ? (
        <EmptyState icon={FileText} title="Upload a resume first" description="Enhancement reads your parsed resume, so an upload is required."
          action={<Link to="/app/resumes/upload" className="btn-primary">Upload resume</Link>} />
      ) : (
        <div className="grid gap-5 lg:grid-cols-[1fr_1.25fr]">
          <div className="space-y-5">
            <Card>
              <SectionTitle title="Enhancement setup" subtitle="Add a target role or job description for keyword alignment" />
              <form onSubmit={enhance} className="space-y-4">
                <div>
                  <label className="label">Resume</label>
                  <select className="input" value={resumeId} onChange={(e) => setResumeId(e.target.value)}>
                    {resumes.map((r) => <option key={r.id} value={r.id}>{r.original_filename}</option>)}
                  </select>
                </div>
                <div>
                  <label className="label">Target job title (optional)</label>
                  <input className="input" value={jobTitle} placeholder="e.g. Full Stack Developer"
                    onChange={(e) => setJobTitle(e.target.value)} />
                </div>
                <div>
                  <label className="label">Job description (optional)</label>
                  <textarea className="input min-h-[140px] resize-y" value={jobDescription} maxLength={30000}
                    placeholder="Paste the job description to surface truthful keyword opportunities…"
                    onChange={(e) => setJobDescription(e.target.value)} />
                </div>
                <button className="btn-primary w-full py-3" disabled={busy}>
                  {busy ? 'Working…' : <><WandSparkles size={17} /> Generate suggestions</>}
                </button>
              </form>
            </Card>

            <Card>
              <p className="flex items-center gap-2 text-xs font-bold text-primary-800"><Sparkles size={15} /> Writing principles</p>
              <ul className="mt-2 space-y-1.5">{TIPS.map((t) => <li key={t} className="flex gap-2 text-[11px] leading-relaxed text-slate-500"><Check size={12} className="mt-0.5 shrink-0 text-emerald-500" />{t}</li>)}</ul>
            </Card>

            {history.length > 0 && <Card>
              <SectionTitle title={`Previous enhancements (${history.length})`} />
              <div className="max-h-72 space-y-2 overflow-y-auto">
                {history.map((h) => (
                  <div key={h.id} className="flex items-center gap-3 rounded-xl border border-slate-100 p-3">
                    <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-primary-50 text-primary-600"><FileText size={16} /></div>
                    <div className="min-w-0 flex-1">
                      <p className="text-xs font-bold text-ink">Enhancement #{h.id}</p>
                      <p className="text-[11px] text-slate-400">{new Date(h.created_at).toLocaleString()} · {h.suggestion_count} suggestions</p>
                    </div>
                    {h.downloaded ? (
                      <div className="flex gap-1">
                        <button onClick={() => download(h.id, 'pdf')} className="rounded-lg p-1.5 text-primary-600 hover:bg-primary-50" title="Download PDF"><Download size={15} /></button>
                        <button onClick={() => download(h.id, 'docx')} className="rounded-lg p-1.5 text-primary-600 hover:bg-primary-50" title="Download DOCX"><FileText size={15} /></button>
                      </div>
                    ) : <Badge tone="slate">Draft</Badge>}
                  </div>))}
              </div>
            </Card>}
          </div>

          <div className="space-y-5">
            {!result ? (
              <EmptyState icon={WandSparkles} title="No suggestions yet"
                description="Choose a resume above and generate suggestions to see before-and-after rewrites." />
            ) : (
              <Card className="animate-fadeUp">
                <div className="flex flex-wrap items-center justify-between gap-3">
                  <SectionTitle title="Enhancement suggestions" subtitle="Accept what you agree with, then edit and save" />
                  <button onClick={save} className="btn-primary !px-3 !py-2" disabled={busy}><Save size={15} /> Save & generate files</button>
                </div>

                {saved && <div className="mb-4 flex flex-wrap items-center gap-3 rounded-xl border border-emerald-100 bg-emerald-50 p-3 text-xs font-semibold text-emerald-800">
                  <Check size={16} /> Saved successfully.
                  <button onClick={() => download(saved.id || result.id, 'pdf')} className="inline-flex items-center gap-1 font-bold underline"><Download size={13} /> PDF</button>
                  <button onClick={() => download(saved.id || result.id, 'docx')} className="inline-flex items-center gap-1 font-bold underline"><FileText size={13} /> DOCX</button>
                </div>}

                <div className="space-y-3">
                  {result.suggestions.map((s) => (
                    <div key={s.id} className={`rounded-2xl border p-4 ${accepted.includes(s.id) ? 'border-primary-200 bg-primary-50/30' : 'border-slate-100'}`}>
                      <div className="flex items-start gap-3">
                        <button
                          onClick={() => setAccepted((a) => a.includes(s.id) ? a.filter((x) => x !== s.id) : [...a, s.id])}
                          disabled={!s.improved}
                          className={`mt-0.5 flex h-5 w-5 shrink-0 items-center justify-center rounded-md border transition ${accepted.includes(s.id) ? 'border-primary-500 bg-primary-500 text-white' : 'border-slate-300 bg-white'} disabled:cursor-not-allowed disabled:opacity-40`}
                          aria-label={`Accept ${s.title}`}>
                          {accepted.includes(s.id) && <Check size={12} />}
                        </button>
                        <div className="min-w-0 flex-1">
                          <div className="flex flex-wrap items-center gap-2">
                            <p className="text-sm font-bold text-ink">{s.title}</p>
                            <Badge tone={s.type === 'rewrite' ? 'green' : s.type === 'keyword' ? 'violet' : 'amber'}>{s.section}</Badge>
                          </div>
                          <p className="mt-1 text-[11px] leading-relaxed text-slate-500">{s.reason}</p>

                          {s.improved ? (
                            <div className="mt-3 grid gap-3 sm:grid-cols-2">
                              <div className="rounded-xl bg-slate-50 p-3">
                                <p className="text-[10px] font-bold uppercase tracking-wide text-slate-400">Before</p>
                                <p className="mt-1 whitespace-pre-wrap text-[11px] leading-relaxed text-slate-500">{s.original || '—'}</p>
                              </div>
                              <div className="rounded-xl bg-white p-3 ring-1 ring-primary-100">
                                <p className="text-[10px] font-bold uppercase tracking-wide text-primary-500">After</p>
                                <textarea
                                  className="mt-1 min-h-[80px] w-full resize-y bg-transparent text-[11px] leading-relaxed text-ink outline-none"
                                  value={edits[s.id === 'summary' ? 'summary' : s.id === 'experience' ? 'experience' : 'skills'] ?? s.improved}
                                  onChange={(e) => setEdits({ ...edits, [s.id === 'summary' ? 'summary' : s.id === 'experience' ? 'experience' : 'skills']: e.target.value })} />
                              </div>
                            </div>
                          ) : (
                            <div className="mt-3 rounded-xl bg-amber-50 p-3 text-[11px] leading-relaxed text-amber-800">
                              <strong>Your input needed:</strong> {s.prompt}
                            </div>
                          )}
                          {s.keywords?.length > 0 && <div className="mt-2 flex flex-wrap gap-1.5">{s.keywords.map((k) => <Badge key={k} tone="amber">{k}</Badge>)}</div>}
                        </div>
                      </div>
                    </div>
                  ))}
                </div>

                {(result.weak_sections?.length > 0 || result.format_tips?.length > 0) && <div className="mt-5 grid gap-4 sm:grid-cols-2">
                  <div className="rounded-2xl bg-amber-50 p-4">
                    <p className="text-xs font-bold text-amber-800">Sections to add</p>
                    <div className="mt-2 flex flex-wrap gap-1.5">{result.weak_sections.length ? result.weak_sections.map((w) => <Badge key={w} tone="amber">{w}</Badge>) : <span className="text-[11px] text-amber-700">None — your resume is complete.</span>}</div>
                  </div>
                  <div className="rounded-2xl bg-slate-50 p-4">
                    <p className="text-xs font-bold text-ink">Formatting tips</p>
                    <ul className="mt-2 space-y-1 text-[11px] leading-relaxed text-slate-500">{result.format_tips.map((t) => <li key={t}>• {t}</li>)}</ul>
                  </div>
                </div>}

                <div className="mt-5 flex items-center gap-2 border-t border-slate-100 pt-4 text-[11px] text-slate-500">
                  <RotateCcw size={13} /> Your original resume is never overwritten. Review every change before submitting.
                </div>
              </Card>
            )}
          </div>
        </div>
      )}
      <div className="flex justify-center"><Link to="/app/ats" className="btn-outline">Back to ATS analyzer <ChevronRight size={15} /></Link></div>
    </div>
  )
}
