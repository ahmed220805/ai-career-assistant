import { useEffect, useRef, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import {
  CheckCircle2, Download, Eye, FileText, FileUp, FolderOpen, RefreshCw,
  ShieldCheck, Star, Trash2, UploadCloud,
} from 'lucide-react'
import api, { downloadFile, getErrorMessage } from '../lib/api'
import { useToast } from '../context/ToastContext'
import { Badge, Card, EmptyState, ErrorState, Loading, PageHeader, SectionTitle } from '../components/ui'

export function ResumeManagement() {
  const [resumes, setResumes] = useState([])
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(true)
  const [preview, setPreview] = useState(null)
  const [busyId, setBusyId] = useState(null)
  const toast = useToast()
  const navigate = useNavigate()
  const replaceRef = useRef({})

  const load = () => api.get('/resumes').then((r) => { setResumes(r.data.items); setError('') })
    .catch((e) => setError(getErrorMessage(e))).finally(() => setLoading(false))
  useEffect(() => { load() }, [])

  const remove = async (id) => {
    if (!window.confirm('Delete this resume permanently? Its analyses will also be removed.')) return
    setBusyId(id)
    try { await api.delete(`/resumes/${id}`); toast('Resume deleted'); load() }
    catch (e) { toast(getErrorMessage(e), 'error') } finally { setBusyId(null) }
  }
  const makePrimary = async (id) => {
    try { await api.post(`/resumes/${id}/primary`); toast('Primary resume updated'); load() }
    catch (e) { toast(getErrorMessage(e), 'error') }
  }
  const download = async (r) => {
    try { await downloadFile(`/resumes/${r.id}/download`, r.original_filename) }
    catch (e) { toast(getErrorMessage(e), 'error') }
  }
  const replace = async (id, event) => {
    const file = event.target.files?.[0]
    if (!file) return
    const fd = new FormData(); fd.append('file', file)
    setBusyId(id)
    try { await api.post(`/resumes/${id}/replace`, fd, { headers: { 'Content-Type': 'multipart/form-data' } }); toast('Resume replaced and re-parsed'); load() }
    catch (e) { toast(getErrorMessage(e), 'error') } finally { setBusyId(null) }
  }

  if (error) return <ErrorState message={error} onRetry={load} />
  if (loading) return <Loading label="Loading your resumes…" />

  return (
    <div className="space-y-6">
      <PageHeader eyebrow="Library" title="My Resumes" description="Manage, preview and download your uploaded resumes. Your files are stored privately."
        actions={<Link to="/app/resumes/upload" className="btn-primary"><UploadCloud size={16} /> Upload new resume</Link>} />

      {resumes.length === 0 ? (
        <EmptyState icon={FolderOpen} title="No resumes yet" description="Upload a PDF or DOCX resume to start analyzing and improving it."
          action={<Link to="/app/resumes/upload" className="btn-primary">Upload your first resume</Link>} />
      ) : (
        <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
          {resumes.map((r) => {
            const parsed = r.parsed_data || {}
            return (
              <Card key={r.id} className="flex flex-col">
                <div className="flex items-start gap-3">
                  <div className="flex h-12 w-12 shrink-0 items-center justify-center rounded-2xl bg-primary-50 text-primary-600"><FileText size={22} /></div>
                  <div className="min-w-0 flex-1">
                    <p className="truncate text-sm font-bold text-ink" title={r.original_filename}>{r.original_filename}</p>
                    <p className="mt-0.5 text-[11px] text-slate-400">{(r.file_size / 1024).toFixed(0)} KB · {r.mime_type.split('/')[1]?.toUpperCase()}</p>
                  </div>
                  {r.is_primary && <Badge tone="primary"><Star size={11} /> Primary</Badge>}
                </div>
                <div className="mt-4 space-y-1.5 text-xs text-slate-600">
                  <p><span className="font-semibold text-ink">Name:</span> {parsed.full_name || 'Not detected'}</p>
                  <p><span className="font-semibold text-ink">Skills:</span> {(parsed.skills || []).length} detected</p>
                  <p><span className="font-semibold text-ink">Uploaded:</span> {new Date(r.created_at).toLocaleDateString()}</p>
                </div>
                <div className="mt-3 flex flex-wrap gap-1.5">{(parsed.skills || []).slice(0, 4).map((s) => <Badge key={s.name} tone="slate">{s.name}</Badge>)}</div>
                <div className="mt-auto flex flex-wrap gap-2 border-t border-slate-100 pt-4">
                  <button onClick={() => setPreview(r)} className="btn-ghost !px-3 !py-2"><Eye size={15} /> Preview</button>
                  <button onClick={() => download(r)} className="btn-outline !px-3 !py-2"><Download size={15} /> Download</button>
                  <button onClick={() => replaceRef.current[r.id]?.click()} disabled={busyId === r.id} className="btn-outline !px-3 !py-2"><RefreshCw size={15} /> Replace</button>
                  <input ref={(el) => { replaceRef.current[r.id] = el }} type="file" accept=".pdf,.docx" hidden onChange={(e) => replace(r.id, e)} />
                  {!r.is_primary && <button onClick={() => makePrimary(r.id)} className="btn-outline !px-3 !py-2"><Star size={15} /> Set primary</button>}
                  <button onClick={() => remove(r.id)} disabled={busyId === r.id} className="btn-outline !border-rose-100 !text-rose-600 hover:!bg-rose-50 !px-3 !py-2"><Trash2 size={15} /></button>
                </div>
                <button onClick={() => navigate('/app/ats', { state: { resumeId: r.id } })} className="mt-3 text-xs font-bold text-primary-600 hover:underline">Analyze this resume →</button>
              </Card>
            )
          })}
        </div>
      )}

      {preview && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-ink/50 p-4 backdrop-blur-sm" onClick={() => setPreview(null)}>
          <div className="max-h-[88vh] w-full max-w-3xl overflow-hidden rounded-3xl bg-white shadow-2xl" onClick={(e) => e.stopPropagation()}>
            <div className="flex items-center justify-between border-b border-slate-100 px-6 py-4">
              <div><h3 className="text-sm font-bold text-ink">Resume preview</h3><p className="text-[11px] text-slate-400">{preview.original_filename}</p></div>
              <button onClick={() => setPreview(null)} className="rounded-lg px-2 py-1 text-slate-500 hover:bg-slate-100">✕</button>
            </div>
            <div className="max-h-[70vh] overflow-y-auto p-6">
              <div className="prose prose-sm max-w-none whitespace-pre-wrap text-[13px] leading-relaxed text-slate-700">
                {(() => {
                  const sections = preview.parsed_data?.sections || {}
                  const text = Object.entries(sections).map(([name, content]) => `${name.toUpperCase()}\n${content || ''}`).join('\n\n')
                  return text.trim() || 'No preview text available.'
                })()}
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}

export function ResumeUpload() {
  const [file, setFile] = useState(null)
  const [busy, setBusy] = useState(false)
  const [result, setResult] = useState(null)
  const toast = useToast()
  const navigate = useNavigate()

  const submit = async (e) => {
    e.preventDefault()
    if (!file) { toast('Choose a PDF or DOCX file first', 'error'); return }
    const fd = new FormData(); fd.append('file', file)
    setBusy(true)
    try {
      const { data } = await api.post('/resumes/upload', fd, { headers: { 'Content-Type': 'multipart/form-data' } })
      setResult(data); toast('Resume uploaded and parsed successfully')
    } catch (err) { toast(getErrorMessage(err), 'error') } finally { setBusy(false) }
  }

  return (
    <div className="mx-auto max-w-4xl space-y-6">
      <PageHeader eyebrow="Step 1" title="Upload your resume" description="PDF and DOCX files up to 10 MB. Files are validated by signature, stored outside the public web root and never executed." />
      <Card>
        <form onSubmit={submit} className="space-y-5">
          <label className="flex cursor-pointer flex-col items-center justify-center rounded-3xl border-2 border-dashed border-primary-200 bg-primary-50/40 px-6 py-14 text-center transition hover:border-primary-400 hover:bg-primary-50">
            <div className="flex h-16 w-16 items-center justify-center rounded-2xl gradient-bg text-white shadow-glow"><FileUp size={28} /></div>
            <p className="mt-5 text-base font-bold text-ink">{file ? file.name : 'Click to choose your resume'}</p>
            <p className="mt-1 text-xs text-slate-500">{file ? `${(file.size / 1024).toFixed(0)} KB selected` : 'PDF or DOCX · maximum 10 MB'}</p>
            <input type="file" accept=".pdf,.docx,application/pdf,application/vnd.openxmlformats-officedocument.wordprocessingml.document"
              hidden onChange={(e) => { setFile(e.target.files?.[0] || null); setResult(null) }} />
          </label>
          <div className="flex flex-wrap items-center justify-between gap-3">
            <p className="flex items-center gap-2 text-[11px] text-slate-500"><ShieldCheck size={15} className="text-emerald-500" /> Private storage · signature & MIME validated</p>
            <button className="btn-primary" disabled={busy || !file}>{busy ? 'Uploading & parsing…' : <><UploadCloud size={16} /> Upload resume</>}</button>
          </div>
        </form>
      </Card>

      {result && (
        <Card className="animate-fadeUp">
          <div className="flex items-center gap-3">
            <CheckCircle2 className="text-emerald-500" size={24} />
            <div><h3 className="text-base font-bold text-ink">Resume parsed successfully</h3><p className="text-xs text-slate-500">We extracted the following information from your file.</p></div>
          </div>
          <div className="mt-5 grid gap-4 sm:grid-cols-2">
            {[
              ['Full name', result.parsed_data?.full_name], ['Email', result.parsed_data?.email],
              ['Phone', result.parsed_data?.phone], ['Summary', result.parsed_data?.professional_summary?.slice(0, 100)],
            ].map(([label, value]) => <div key={label} className="rounded-xl bg-canvas p-3"><p className="text-[10px] font-bold uppercase tracking-wide text-slate-400">{label}</p><p className="mt-1 truncate text-sm font-semibold text-ink">{value || 'Not detected'}</p></div>)}
          </div>
          <div className="mt-4">
            <SectionTitle title={`Skills detected (${result.skills?.length || 0})`} />
            <div className="flex flex-wrap gap-2">{(result.skills || []).map((s) => <Badge key={s.name}>{s.name}</Badge>)}</div>
          </div>
          <div className="mt-6 flex flex-wrap gap-3">
            <button onClick={() => navigate('/app/ats', { state: { resumeId: result.id } })} className="btn-primary">Analyze this resume <span>→</span></button>
            <Link to="/app/resumes" className="btn-outline">Go to my resumes</Link>
          </div>
        </Card>
      )}
    </div>
  )
}
