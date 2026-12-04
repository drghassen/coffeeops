import { useEffect } from 'react'
import { useQuery } from '@tanstack/react-query'
import {
  Activity,
  TriangleAlert,
  Server,
  Network,
  RefreshCw,
} from 'lucide-react'
import { ApiError, getSummary, scopeSchema } from '../../lib/api'
import type { Scope, Summary } from '../../lib/api'

type Props = {
  token: string
  initialSummary: Summary
  scope: Scope
  onScopeChange: (scope: Scope) => void
  onLogout: () => void
}

export default function Dashboard({
  token,
  initialSummary,
  scope,
  onScopeChange,
  onLogout,
}: Props) {
  const query = useQuery({
    queryKey: ['summary', scope],
    queryFn: ({ signal }) => getSummary(token, scope, signal),
    initialData: scope === initialSummary.scope
      ? initialSummary
      : undefined,
    initialDataUpdatedAt: 0,
  })

  const unauthorized =
    query.error instanceof ApiError && query.error.status === 401

  useEffect(() => {
    if (unauthorized) onLogout()
  }, [unauthorized, onLogout])

  if (!query.data) {
    return (
      <div className="space-y-4 rounded-xl border border-coffeeops-border p-8">
        <p role={query.isError ? 'alert' : 'status'}>
          {query.isError ? 'Unable to load dashboard.' : 'Loading dashboard...'}
        </p>
        <button
          onClick={() => void query.refetch()}
          className="rounded-lg border border-coffeeops-border px-4 py-2 text-sm"
        >
          Retry
        </button>
        <button
          onClick={() => onScopeChange('real')}
          className="ml-3 text-sm text-coffeeops-muted"
        >
          Real events
        </button>
      </div>
    )
  }

  const summary = query.data
  const pending = query.isFetching
  const error = query.isError
    ? 'Refresh failed. Previously loaded data is displayed.'
    : ''

  function refresh(nextScope: Scope) {
    if (nextScope === scope) {
      void query.refetch()
    } else {
      onScopeChange(nextScope)
    }
  }

  const metrics = [
    {
      label: 'Unique error events',
      value: summary.unique_events,
      Icon: Activity,
      color: 'text-red-400',
    },
    {
      label: 'Total incidents',
      value: summary.total_incidents,
      Icon: TriangleAlert,
      color: 'text-orange-400',
    },
    {
      label: 'Affected services',
      value: summary.affected_services,
      Icon: Server,
      color: 'text-blue-400',
    },
    {
      label: 'Multi-service incidents',
      value: summary.multiservice_incidents,
      Icon: Network,
      color: 'text-violet-400',
    },
  ]

  const severity = [
    {
      label: 'Critical',
      value: summary.critical_incidents,
      color: 'bg-red-500',
    },
    {
      label: 'High',
      value: summary.high_incidents,
      color: 'bg-orange-500',
    },
    {
      label: 'Medium',
      value: summary.medium_incidents,
      color: 'bg-yellow-500',
    },
    {
      label: 'Low',
      value: summary.low_incidents,
      color: 'bg-green-500',
    },
  ]

  return (
    <section className="space-y-7">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h2 className="text-3xl font-bold tracking-tight">
            Operations Overview
          </h2>

          <p className="mt-2 text-sm text-coffeeops-muted">
            Historical incident intelligence
          </p>
        </div>

        <div className="flex gap-3">
          <select
            aria-label="Event scope"
            value={summary.scope}
            disabled={pending}
            onChange={(event) =>
              void refresh(scopeSchema.parse(event.target.value))
            }
            className="rounded-lg border border-coffeeops-border bg-coffeeops-surface px-3 py-2 text-sm"
          >
            <option value="real">Real events</option>
            <option value="synthetic">Synthetic events</option>
            <option value="all">All events</option>
          </select>

          <button
            disabled={pending}
            onClick={() => void refresh(summary.scope)}
            className="flex items-center gap-2 rounded-lg border border-coffeeops-border px-4 py-2 text-sm disabled:opacity-50"
          >
            <RefreshCw
              size={16}
              className={pending ? 'animate-spin' : ''}
            />
            Refresh
          </button>
        </div>
      </div>

      {summary.scope !== 'real' && (
        <div className="rounded-lg border border-amber-500/30 bg-amber-500/10 p-3 text-sm text-amber-300">
          This view includes synthetic test events.
        </div>
      )}

      {error && (
        <p role="alert" className="rounded-lg border border-red-500/30 p-3 text-sm text-red-400">
          {error}
        </p>
      )}

      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        {metrics.map(({ label, value, Icon, color }) => (
          <article
            key={label}
            className="rounded-xl border border-coffeeops-border bg-coffeeops-surface p-5"
          >
            <div className="flex items-center justify-between gap-2">
              <p className="text-sm text-coffeeops-muted">
                {label}
              </p>
              <Icon size={20} className={color} />
            </div>

            <p className={`mt-4 text-4xl font-bold ${color}`}>
              {value}
            </p>
          </article>
        ))}
      </div>

      <div className="grid gap-5 xl:grid-cols-2">
        <article className="rounded-xl border border-coffeeops-border bg-coffeeops-surface p-6">
          <h3 className="font-semibold">Severity Distribution</h3>

          <div className="mt-6 space-y-5">
            {severity.map(({ label, value, color }) => (
              <div key={label}>
                <div className="mb-2 flex justify-between text-sm">
                  <span>{label}</span>
                  <span>{value}</span>
                </div>

                <div className="h-2 overflow-hidden rounded-full bg-coffeeops-border">
                  <div
                    className={`h-full rounded-full ${color}`}
                    style={{
                      width: `${summary.total_incidents
                        ? value / summary.total_incidents * 100
                        : 0}%`,
                    }}
                  />
                </div>
              </div>
            ))}
          </div>
        </article>

        <article className="rounded-xl border border-coffeeops-border bg-coffeeops-surface p-6">
          <h3 className="font-semibold">Incident Lifecycle</h3>

          <div className="mt-6 space-y-4">
            {[
              { label: 'Open', value: summary.open_incidents, color: 'text-red-400' },
              { label: 'Acknowledged', value: summary.acknowledged_incidents, color: 'text-amber-400' },
              { label: 'Resolved', value: summary.resolved_incidents, color: 'text-emerald-400' },
            ].map(({ label, value, color }) => (
              <div
                key={label}
                className="flex items-center justify-between rounded-lg border border-coffeeops-border p-4"
              >
                <span className="text-sm">{label}</span>
                <span className={`text-xl font-bold ${color}`}>
                  {value}
                </span>
              </div>
            ))}
          </div>
        </article>
      </div>

      {summary.total_incidents === 0 && (
        <p className="rounded-xl border border-coffeeops-border p-6 text-center text-sm text-coffeeops-muted">
          No persisted incidents in the selected scope.
        </p>
      )}
    </section>
  )
}
