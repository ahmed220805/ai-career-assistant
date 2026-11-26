import { useState } from 'react'
import { Link } from 'react-router-dom'
import {
  AlertCircle, BookOpenText, ChevronDown, CircleHelp, FileSearch, Info,
  MessageSquareText, ShieldCheck, Sparkles, UploadCloud, WandSparkles,
} from 'lucide-react'
import { Card, PageHeader, SectionTitle } from '../components/ui'

const FAQS = [
  {
    q: 'How is the ATS score calculated?',
    a: 'It is a weighted combination of keyword coverage (32%), skills match (24%), semantic text similarity (14%), experience relevance (14%), education relevance (6%), formatting (6%) and section completeness (4%). Every component is computed from your resume text and the job description — nothing is random. An optional language model may add commentary, but it never changes the numeric score.',
  },
  {
    q: 'Does a high score guarantee an interview?',
    a: 'No. The score is an estimated compatibility indicator. Real employers use different applicant tracking systems, weightings and human reviewers. Treat the result as guidance for improving clarity and relevance, not as a prediction of a specific hiring outcome.',
  },
  {
    q: 'What file types can I upload?',
    a: 'PDF and DOCX resumes up to the configured limit (10 MB by default). Files are validated by extension, MIME type and magic bytes, renamed to a random identifier and stored outside the public web root. Downloads require an authenticated request.',
  },
  {
    q: 'Will AI invent experience or skills on my resume?',
    a: 'No. Enhancement rewrites only text already present in your resume. When a job description needs a skill you have not listed, the app flags it as a prompt for you to add only if truthful. Missing experience sections become requests for your input, not generated qualifications.',
  },
  {
    q: 'Where is my data stored?',
    a: 'In the configured MySQL database and a private upload directory on the server. Every record is scoped to your account and checked on each request. Passwords are hashed with Argon2, refresh tokens are stored as SHA-256 hashes and rotated on use.',
  },
  {
    q: 'Can I use my own AI API key?',
    a: 'Yes. Set LLM_PROVIDER=openai (or ollama), plus LLM_API_KEY / LLM_BASE_URL / LLM_MODEL in the server environment. Without external AI configured, the deterministic local NLP engine powers all analysis. See the project README for details.',
  },
]

const WORKFLOW = [
  { icon: UploadCloud, title: '1 · Upload', text: 'Add your PDF or DOCX resume. Text and skills are extracted automatically.', to: '/app/resumes/upload' },
  { icon: FileSearch, title: '2 · Analyze', text: 'Paste a job description and review a real, broken-down compatibility score.', to: '/app/ats' },
  { icon: Sparkles, title: '3 · Explore roles', text: 'Generate skill-gap analysis, certifications and a week-by-week roadmap.', to: '/app/career' },
  { icon: WandSparkles, title: '4 · Enhance', text: 'Review before/after rewrites and download an ATS-friendly resume.', to: '/app/enhancement' },
  { icon: MessageSquareText, title: '5 · Practise', text: 'Answer resume-specific questions and get content-based feedback.', to: '/app/interview' },
]

export default function Help() {
  const [open, setOpen] = useState(0)
  return (
    <div className="space-y-6">
      <PageHeader eyebrow="Support" title="Help & Support"
        description="Answers to common questions about scores, privacy and the five analysis modules." />

      <div className="grid gap-5 lg:grid-cols-[1.3fr_1fr]">
        <Card>
          <SectionTitle title="Frequently asked questions" />
          <div className="divide-y divide-slate-100">
            {FAQS.map((item, i) => (
              <div key={item.q}>
                <button onClick={() => setOpen(open === i ? -1 : i)}
                  className="flex w-full items-center justify-between gap-3 py-4 text-left">
                  <span className="text-sm font-bold text-ink">{item.q}</span>
                  <ChevronDown size={16} className={`shrink-0 text-slate-400 transition ${open === i ? 'rotate-180' : ''}`} />
                </button>
                {open === i && <p className="animate-fadeUp pb-4 pr-6 text-xs leading-relaxed text-slate-500">{item.a}</p>}
              </div>
            ))}
          </div>
        </Card>

        <div className="space-y-5">
          <Card className="gradient-bg border-0 text-white">
            <div className="flex items-center gap-2 text-sm font-bold"><CircleHelp size={18} /> Five-step workflow</div>
            <p className="mt-2 text-xs text-white/80">Each module builds on your real resume and target job data.</p>
            <div className="mt-4 space-y-2">
              {WORKFLOW.map(({ icon: Icon, title, text, to }) => (
                <Link key={title} to={to} className="flex items-start gap-3 rounded-xl bg-white/12 p-3 backdrop-blur transition hover:bg-white/22">
                  <Icon size={16} className="mt-0.5 shrink-0" />
                  <span><span className="block text-xs font-bold">{title}</span><span className="mt-0.5 block text-[11px] leading-relaxed text-white/75">{text}</span></span>
                </Link>
              ))}
            </div>
          </Card>

          <Card>
            <SectionTitle title="Technical reference" />
            <div className="space-y-3 text-xs">
              <a href="/docs" target="_blank" rel="noopener noreferrer" className="flex items-center gap-3 rounded-xl border border-slate-100 p-3 font-semibold text-ink transition hover:border-primary-200 hover:bg-primary-50">
                <BookOpenText size={17} className="text-primary-500" /> Interactive API documentation
              </a>
              <div className="flex items-start gap-3 rounded-xl border border-slate-100 p-3">
                <ShieldCheck size={17} className="mt-0.5 shrink-0 text-emerald-500" />
                <div><p className="font-semibold text-ink">Security</p><p className="mt-1 text-[11px] leading-relaxed text-slate-500">Argon2 password hashing, rotating JWT refresh tokens, rate limits, ownership checks on every resource and validated file uploads.</p></div>
              </div>
              <div className="flex items-start gap-3 rounded-xl border border-amber-100 bg-amber-50 p-3">
                <AlertCircle size={17} className="mt-0.5 shrink-0 text-amber-600" />
                <div><p className="font-semibold text-amber-800">Score disclaimer</p><p className="mt-1 text-[11px] leading-relaxed text-amber-800/80">ATS scores are estimates. No automated tool can guarantee employer-specific results.</p></div>
              </div>
              <div className="flex items-start gap-3 rounded-xl border border-slate-100 p-3">
                <Info size={17} className="mt-0.5 shrink-0 text-primary-500" />
                <div><p className="font-semibold text-ink">Local development</p><p className="mt-1 text-[11px] leading-relaxed text-slate-500">Demo account: <code className="rounded bg-slate-100 px-1">demo@career.ai</code> / <code className="rounded bg-slate-100 px-1">Demo1234</code>. Change this password after first sign-in.</p></div>
              </div>
            </div>
          </Card>
        </div>
      </div>
    </div>
  )
}
