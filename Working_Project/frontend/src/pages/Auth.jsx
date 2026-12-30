import { useState } from 'react'
import { Eye, EyeOff } from 'lucide-react'
import { api } from '../api'
import { useApp } from '../main'

export default function Auth() {
  const { signIn } = useApp()
  const [mode, setMode] = useState('register')
  const [f, set] = useState({ name: '', email: '', password: '', agree: false })
  const [err, setErr] = useState(''), [busy, setBusy] = useState(false), [show, setShow] = useState(false)
  const reg = mode === 'register', up = (k) => (e) => set({ ...f, [k]: e.target.value })
  async function go(fn) { setErr(''); setBusy(true); try { signIn(await fn()) } catch (e) { setErr(e.message); setBusy(false) } }
  function submit(e) {
    e.preventDefault()
    if (reg && !f.agree) return setErr('Please confirm that you understand how results should be used.')
    go(() => api.post(reg ? '/auth/register' : '/auth/login', f))
  }
  return (
    <div className="auth">
      <div className="auth-l">
        <div className="brand"><img src="/icon.svg" alt="" width="36" height="36" /><div><b>AI Startup</b><span>Intelligence</span></div></div>
        <form onSubmit={submit}>
          <h1>{reg ? 'Create your account' : 'Welcome back'}</h1><p className="muted center">{reg ? 'One free account for all your ideas' : 'Sign in to continue'}</p>
          {err && <p className="err" role="alert">{err}</p>}
          {reg && <label>Name<input required value={f.name} onChange={up('name')} autoComplete="name" placeholder="Your name" /></label>}
          <label>Email<input required type="email" value={f.email} onChange={up('email')} autoComplete="email" placeholder="you@example.com" /></label>
          <label>Password<span className="pw"><input required minLength={reg ? 8 : 1} type={show ? 'text' : 'password'} value={f.password} onChange={up('password')} autoComplete={reg ? 'new-password' : 'current-password'} placeholder={reg ? 'At least 8 characters' : 'Your password'} /><button type="button" onClick={() => setShow(!show)} aria-label={show ? 'Hide password' : 'Show password'}>{show ? <EyeOff size={16} /> : <Eye size={16} />}</button></span></label>
          {reg && <label className="check"><input type="checkbox" checked={f.agree} onChange={(e) => set({ ...f, agree: e.target.checked })} />I understand that results support my decisions and are not financial or legal advice.</label>}
          <button className="btn wide" disabled={busy}>{busy ? 'Please wait' : reg ? 'Create account' : 'Log in'}</button>
          <div className="or"><span>OR</span></div>
          <button type="button" className="btn ghost wide" disabled={busy} onClick={() => go(() => api.post('/auth/guest'))}>Continue as guest</button>
          <p className="center sm">{reg ? 'Already have an account?' : 'New here?'} <button type="button" className="link" onClick={() => { setMode(reg ? 'login' : 'register'); setErr('') }}>{reg ? 'Log in' : 'Create an account'}</button></p>
        </form>
      </div>
    </div>
  )
}
