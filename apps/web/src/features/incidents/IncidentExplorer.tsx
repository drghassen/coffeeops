import { useEffect, useState } from 'react'
import {
  useMutation,
  useQuery,
  useQueryClient,
} from '@tanstack/react-query'
import {
  RefreshCw,
  Search,
  TriangleAlert,
} from 'lucide-react'
import {
  ApiError,
  getIncident,
  getIncidents,
  scopeSchema,
  severitySchema,
  updateIncidentStatus,
} from '../../lib/api'
import type {
  Scope,
  IncidentStatus,
} from '../../lib/api'
import IncidentDetails from './IncidentDetails'

type Props = {
  token: string
  scope: Scope
  onScopeChange: (scope: Scope) => void
  onLogout: () => void
}

const severityColors = {
  CRITICAL: 'text-red-400',
  HIGH: 'text-orange-400',
  MEDIUM: 'text-yellow-400',
  LOW: 'text-emerald-400',
}

export default function IncidentExplorer({
  token,
  scope,
  onScopeChange,
  onLogout,
}: Props) {
  const queryClient = useQueryClient()

  const [search, setSearch] = useState('')
  const [severity, setSeverity] = useState('ALL')
  const [selectedId, setSelectedId] = useState('')

  const incidents = useQuery({
    queryKey: ['incidents'],
    queryFn: ({ signal }) => getIncidents(token, signal),
  })

  const filtered = (incidents.data ?? []).filter((incident) => {
    const snapshot = incident.snapshot

    if (scope === 'real' && snapshot.synthetic) return false
    if (scope === 'synthetic' && !snapshot.synthetic) return false

    if (severity !== 'ALL' && snapshot.severity !== severity) {
      return false
    }

    const searchable = [
      incident.incident_id,
      incident.status,
      snapshot.diagnostic.title,
      snapshot.diagnostic.rule_id,
      snapshot.environment,
      snapshot.request_id ?? '',
      ...snapshot.services,
      ...snapshot.events.map((event) => event.error_code),
    ].join(' ').toLowerCase()

    return searchable.includes(search.trim().toLowerCase())
  })

  const activeId =
    filtered.find((item) => item.incident_id === selectedId)?.incident_id
    ?? filtered[0]?.incident_id
    ?? ''

  const detail = useQuery({
    queryKey: ['incident', activeId],
    queryFn: ({ signal }) => getIncident(token, activeId, signal),
    enabled: Boolean(activeId),
  })

  const mutation = useMutation({
    mutationFn: (
      variables: { id: string; status: IncidentStatus },
    ) => updateIncidentStatus(token, variables.id, variables.status),

    onSuccess: async (updated) => {
      queryClient.setQueryData(
        ['incident', updated.incident_id],
        updated,
      )

      await Promise.all([
        queryClient.invalidateQueries({ queryKey: ['incidents'] }),
        queryClient.invalidateQueries({ queryKey: ['summary'] }),
      ])
    },
  })

  const unauthorized = [
    incidents.error,
    detail.error,
    mutation.error,
  ].some((error) => error instanceof ApiError && error.status === 401)

  useEffect(() => {
    if (unauthorized) onLogout()
  }, [unauthorized, onLogout])

  return (
    <section className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h2 className="text-3xl font-bold tracking-tight">
            Incident Explorer
          </h2>
          <p className="mt-2 text-sm text-coffeeops-muted">
            Investigate historical incidents and operational evidence.
          </p>
        </div>

        <button
          disabled={incidents.isFetching || mutation.isPending}
          onClick={() => {
            void incidents.refetch()
            if (activeId) void detail.refetch()
          }}
          className="flex items-center gap-2 rounded-lg border border-coffeeops-border px-4 py-2 text-sm disabled:opacity-50"
        >
          <RefreshCw
            size={16}
            className={incidents.isFetching ? 'animate-spin' : ''}
          />
          Refresh
        </button>
      </div>

      <div className="flex flex-wrap gap-3">
        <div className="flex min-w-[200px] flex-1 items-center gap-2 rounded-lg border border-coffeeops-border bg-coffeeops-surface px-3">
          <Search size={17} className="text-coffeeops-muted" />
          <input
            aria-label="Search incidents"
            value={search}
            onChange={(event) => setSearch(event.target.value)}
            placeholder="Search incidents, services, error codes..."
            className="w-full bg-transparent py-3 text-sm outline-none"
          />
        </div>

        <select
          aria-label="Event scope"
          value={scope}
          onChange={(event) =>
            onScopeChange(scopeSchema.parse(event.target.value))
          }
          className="rounded-lg border border-coffeeops-border bg-coffeeops-surface px-3 py-2 text-sm"
        >
          <option value="real">Real events</option>
          <option value="synthetic">Synthetic events</option>
          <option value="all">All events</option>
        </select>

        <select
          aria-label="Severity filter"
          value={severity}
          onChange={(event) => setSeverity(event.target.value)}
          className="rounded-lg border border-coffeeops-border bg-coffeeops-surface px-3 py-2 text-sm"
        >
          <option value="ALL">All severities</option>
          {severitySchema.options.map((item) => (
            <option key={item}>{item}</option>
          ))}
        </select>
      </div>

      {scope !== 'real' && (
        <p className="rounded-lg border border-amber-500/30 bg-amber-500/10 p-3 text-sm text-amber-300">
          This view includes synthetic test events.
        </p>
      )}

      {incidents.isError && (
        <p role="alert" className="rounded-lg border border-red-500/30 p-4 text-sm text-red-400">
          Unable to load incident history.
        </p>
      )}

      {mutation.isError && (
        <p role="alert" className="rounded-lg border border-red-500/30 p-4 text-sm text-red-400">
          Status update failed. Verify the incident status and retry.
        </p>
      )}

      <p className="text-xs text-coffeeops-muted">
        {filtered.length} matching incidents.
        Filters apply to the latest {incidents.data?.length ?? 0} loaded
        snapshots (maximum 100 across all scopes).
      </p>

      <div className="grid items-start gap-5 xl:grid-cols-[minmax(260px,0.8fr)_minmax(0,2fr)]">
        <div className="space-y-3">
          {incidents.isPending && (
            <p role="status" className="p-4 text-sm text-coffeeops-muted">
              Loading incidents...
            </p>
          )}

          {filtered.map((incident) => {
            const snapshot = incident.snapshot

            return (
              <button
                key={incident.incident_id}
                aria-pressed={activeId === incident.incident_id}
                onClick={() => {
                  mutation.reset()
                  setSelectedId(incident.incident_id)
                }}
                disabled={mutation.isPending}
                className={`w-full rounded-xl border bg-coffeeops-surface p-4 text-left transition-colors ${
                  activeId === incident.incident_id
                    ? 'border-coffeeops-brand'
                    : 'border-coffeeops-border hover:border-slate-500'
                }`}
              >
                <div className="flex items-start justify-between gap-3">
                  <TriangleAlert
                    size={19}
                    className={`shrink-0 ${severityColors[snapshot.severity]}`}
                  />

                  <span className={`text-xs font-semibold ${severityColors[snapshot.severity]}`}>
                    {snapshot.severity}
                  </span>
                </div>

                <p className="mt-3 text-sm font-semibold">
                  {snapshot.diagnostic.title}
                </p>

                <p className="mt-2 text-xs text-coffeeops-muted">
                  {snapshot.services.length} services
                  {' / '}{snapshot.event_count} events
                </p>

                <p className="mt-3 text-xs text-coffeeops-brand">
                  {incident.status}
                  {snapshot.synthetic && ' / SYNTHETIC'}
                </p>
              </button>
            )
          })}

          {!incidents.isPending && !incidents.isError && filtered.length === 0 && (
            <p className="rounded-xl border border-coffeeops-border p-6 text-sm text-coffeeops-muted">
              No matching incidents.
            </p>
          )}
        </div>

        <div className="min-w-0">
          {activeId && detail.isPending && (
            <p role="status" className="p-5 text-sm text-coffeeops-muted">
              Loading diagnostic...
            </p>
          )}

          {activeId && detail.isError && (
            <p role="alert" className="p-5 text-sm text-red-400">
              Unable to load incident details.
            </p>
          )}

          {activeId && detail.data && (
            <IncidentDetails
              incident={detail.data}
              pending={mutation.isPending}
              onStatusChange={(status) =>
                mutation.mutate({
                  id: detail.data.incident_id,
                  status,
                })
              }
            />
          )}

          {!activeId && (
            <div className="rounded-xl border border-coffeeops-border p-10 text-center text-sm text-coffeeops-muted">
              Select an incident to begin investigation.
            </div>
          )}
        </div>
      </div>
    </section>
  )
}
