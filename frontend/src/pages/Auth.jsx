import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { ArrowLeft, ArrowRight, Eye, EyeOff, KeyRound, Mail, ShieldCheck, Sparkles, UserRound } from 'lucide-react'
import { useAuth } from '../context/AuthContext'
import { useToast } from '../context/ToastContext'
import api, { getErrorMessage } from '../lib/api'

function AuthShell({ title, subtitle, children, footer }) {
  return (
    <div className="grid min-h-screen bg-canvas lg:grid-cols-2">
      <div className="flex flex-col justify-center px-5 py-10 sm:px-12 lg:px-20">
        <div className="mx-auto w-full max-w-md">
          <Link to="/" className="mb-10 inline-flex items-center gap-2.5">
            <span className="flex h-10 w-10 items-center justify-center rounded-2xl gradient-bg text-white shadow-glow"><Sparkles size={19} /></span>
            <span className="text-lg font-extrabold text-ink">Career<span className="text-primary-500">AI</span></span>
          </Link>
          <h1 className="text-3xl font-extrabold tracking-tight text-ink">{title}</h1>
          <p className="mt-2 text-sm text-slate-500">{subtitle}</p>
          <div className="mt-8">{children}</div>
          <div className="mt-6 text-center text-xs text-slate-500">{footer}</div>
        </div>
      </div>
      <div className="relative hidden overflow-hidden gradient-bg lg:flex lg:flex-col lg:justify-center lg:px-16 xl:px-24">
        <div className="absolute -right-24 -top-24 h-96 w-96 rounded-full bg-white/10 blur-2xl" />
        <div className="absolute -bottom-32 -left-20 h-96 w-96 rounded-full bg-white/10 blur-2xl" />
        <div className="relative max-w-md text-white">
          <div className="flex h-14 w-14 items-center justify-center rounded-2xl bg-white/20 backdrop-blur"><ShieldCheck size={28} /></div>
          <h2 className="mt-7 text-4xl font-extrabold leading-tight">Your career, backed by real data.</h2>
          <p className="mt-4 text-sm leading-relaxed text-white/80">Upload a resume, analyze any job description and receive specific, actionable guidance built from your own profile.</p>
          <ul className="mt-8 space-y-3 text-sm font-medium">
            {['Data-driven ATS compatibility scores', 'Personalized skill-gap roadmaps', 'ATS-safe resume rewriting'].map((item) => (
              <li key={item} className="flex items-center gap-3"><span className="flex h-6 w-6 items-center justify-center rounded-full bg-white/20 text-xs">✓</span>{item}</li>
            ))}
          </ul>
        </div>
      </div>
    </div>
  )
}

function Field({ icon: Icon, label, ...props }) {
  return (
    <div>
      <label className="label">{label}</label>
      <div className="relative">
        <Icon size={16} className="absolute left-3.5 top-1/2 -translate-y-1/2 text-slate-400" />
        <input className="input !pl-10" {...props} />
      </div>
    </div>
  )
}

export function Login() {
  const [form, setForm] = useState({ email: '', password: '' })
  const [show, setShow] = useState(false)
  const [busy, setBusy] = useState(false)
  const { login } = useAuth()
  const toast = useToast()
  const navigate = useNavigate()

  const submit = async (e) => {
    e.preventDefault()
    setBusy(true)
    try {
      const user = await login(form.email, form.password)
      toast(`Welcome back, ${user.full_name.split(' ')[0]}!`)
      navigate('/app/dashboard')
    } catch (err) {
      toast(getErrorMessage(err), 'error')
    } finally {
      setBusy(false)
    }
  }

  return (
    <AuthShell title="Welcome back" subtitle="Sign in to continue to your career workspace."
      footer={<>New to CareerAI? <Link to="/register" className="font-bold text-primary-600 hover:underline">Create an account</Link></>}>
      <form onSubmit={submit} className="space-y-4">
        <Field icon={Mail} label="Email address" type="email" required autoComplete="email" placeholder="you@example.com"
          value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} />
        <div>
          <label className="label">Password</label>
          <div className="relative">
            <KeyRound size={16} className="absolute left-3.5 top-1/2 -translate-y-1/2 text-slate-400" />
            <input className="input !pl-10 !pr-11" type={show ? 'text' : 'password'} required autoComplete="current-password" placeholder="Your password"
              value={form.password} onChange={(e) => setForm({ ...form, password: e.target.value })} />
            <button type="button" onClick={() => setShow(!show)} className="absolute right-3 top-1/2 -translate-y-1/2 text-slate-400 hover:text-primary-500" aria-label="Toggle password visibility">
              {show ? <EyeOff size={17} /> : <Eye size={17} />}
            </button>
          </div>
          <div className="mt-2 text-right"><Link to="/forgot-password" className="text-xs font-semibold text-primary-600 hover:underline">Forgot password?</Link></div>
        </div>
        <button className="btn-primary w-full py-3" disabled={busy}>{busy ? 'Signing in…' : <>Sign in <ArrowRight size={16} /></>}</button>
      </form>
      <div className="mt-5 rounded-xl bg-primary-50 p-3 text-[11px] leading-relaxed text-primary-800">
        <strong>Demo account:</strong> demo@career.ai / Demo1234
      </div>
    </AuthShell>
  )
}

