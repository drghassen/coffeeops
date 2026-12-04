import { useState } from 'react'
import type { FormEvent } from 'react'
import { Coffee, LockKeyhole, ShieldCheck } from 'lucide-react'
import { getSummary } from '../../lib/api'
import type { Summary } from '../../lib/api'

type Props = {
  onLogin: (token: string, summary: Summary) => void
}

export default function Login({ onLogin }: Props) {
  const [token, setToken] = useState('')
  const [pending, setPending] = useState(false)
  const [error, setError] = useState('')

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setPending(true)
    setError('')

    try {
      const credential = token.trim()
      const summary = await getSummary(credential)

      setToken('')
      onLogin(credential, summary)
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : 'Unable to connect to CoffeeOps',
      )
    } finally {
      setPending(false)
    }
  }

  return (
    <main className="flex min-h-screen items-center justify-center p-6">
      <section className="w-full max-w-md rounded-2xl border border-coffeeops-border bg-coffeeops-surface p-8 shadow-2xl">
        <div className="mb-6 flex h-14 w-14 items-center justify-center rounded-xl bg-coffeeops-brand text-coffeeops-canvas">
          <Coffee size={28} />
        </div>

        <h1 className="text-3xl font-bold">CoffeeOps</h1>

        <p className="mt-2 text-sm text-coffeeops-muted">
          Incident Intelligence Platform
        </p>

        <form onSubmit={submit} className="mt-8 space-y-5">
          <div>
            <label
              htmlFor="operator-token"
              className="mb-2 block text-sm font-medium"
            >
              Operator token
            </label>

            <input
              id="operator-token"
              type="password"
              value={token}
              onChange={(event) => setToken(event.target.value)}
              required
              autoComplete="off"
              spellCheck={false}
              className="w-full rounded-lg border border-coffeeops-border bg-coffeeops-canvas px-4 py-3 text-sm"
              placeholder="Enter your operator token"
            />
          </div>

          {error && (
            <p role="alert" className="text-sm text-red-400">
              {error}
            </p>
          )}

          <button
            type="submit"
            disabled={pending || !token.trim()}
            className="flex w-full items-center justify-center gap-2 rounded-lg bg-coffeeops-brand px-4 py-3 font-semibold text-coffeeops-canvas disabled:opacity-50"
          >
            <LockKeyhole size={16} />
            {pending ? 'Authenticating...' : 'Access console'}
          </button>
        </form>

        <div className="mt-8 flex items-center gap-2 border-t border-coffeeops-border pt-5 text-xs text-coffeeops-muted">
          <ShieldCheck size={16} />
          Restricted operator access
        </div>
      </section>
    </main>
  )
}
