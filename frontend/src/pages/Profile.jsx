import { useEffect, useRef, useState } from 'react'
import { Camera, CheckCircle2, Mail, Save, ShieldCheck, UserRound } from 'lucide-react'
import api, { getErrorMessage } from '../lib/api'
import { useAuth } from '../context/AuthContext'
import { useToast } from '../context/ToastContext'
import { Card, Loading, PageHeader, SectionTitle } from '../components/ui'

export default function Profile() {
  const { user, refreshUser } = useAuth()
  const toast = useToast()
  const [profile, setProfile] = useState(null)
  const [form, setForm] = useState({})
  const [busy, setBusy] = useState(false)
  const [loading, setLoading] = useState(true)
  const [avatarUrl, setAvatarUrl] = useState('')
  const fileRef = useRef(null)

  useEffect(() => {
    Promise.all([api.get('/users/me/profile'), api.get('/users/me')])
      .then(([p, u]) => { setProfile(p.data); setForm(p.data); refreshUser() })
      .catch((e) => toast(getErrorMessage(e), 'error'))
      .finally(() => setLoading(false))
  }, [])

  useEffect(() => {
    if (!profile?.avatar_path) { setAvatarUrl(''); return }
    let objectUrl
    api.get('/users/me/avatar', { responseType: 'blob' })
      .then((r) => { objectUrl = URL.createObjectURL(new Blob([r.data])); setAvatarUrl(objectUrl) })
      .catch(() => setAvatarUrl(''))
    return () => { if (objectUrl) URL.revokeObjectURL(objectUrl) }
  }, [profile?.avatar_path])

  const save = async (e) => {
    e.preventDefault()
    setBusy(true)
    try {
      const payload = { ...form, experience_years: form.experience_years === '' ? 0 : Number(form.experience_years) }
      const { data } = await api.put('/users/me/profile', payload)
      setProfile(data); setForm(data)
      toast('Profile updated successfully')
    } catch (err) { toast(getErrorMessage(err), 'error') } finally { setBusy(false) }
  }

  const uploadAvatar = async (e) => {
    const file = e.target.files?.[0]
    if (!file) return
    const fd = new FormData()
    fd.append('file', file)
    try {
      const { data } = await api.post('/users/me/avatar', fd, { headers: { 'Content-Type': 'multipart/form-data' } })
      setProfile(data); setForm(data)
      toast('Profile picture updated')
    } catch (err) { toast(getErrorMessage(err), 'error') }
  }

  if (loading) return <Loading label="Loading profile…" />

  const fields = [
    ['phone', 'Phone number', 'text'], ['location', 'Location', 'text'],
    ['headline', 'Professional headline', 'text'], ['desired_role', 'Desired role', 'text'],
    ['experience_years', 'Years of experience', 'number'],
    ['linkedin_url', 'LinkedIn URL', 'url'], ['github_url', 'GitHub URL', 'url'],
    ['website_url', 'Website URL', 'url'],
  ]

  return (
    <div className="space-y-6">
      <PageHeader eyebrow="Account" title="My Profile" description="Keep your details current so recommendations stay relevant." />
      <div className="grid gap-5 xl:grid-cols-3">
        <Card className="text-center xl:col-span-1">
          <div className="relative mx-auto w-fit">
            <div className="flex h-24 w-24 items-center justify-center overflow-hidden rounded-3xl gradient-bg text-2xl font-extrabold text-white shadow-glow">
              {avatarUrl ? <img src={avatarUrl} alt="Profile" className="h-full w-full object-cover" />
                : (user?.full_name || 'U').split(' ').map((x) => x[0]).slice(0, 2).join('').toUpperCase()}
            </div>
            <button onClick={() => fileRef.current?.click()} className="absolute -bottom-2 -right-2 rounded-xl bg-white p-2 text-primary-600 shadow-soft ring-1 ring-slate-100 hover:bg-primary-50" aria-label="Upload photo"><Camera size={16} /></button>
            <input ref={fileRef} type="file" accept="image/png,image/jpeg,image/webp" hidden onChange={uploadAvatar} />
          </div>
          <h2 className="mt-5 text-lg font-extrabold text-ink">{user?.full_name}</h2>
          <p className="text-xs text-slate-500">{profile?.headline || profile?.desired_role || 'Complete your profile'}</p>
          <div className="mt-4 space-y-2 text-left">
            <div className="flex items-center gap-2 rounded-xl bg-slate-50 px-3 py-2.5 text-xs text-slate-600"><Mail size={15} className="text-primary-500" /><span className="truncate">{user?.email}</span></div>
            <div className="flex items-center gap-2 rounded-xl bg-emerald-50 px-3 py-2.5 text-xs font-semibold text-emerald-700"><ShieldCheck size={15} /> Argon2 password protection active</div>
            <div className="flex items-center gap-2 rounded-xl bg-primary-50 px-3 py-2.5 text-xs font-semibold text-primary-700"><CheckCircle2 size={15} /> Member since {new Date(user?.created_at).toLocaleDateString()}</div>
          </div>
        </Card>

        <Card className="xl:col-span-2">
          <SectionTitle title="Personal information" subtitle="Only you can view and edit these details" />
          <form onSubmit={save} className="space-y-4">
            <div>
              <label className="label">Professional summary</label>
              <textarea className="input min-h-[110px] resize-y" value={form.summary || ''} maxLength={6000}
                onChange={(e) => setForm({ ...form, summary: e.target.value })}
                placeholder="A short summary of your background and goals" />
            </div>
            <div className="grid gap-4 sm:grid-cols-2">
              {fields.map(([key, label, type]) => (
                <div key={key}>
                  <label className="label">{label}</label>
                  <input className="input" type={type} step={type === 'number' ? '0.5' : undefined}
                    value={form[key] ?? ''} onChange={(e) => setForm({ ...form, [key]: e.target.value })}
                    placeholder={label} />
                </div>
              ))}
            </div>
            <div className="flex justify-end border-t border-slate-100 pt-4">
              <button className="btn-primary" disabled={busy}><Save size={16} /> {busy ? 'Saving…' : 'Save changes'}</button>
            </div>
          </form>
        </Card>
      </div>
    </div>
  )
}