export function Register() {
  const [form, setForm] = useState({ full_name: '', email: '', password: '' })
  const [busy, setBusy] = useState(false)
  const { register } = useAuth()
  const toast = useToast()
  const navigate = useNavigate()

  const submit = async (e) => {
    e.preventDefault()
    setBusy(true)
    try {
      const user = await register(form.full_name, form.email, form.password)
      toast(`Account created. Welcome, ${user.full_name.split(' ')[0]}!`)
      navigate('/app/dashboard')
    } catch (err) {
      toast(getErrorMessage(err), 'error')
    } finally {
      setBusy(false)
    }
  }
  return (
    <AuthShell title="Create your account" subtitle="Start analyzing resumes in under a minute."
      footer={<>Already have an account? <Link to="/login" className="font-bold text-primary-600 hover:underline">Sign in</Link></>}>
      <form onSubmit={submit} className="space-y-4">
        <Field icon={UserRound} label="Full name" required autoComplete="name" placeholder="Your full name"
          value={form.full_name} onChange={(e) => setForm({ ...form, full_name: e.target.value })} />
        <Field icon={Mail} label="Email address" type="email" required autoComplete="email" placeholder="you@example.com"
          value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} />
        <Field icon={KeyRound} label="Password" type="password" required minLength={8} autoComplete="new-password" placeholder="At least 8 characters with a number"
          value={form.password} onChange={(e) => setForm({ ...form, password: e.target.value })} />
        <button className="btn-primary w-full py-3" disabled={busy}>{busy ? 'Creating account…' : <>Create account <ArrowRight size={16} /></>}</button>
      </form>
      <p className="mt-4 text-center text-[11px] leading-relaxed text-slate-400">By creating an account you agree to use this service responsibly. Your passwords are hashed with Argon2.</p>
    </AuthShell>
  )
}

export function ForgotPassword() {
  const [email, setEmail] = useState('')
  const [devToken, setDevToken] = useState('')
  const [newPassword, setNewPassword] = useState('')
  const [sent, setSent] = useState(false)
  const [done, setDone] = useState(false)
  const [busy, setBusy] = useState(false)
  const toast = useToast()

  const requestReset = async (e) => {
    e.preventDefault()
    setBusy(true)
    try {
      const res = await api.post('/auth/forgot-password', { email })
      const token = res.headers['x-dev-reset-token']
      if (token) setDevToken(token)
      setSent(true)
      toast('If this email is registered, a reset link has been sent.')
    } catch (err) { toast(getErrorMessage(err), 'error') } finally { setBusy(false) }
  }
  const reset = async (e) => {
    e.preventDefault()
    setBusy(true)
    try {
      await api.post('/auth/reset-password', { token: devToken, new_password: newPassword })
      setDone(true)
      toast('Password reset successfully. You can now sign in.')
    } catch (err) { toast(getErrorMessage(err), 'error') } finally { setBusy(false) }
  }

  return (
    <AuthShell title={done ? 'Password updated' : 'Reset your password'} subtitle={done ? 'You can now sign in with your new password.' : 'We will help you regain access to your account.'}
      footer={<Link to="/login" className="inline-flex items-center gap-1 font-bold text-primary-600 hover:underline"><ArrowLeft size={14} /> Back to sign in</Link>}>
      {!sent ? (
        <form onSubmit={requestReset} className="space-y-4">
          <Field icon={Mail} label="Email address" type="email" required value={email} placeholder="you@example.com"
            onChange={(e) => setEmail(e.target.value)} />
          <button className="btn-primary w-full py-3" disabled={busy}>{busy ? 'Sending…' : 'Send reset link'}</button>
        </form>
      ) : !done ? (
        <form onSubmit={reset} className="space-y-4">
          <div className="rounded-xl bg-primary-50 p-3 text-xs leading-relaxed text-primary-800">
            In local development mode the reset token is shown below instead of being emailed.
            <code className="mt-2 block break-all rounded-lg bg-white p-2 text-[10px] text-ink">{devToken || 'No token returned (check the email your deployment sends).'}</code>
          </div>
          <Field icon={KeyRound} label="New password" type="password" required minLength={8} value={newPassword}
            placeholder="At least 8 characters with a number" onChange={(e) => setNewPassword(e.target.value)} />
          <button className="btn-primary w-full py-3" disabled={busy || !devToken}>{busy ? 'Resetting…' : 'Set new password'}</button>
        </form>
      ) : <Link to="/login" className="btn-primary w-full py-3">Go to sign in</Link>}
    </AuthShell>
  )
}
