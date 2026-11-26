import { Link } from 'react-router-dom'
import {
  ArrowRight, BarChart3, FileSearch, GraduationCap, MessageSquareText, ShieldCheck,
  Sparkles, UploadCloud, WandSparkles,
} from 'lucide-react'

const features = [
  { icon: UploadCloud, title: 'Smart resume parsing', text: 'Upload PDF or DOCX and extract your skills, experience, education and projects automatically.' },
  { icon: FileSearch, title: 'Real ATS scoring', text: 'Keyword, skill and semantic analysis against the actual job description — never random numbers.' },
  { icon: GraduationCap, title: 'Career roadmaps', text: 'Skill-gap analysis, role recommendations, certifications and weekly milestones built for you.' },
  { icon: WandSparkles, title: 'AI resume enhancement', text: 'Rewrite summaries and bullets into ATS-friendly content without inventing any qualifications.' },
  { icon: MessageSquareText, title: 'Interview practice', text: 'Resume-specific technical, HR and behavioral questions with guidance and answer feedback.' },
  { icon: BarChart3, title: 'Progress dashboard', text: 'Track score history, identified skills, missing skills and interview readiness in one place.' },
]

export default function Landing() {
  return (
    <div className="min-h-screen bg-canvas">
      <header className="mx-auto flex max-w-7xl items-center justify-between px-5 py-5 sm:px-8">
        <Link to="/" className="flex items-center gap-2.5">
          <span className="flex h-10 w-10 items-center justify-center rounded-2xl gradient-bg text-white shadow-glow"><Sparkles size={19} /></span>
          <span className="text-lg font-extrabold tracking-tight text-ink">Career<span className="text-primary-500">AI</span></span>
        </Link>
        <nav className="hidden items-center gap-7 text-sm font-semibold text-slate-500 md:flex">
          <a href="#features" className="hover:text-primary-600">Features</a>
          <a href="#how" className="hover:text-primary-600">How it works</a>
          <a href="#privacy" className="hover:text-primary-600">Privacy</a>
        </nav>
        <div className="flex items-center gap-2">
          <Link to="/login" className="btn-ghost hidden sm:inline-flex">Sign in</Link>
          <Link to="/register" className="btn-primary">Get started <ArrowRight size={15} /></Link>
        </div>
      </header>

      <main>
        <section className="relative mx-auto grid max-w-7xl items-center gap-12 px-5 pb-16 pt-10 sm:px-8 lg:grid-cols-2 lg:pb-24 lg:pt-16">
          <div className="animate-fadeUp">
            <span className="chip bg-primary-50 text-primary-700"><Sparkles size={13} /> AI Career Assistant & ATS Resume Analyzer</span>
            <h1 className="mt-6 text-4xl font-extrabold leading-[1.1] tracking-tight text-ink sm:text-5xl lg:text-6xl">
              Get hired with a <span className="gradient-text">smarter resume.</span>
            </h1>
            <p className="mt-5 max-w-xl text-base leading-relaxed text-slate-500">
              Analyze your resume against any job description, discover real skill gaps, generate a personalized career roadmap and practise interviews — all from one intelligent workspace.
            </p>
            <div className="mt-8 flex flex-wrap gap-3">
              <Link to="/register" className="btn-primary px-6 py-3 text-sm">Analyze my resume free <ArrowRight size={16} /></Link>
              <Link to="/login" className="btn-outline px-6 py-3 text-sm">I already have an account</Link>
            </div>
            <div className="mt-7 flex flex-wrap items-center gap-x-6 gap-y-2 text-xs font-medium text-slate-500">
              <span className="flex items-center gap-1.5"><ShieldCheck size={15} className="text-emerald-500" /> Private & secure</span>
              <span className="flex items-center gap-1.5"><FileSearch size={15} className="text-primary-500" /> Real data-driven scores</span>
              <span className="flex items-center gap-1.5"><Sparkles size={15} className="text-violetaccent" /> Optional cloud AI</span>
            </div>
          </div>

          <div className="relative animate-fadeUp">
            <div className="absolute -inset-8 -z-10 rounded-full bg-gradient-to-br from-primary-200/50 to-violet-200/40 blur-3xl" />
            <div className="overflow-hidden rounded-3xl border border-white bg-white shadow-soft">
              <div className="flex items-center gap-2 border-b border-slate-100 px-5 py-4">
                <span className="h-2.5 w-2.5 rounded-full bg-rose-300" /><span className="h-2.5 w-2.5 rounded-full bg-amber-300" /><span className="h-2.5 w-2.5 rounded-full bg-emerald-300" />
                <span className="ml-3 text-[11px] font-semibold text-slate-400">careerai / dashboard</span>
                <span className="ml-auto rounded-md bg-primary-50 px-2 py-1 text-[9px] font-bold uppercase tracking-wide text-primary-600">Illustrative preview</span>
              </div>
              <div className="grid gap-4 p-5 sm:grid-cols-[1fr_auto]">
                <div className="space-y-4">
                  <div className="grid grid-cols-3 gap-3">
                    {['Resumes', 'Analyses', 'Score'].map((label, i) => (
                      <div key={label} className="rounded-2xl bg-canvas p-3.5">
                        <p className="text-[10px] font-semibold text-slate-400">{label}</p>
                        <p className="mt-1 text-xl font-extrabold text-ink">{['3', '12', '82'][i]}</p>
                      </div>
                    ))}
                  </div>
                  <div className="rounded-2xl bg-gradient-to-br from-primary-500 to-violetaccent p-5 text-white">
                    <p className="text-xs font-semibold text-white/70">ATS Compatibility</p>
                    <p className="mt-1 text-4xl font-extrabold">82<span className="text-base">/100</span></p>
                    <div className="mt-3 h-2 overflow-hidden rounded-full bg-white/25"><div className="h-full w-[82%] rounded-full bg-white" /></div>
                    <p className="mt-3 text-[11px] text-white/75">Strong alignment with your target role</p>
                  </div>
                </div>
                <div className="flex flex-col justify-between gap-3 rounded-2xl bg-canvas p-4">
                  <div>
                    <p className="text-[11px] font-bold text-ink">Matched skills</p>
                    <div className="mt-2 flex flex-wrap gap-1.5">
                      {['Python', 'React', 'SQL', 'AWS'].map((s) => <span key={s} className="chip bg-white text-primary-700 shadow-sm">{s}</span>)}
                    </div>
                  </div>
                  <div>
                    <p className="text-[11px] font-bold text-ink">Skill gaps</p>
                    <div className="mt-2 flex flex-wrap gap-1.5">
                      {['Docker', 'TypeScript'].map((s) => <span key={s} className="chip bg-amber-50 text-amber-700">{s}</span>)}
                    </div>
                  </div>
                  <div className="rounded-xl bg-white p-3 text-[11px] font-semibold text-primary-700 shadow-sm">View full analysis →</div>
                </div>
              </div>
            </div>
          </div>
        </section>

        <section id="features" className="mx-auto max-w-7xl px-5 py-16 sm:px-8">
          <div className="text-center">
            <p className="text-xs font-bold uppercase tracking-[0.18em] text-primary-500">Everything you need</p>
            <h2 className="mt-2 text-3xl font-extrabold tracking-tight text-ink sm:text-4xl">One platform, every career move</h2>
            <p className="mx-auto mt-3 max-w-2xl text-sm text-slate-500">From the first upload to interview day, each module uses your real resume and target job data.</p>
          </div>
          <div className="mt-10 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {features.map(({ icon: Icon, title, text }) => (
              <div key={title} className="card p-6 transition duration-300 hover:-translate-y-1 hover:shadow-soft">
                <div className="flex h-11 w-11 items-center justify-center rounded-2xl bg-primary-50 text-primary-600"><Icon size={20} /></div>
                <h3 className="mt-4 text-base font-bold text-ink">{title}</h3>
                <p className="mt-2 text-sm leading-relaxed text-slate-500">{text}</p>
              </div>
            ))}
          </div>
        </section>

        <section id="how" className="mx-auto max-w-7xl px-5 py-12 sm:px-8">
          <div className="overflow-hidden rounded-3xl gradient-bg px-7 py-10 text-white sm:px-12 sm:py-14">
            <h2 className="text-3xl font-extrabold tracking-tight">Your next role starts with one upload.</h2>
            <p className="mt-3 max-w-xl text-sm text-white/80">Create a free account, upload your resume, paste a job description and get an actionable analysis in seconds.</p>
            <Link to="/register" className="mt-6 inline-flex items-center gap-2 rounded-xl bg-white px-5 py-3 text-sm font-bold text-primary-700 shadow-lg transition hover:bg-primary-50">
              Create free account <ArrowRight size={16} />
            </Link>
          </div>
        </section>

        <section id="privacy" className="mx-auto max-w-7xl px-5 pb-20 sm:px-8">
          <div className="grid gap-4 sm:grid-cols-3">
            {[
              ['Your data stays yours', 'Every resume, analysis and answer is scoped to your account and protected by JWT authorization.'],
              ['No invented credentials', 'Enhancements rewrite only content present in your resume. Missing details become prompts, not fabrications.'],
              ['Transparent scoring', 'Scores come from keyword coverage, skill matches and text similarity — with a clear disclaimer.'],
            ].map(([title, text]) => (
              <div key={title} className="rounded-2xl border border-slate-100 bg-white p-5">
                <h3 className="text-sm font-bold text-ink">{title}</h3>
                <p className="mt-2 text-xs leading-relaxed text-slate-500">{text}</p>
              </div>
            ))}
          </div>
        </section>
      </main>
      <footer className="border-t border-slate-100 bg-white py-6 text-center text-xs text-slate-400">
        © {new Date().getFullYear()} AI Career Assistant & ATS Resume Analyzer
      </footer>
    </div>
  )
}
