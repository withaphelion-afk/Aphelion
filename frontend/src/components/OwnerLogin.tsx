import { useState, type FormEvent } from 'react'
import { useQuery, useQueryClient } from '@tanstack/react-query'
import { getOwnerLoginEnabled, signInAsOwner } from '../api/auth'

/** Owner email + password form. Rendered only when the server has OWNER_EMAIL and
 *  OWNER_PASSWORD_HASH set; otherwise it renders nothing. */
export default function OwnerLogin() {
  const queryClient = useQueryClient()
  const { data: enabled } = useQuery({
    queryKey: ['owner-login', 'enabled'],
    queryFn: getOwnerLoginEnabled,
    staleTime: 60_000,
  })
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)

  if (!enabled) return null

  const submit = async (e: FormEvent) => {
    e.preventDefault()
    setError(null)
    setBusy(true)
    try {
      await signInAsOwner(email, password)
      await queryClient.invalidateQueries({ queryKey: ['me'] })
    } catch (err) {
      setError((err as Error).message)
      setBusy(false)
    }
  }

  const field =
    'w-full rounded-lg border border-line bg-ink-900 px-4 py-3 text-[16px] text-mist-50 placeholder:text-mist-500 focus:border-violet-500 focus:outline-none'
  return (
    <form onSubmit={submit} className="surface mt-8 flex w-full max-w-[420px] flex-col gap-3 p-6" aria-label="Owner sign in">
      <h2 className="font-display text-[22px] font-light text-mist-50">Owner sign in</h2>
      <input className={field} type="email" autoComplete="username" placeholder="Email" value={email}
        onChange={(e) => setEmail(e.target.value)} required />
      <input className={field} type="password" autoComplete="current-password" placeholder="Password" value={password}
        onChange={(e) => setPassword(e.target.value)} required />
      <button type="submit" disabled={busy}
        className="rounded-lg bg-mist-50 px-4 py-3 text-[16px] font-medium text-ink-950 disabled:opacity-60">
        {busy ? 'Signing in…' : 'Sign in'}
      </button>
      {error && <p role="alert" className="text-[14px] text-red-400">{error}</p>}
    </form>
  )
}
