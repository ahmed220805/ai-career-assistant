import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import {
  AlertTriangle, CheckCircle2, Database, KeyRound, LogOut, Mail, Save,
  ShieldCheck, Sparkles, Trash2, UserRound,
} from 'lucide-react'
import api, { getErrorMessage } from '../lib/api'
import { useAuth } from '../context/AuthContext'
import { useToast } from '../context/ToastContext'
import { Badge, Card, Loading, PageHeader, SectionTitle } from '../components/ui'

export default function Settings() {
  const { user, refreshUser, logout } = useAuth()
  const toast = useToast()
  const navigate = useNavigate()
  const [config, setConfig] = useState(null)
  const [account, setAccount] = useState({ full_name: user?.full_name || '', email: user?.email || '' })
  const [passwords, setPasswords] = useState({ current_password: '', new_password: '' })
  const [busy, setBusy] = useState('')
  const [confirmDelete, setConfirmDelete] = useState('')

  useEffect(() => {
    api.get('/system/config').then((r) => setConfig(r.data)).catch((e) => toast(getErrorMessage(e), 'error'))
  }, [])

  const saveAccount = async (e) => {
    e.preventDefault(); setBusy('account')
    try {
      await api.put('/users/me', account)
      await refreshUser()
      toast('Account details updated')
    } catch (err) { toast(getErrorMessage(err), 'error') } finally { setBusy('') }
  }

  const changePassword = async (e) => {
    e.preventDefault(); setBusy('password')
    try {
      await api.post('/users/me/password', passwords)
      setPasswords({ current_password: '', new_password: '' })
      toast('Password changed. Other sessions were signed out.')
    } catch (err) { toast(getErrorMessage(err), 'error') } finally { setBusy('') }
  }

  const deleteAccount = async () => {
    if (confirmDelete !== 'DELETE') { toast('Type DELETE to confirm', 'error'); return }
    setBusy('delete')
    try {
      await api.delete('/users/me')
      await logout()
      toast('Account deleted permanently')
      navigate('/')
    } catch (err) { toast(getErrorMessage(err), 'error') } finally { setBusy(''); setConfirmDelete('') }
  }

  if (!config) return <Loading label="Loading settings…" />

  return (
    <div className="space-y-6">
      <PageHeader eyebrow="Preferences" title="Settings" description="Manage your account, security and view the current system configuration." />

      <div className="grid gap-5 lg:grid-cols-2">
        <Card>
          <SectionTitle title="Account details" subtitle="Your name and sign-in email" />
          <form onSubmit={saveAccount} className="space-y-4">
            <div><label className="label">Full name</label>
              <div className="relative"><UserRound size={16} className="absolute left-3.5 top-1/2 -translate-y-1/2 text-slate-400" />
                <input className="input !pl-10" value={account.full_name} minLength={2} maxLength={150}
                  onChange={(e) => setAccount({ ...account, full_name: e.target.value })} /></div></div>
            <div><label className="label">Email address</label>
              <div className="relative"><Mail size={16} className="absolute left-3.5 top-1/2 -translate-y-1/2 text-slate-400" />
                <input className="input !pl-10" type="email" value={account.email}
                  onChange={(e) => setAccount({ ...account, email: e.target.value })} /></div></div>
            <button className="btn-primary" disabled={busy === 'account'}><Save size={15} /> Save details</button>
          </form>
        </Card>

        <Card>
          <SectionTitle title="Change password" subtitle="All refresh tokens are revoked after a password change" />
          <form onSubmit={changePassword} className="space-y-4">
            <div><label className="label">Current password</label>
              <div className="relative"><KeyRound size={16} className="absolute left-3.5 top-1/2 -translate-y-1/2 text-slate-400" />
                <input className="input !pl-10" type="password" required value={passwords.current_password}
                  onChange={(e) => setPasswords({ ...passwords, current_password: e.target.value })} /></div></div>
            <div><label className="label">New password</label>
              <div className="relative"><KeyRound size={16} className="absolute left-3.5 top-1/2 -translate-y-1/2 text-slate-400" />
                <input className="input !pl-10" type="password" required minLength={8} value={passwords.new_password}
                  placeholder="At least 8 characters with a number"
                  onChange={(e) => setPasswords({ ...passwords, new_password: e.target.value })} /></div></div>
            <button className="btn-primary" disabled={busy === 'password'}><ShieldCheck size={15} /> Update password</button>
          </form>
        </Card>
      </div>

      <Card>
        <SectionTitle title="System configuration" subtitle="Non-sensitive runtime information" />
        <div className="grid gap-4 sm:grid-cols-3">
          <div className="rounded-2xl bg-slate-50 p-4">
            <p className="flex items-center gap-2 text-xs font-bold text-ink"><Sparkles size={15} className="text-primary-500" /> AI provider</p>
            <p className="mt-2 text-sm font-semibold capitalize text-ink">{config.ai.provider}</p>
            <p className="mt-1 text-[11px] text-slate-400">Model: {config.ai.model}</p>
            <Badge tone={config.ai.external_ai_enabled ? 'green' : 'amber'} className="mt-2">
              {config.ai.external_ai_enabled ? 'External AI active' : 'Local deterministic mode'}
            </Badge>
            <p className="mt-2 text-[11px] leading-relaxed text-slate-500">Fallback: {config.ai.fallback}.</p>
          </div>
          <div className="rounded-2xl bg-slate-50 p-4">
            <p className="flex items-center gap-2 text-xs font-bold text-ink"><Database size={15} className="text-primary-500" /> Environment</p>
            <p className="mt-2 text-sm font-semibold capitalize text-ink">{config.environment}</p>
            <p className="mt-2 text-[11px] text-slate-500">Maximum upload size: {config.uploads.max_mb} MB</p>
          </div>
          <div className="rounded-2xl bg-slate-50 p-4">
            <p className="flex items-center gap-2 text-xs font-bold text-ink"><CheckCircle2 size={15} className="text-emerald-500" /> Active modules</p>
            <div className="mt-2 flex flex-wrap gap-1.5">{config.features.map((f) => <Badge key={f} tone="violet">{f.replaceAll('_', ' ')}</Badge>)}</div>
          </div>
        </div>
      </Card>

      <Card className="border-rose-100">
        <SectionTitle title="Danger zone" subtitle="These actions cannot be undone" />
        <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <p className="flex items-center gap-2 text-sm font-bold text-rose-700"><LogOut size={16} /> Sign out of this device</p>
            <p className="mt-1 text-xs text-slate-500">Revokes the current refresh token and clears local session data.</p>
          </div>
          <button onClick={async () => { await logout(); navigate('/login') }} className="btn-outline !border-rose-200 !text-rose-600">Sign out</button>
        </div>
        <div className="my-4 border-t border-rose-100" />
        <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <p className="flex items-center gap-2 text-sm font-bold text-rose-700"><Trash2 size={16} /> Delete account and all data</p>
            <p className="mt-1 text-xs text-slate-500">Permanently removes your resumes, analyses, recommendations and interview history.</p>
          </div>
          <div className="flex gap-2">
            <input className="input !w-32" value={confirmDelete} placeholder="Type DELETE"
              onChange={(e) => setConfirmDelete(e.target.value)} />
            <button onClick={deleteAccount} disabled={busy === 'delete'} className="btn !bg-rose-600 !text-white hover:!bg-rose-700"><AlertTriangle size={15} /> Delete</button>
          </div>
        </div>
      </Card>
    </div>
  )
}
