import type { ReactNode } from 'react'
import {
  Coffee,
  LayoutDashboard,
  TriangleAlert,
  Terminal,
  LogOut,
  ExternalLink,
} from 'lucide-react'

export type Page = 'overview' | 'incidents' | 'logs'

type Props = {
  children: ReactNode
  page: Page
  onNavigate: (page: Page) => void
  onLogout: () => void
}

export default function AppLayout({
  children,
  page,
  onNavigate,
  onLogout,
}: Props) {
  const navigation = [
    { id: 'overview' as const, label: 'Overview', Icon: LayoutDashboard },
    { id: 'incidents' as const, label: 'Incidents', Icon: TriangleAlert },
    { id: 'logs' as const, label: 'Log Explorer', Icon: Terminal },
  ]

  return (
    <div className="min-h-screen bg-coffeeops-canvas lg:flex">
      <aside className="border-b border-coffeeops-border bg-coffeeops-surface p-5 lg:sticky lg:top-0 lg:h-screen lg:w-60 lg:shrink-0 lg:border-b-0 lg:border-r">
        <div className="flex items-center gap-3">
          <div className="rounded-xl bg-coffeeops-brand p-2.5 text-coffeeops-canvas">
            <Coffee size={22} />
          </div>
          <div>
            <h1 className="font-bold">CoffeeOps</h1>
            <p className="text-xs text-coffeeops-muted">
              Operations Console
            </p>
          </div>
        </div>

        <nav aria-label="Main navigation" className="mt-8 space-y-2">
          <p className="mb-3 text-xs font-semibold tracking-wider text-coffeeops-muted">
            WORKSPACE
          </p>

          {navigation.map(({ id, label, Icon }) => (
            <button
              key={id}
              aria-current={page === id ? 'page' : undefined}
              onClick={() => onNavigate(id)}
              className={`flex w-full items-center gap-3 rounded-lg p-3 text-sm ${
                page === id
                  ? 'bg-amber-500/10 text-coffeeops-brand'
                  : 'text-coffeeops-muted hover:bg-white/5 hover:text-white'
              }`}
            >
              <Icon size={18} />
              {label}
            </button>
          ))}



          <a
            href="http://127.0.0.1:3000"
            target="_blank"
            rel="noopener noreferrer"
            className="flex items-center gap-3 rounded-lg p-3 text-sm text-coffeeops-muted hover:text-white"
          >
            <ExternalLink size={18} />
            Grafana
          </a>
        </nav>
      </aside>

      <div className="min-w-0 flex-1">
        <header className="flex items-center justify-between gap-3 border-b border-coffeeops-border px-6 py-4">
          <div>
            <p className="text-sm font-semibold">Operations workspace</p>
            <p className="text-xs text-coffeeops-muted">
              Incident intelligence
            </p>
          </div>

          <button
            onClick={onLogout}
            className="flex items-center gap-2 rounded-lg border border-coffeeops-border px-3 py-2 text-sm hover:bg-coffeeops-surface"
          >
            <LogOut size={16} />
            Sign out
          </button>
        </header>

        <main className="mx-auto max-w-[1600px] p-5 lg:p-8">
          {children}
        </main>
      </div>
    </div>
  )
}
