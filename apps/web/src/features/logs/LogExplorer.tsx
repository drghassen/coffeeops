import { useEffect, useState } from 'react'
import type { FormEvent } from 'react'
import { useMutation, useQueryClient } from '@tanstack/react-query'
import {
  Search,
  Terminal,
  ScanSearch,
  CircleAlert,
} from 'lucide-react'
import {
  ApiError,
  analyzeErrors,
  scopeSchema,
  searchLogs,
} from '../../lib/api'
import type {
  LogSearchInput,
  Scope,
  TimeRange,
} from '../../lib/api'

type Props = {
  token: string
  scope: Scope
  onScopeChange: (scope: Scope) => void
  onLogout: () => void
}

const MAX_RANGE_MS = 7 * 24 * 60 * 60 * 1000

const fieldClass =
  'w-full rounded-lg border border-coffeeops-border bg-coffeeops-canvas px-3 py-2 text-sm'

function utcInput(timestamp: number): string {
  return new Date(timestamp).toISOString().slice(0, 16)
}

function buildRange(start: string, end: string): TimeRange {
  const startMs = Date.parse(`${start}Z`)
  const endMs = Date.parse(`${end}Z`)

  if (
    !Number.isFinite(startMs) ||
    !Number.isFinite(endMs) ||
    startMs < 0 ||
    endMs <= startMs
  ) {
    throw new Error('Select a valid UTC time range.')
  }

  if (endMs - startMs > MAX_RANGE_MS) {
    throw new Error('The maximum time range is seven days.')
  }

  return {
    start_ns: (BigInt(startMs) * 1000000n).toString(),
    end_ns: (BigInt(endMs) * 1000000n).toString(),
    limit: 1000,
  }
}

function formatError(error: unknown): string {
  if (error instanceof ApiError && error.status === 409) {
    return 'Incomplete log batch. Reduce the time range or inspect invalid events.'
  }

  if (error instanceof ApiError && error.status === 503) {
    return 'A backend dependency is unavailable.'
  }

  return 'Operation failed. Verify the API connection and retry.'
}

export default function LogExplorer({
  token,
  scope,
  onScopeChange,
  onLogout,
}: Props) {
  const queryClient = useQueryClient()

  const [start, setStart] = useState(() =>
    utcInput(Date.now() - 24 * 60 * 60 * 1000),
  )

  const [end, setEnd] = useState(() =>
    utcInput(Math.ceil(Date.now() / 60000) * 60000),
  )

  const [environment, setEnvironment] = useState('')
  const [service, setService] = useState('')
  const [keyword, setKeyword] = useState('')
  const [validationError, setValidationError] = useState('')

  const search = useMutation({
    mutationFn: (input: LogSearchInput) =>
      searchLogs(token, input),
  })

  const analysis = useMutation({
    mutationFn: (input: TimeRange) =>
      analyzeErrors(token, input),

    onSuccess: async () => {
      await Promise.all([
        queryClient.invalidateQueries({
          queryKey: ['incidents'],
        }),
        queryClient.invalidateQueries({
          queryKey: ['incident'],
        }),
        queryClient.invalidateQueries({
          queryKey: ['summary'],
        }),
      ])
    },
  })

  const unauthorized = [
    search.error,
    analysis.error,
  ].some(
    (error) => error instanceof ApiError && error.status === 401,
  )

  useEffect(() => {
    if (unauthorized) onLogout()
  }, [unauthorized, onLogout])

  const busy = search.isPending || analysis.isPending

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setValidationError('')

    if (busy) return

    try {
      const range = buildRange(start, end)
      const identifier = service.trim()

      if (
        identifier &&
        !/^[a-z0-9][a-z0-9_.-]{0,127}$/.test(identifier)
      ) {
        throw new Error('Invalid service identifier.')
      }

      search.mutate({
        ...range,
        scope,
        ...(environment ? { environment } : {}),
        ...(identifier ? { service: identifier } : {}),
      })
    } catch (error) {
      setValidationError(
        error instanceof Error
          ? error.message
          : 'Invalid search criteria',
      )
    }
  }

  function runAnalysis() {
    setValidationError('')

    if (busy) return

    try {
      analysis.mutate(buildRange(start, end))
    } catch (error) {
      setValidationError(
        error instanceof Error
          ? error.message
          : 'Invalid analysis range',
      )
    }
  }

  const result = search.data

  const visibleLogs = (result?.logs ?? []).filter((log) =>
    [
      log.service,
      log.error_code,
      log.message,
      log.request_id ?? '',
      log.event,
    ].join(' ').toLowerCase().includes(
      keyword.trim().toLowerCase(),
    ),
  )

  return (
    <section className="space-y-6">
      <div>
        <h2 className="text-3xl font-bold tracking-tight">
          Historical Log Explorer
        </h2>
        <p className="mt-2 text-sm text-coffeeops-muted">
          Search historical errors directly from Loki.
        </p>
      </div>

      <form
        onSubmit={submit}
        className="space-y-5 rounded-xl border border-coffeeops-border bg-coffeeops-surface p-5"
      >
        <div className="grid gap-4 md:grid-cols-2">
          <label className="space-y-2 text-sm">
            <span>Start time (UTC)</span>
            <input
              type="datetime-local"
              required
              disabled={busy}
              value={start}
              onChange={(event) => setStart(event.target.value)}
              className={fieldClass}
            />
          </label>

          <label className="space-y-2 text-sm">
            <span>End time (UTC)</span>
            <input
              type="datetime-local"
              required
              disabled={busy}
              value={end}
              onChange={(event) => setEnd(event.target.value)}
              className={fieldClass}
            />
          </label>
        </div>

        <div className="grid gap-4 md:grid-cols-3">
          <label className="space-y-2 text-sm">
            <span>Event scope</span>
            <select
              value={scope}
              disabled={busy}
              onChange={(event) =>
                onScopeChange(scopeSchema.parse(event.target.value))
              }
              className={fieldClass}
            >
              <option value="real">Real events</option>
              <option value="synthetic">Synthetic events</option>
              <option value="all">All events</option>
            </select>
          </label>

          <label className="space-y-2 text-sm">
            <span>Environment</span>
            <select
              value={environment}
              disabled={busy}
              onChange={(event) => setEnvironment(event.target.value)}
              className={fieldClass}
            >
              <option value="">All environments</option>
              <option value="sandbox">Sandbox</option>
              <option value="development">Development</option>
              <option value="demo">Demo</option>
              <option value="production">Production</option>
            </select>
          </label>

          <label className="space-y-2 text-sm">
            <span>Service identifier</span>
            <input
              value={service}
              disabled={busy}
              onChange={(event) => setService(event.target.value)}
              placeholder="All services"
              maxLength={128}
              className={fieldClass}
            />
          </label>
        </div>

        <div className="flex flex-wrap gap-3">
          <button
            type="submit"
            disabled={busy}
            className="flex items-center gap-2 rounded-lg bg-coffeeops-brand px-4 py-3 text-sm font-semibold text-coffeeops-canvas disabled:opacity-50"
          >
            <Search size={17} />
            {search.isPending ? 'Searching...' : 'Search logs'}
          </button>

          <button
            type="button"
            disabled={busy}
            onClick={runAnalysis}
            className="flex items-center gap-2 rounded-lg border border-coffeeops-brand px-4 py-3 text-sm font-medium text-coffeeops-brand disabled:opacity-50"
          >
            <ScanSearch size={17} />
            {analysis.isPending
              ? 'Analyzing...'
              : 'Analyze all errors in range'}
          </button>
        </div>

        <p className="text-xs text-coffeeops-muted">
          Search filters apply to retrieved logs. Incident analysis
          processes all scopes and services in the selected time range.
          Maximum batch size: 1,000 events.
        </p>
      </form>

      {validationError && (
        <p role="alert" className="rounded-lg border border-red-500/30 p-4 text-sm text-red-400">
          {validationError}
        </p>
      )}

      {search.isError && (
        <p role="alert" className="rounded-lg border border-red-500/30 p-4 text-sm text-red-400">
          {formatError(search.error)}
        </p>
      )}

      {analysis.isError && (
        <p role="alert" className="rounded-lg border border-red-500/30 p-4 text-sm text-red-400">
          {formatError(analysis.error)}
        </p>
      )}

      {analysis.isSuccess && (
        <p role="status" className="rounded-lg border border-emerald-500/30 bg-emerald-500/10 p-4 text-sm text-emerald-400">
          Analysis completed: {analysis.data.received_events} events,
          {' '}{analysis.data.incident_count} incident snapshots processed.
          Dashboard and incident history invalidated.
        </p>
      )}

      {result && (
        <>
          <p className="text-xs text-coffeeops-muted">
            Last search scope: {search.variables?.scope}
            {' / '}{search.variables?.environment ?? 'All environments'}
            {' / '}{search.variables?.service ?? 'All services'}
          </p>

          {search.variables?.scope !== 'real' && (
            <p className="rounded-lg border border-amber-500/30 bg-amber-500/10 p-3 text-sm text-amber-300">
              Results may include synthetic test events.
            </p>
          )}

          {result.partial && (
            <p role="alert" className="flex items-center gap-2 rounded-lg border border-amber-500/30 p-4 text-sm text-amber-300">
              <CircleAlert size={18} />
              Partial results: invalid events or query limit reached.
              Narrow the time range.
            </p>
          )}

          <div className="grid grid-cols-2 gap-4 xl:grid-cols-4">
            {[
              { label: 'Received', value: result.received },
              { label: 'Accepted', value: result.accepted },
              { label: 'Matched', value: result.matched },
              { label: 'Rejected', value: result.rejected },
            ].map((metric) => (
              <article
                key={metric.label}
                className="rounded-xl border border-coffeeops-border bg-coffeeops-surface p-5"
              >
                <p className="text-sm text-coffeeops-muted">
                  {metric.label}
                </p>
                <p className="mt-3 text-3xl font-bold">
                  {metric.value}
                </p>
              </article>
            ))}
          </div>

          <div className="flex items-center gap-3">
            <Search size={18} className="text-coffeeops-muted" />
            <input
              aria-label="Filter loaded logs"
              value={keyword}
              onChange={(event) => setKeyword(event.target.value)}
              placeholder="Filter messages, codes, services..."
              className={fieldClass}
            />
          </div>

          <p className="text-xs text-coffeeops-muted">
            Showing {visibleLogs.length} of {result.matched} matched logs.
          </p>

          <div className="space-y-3">
            {visibleLogs.map((log, index) => (
              <article
                key={`${log.event_id}-${index}`}
                className="rounded-xl border border-coffeeops-border bg-coffeeops-surface p-5"
              >
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="flex items-center gap-3">
                    <span className="font-mono text-xs font-semibold text-red-400">
                      {log.level}
                    </span>
                    <span className="text-sm font-semibold">
                      {log.service}
                    </span>
                    {log.synthetic && (
                      <span className="text-xs text-amber-400">
                        SYNTHETIC
                      </span>
                    )}
                  </div>

                  <span className="font-mono text-xs text-coffeeops-muted">
                    {log.timestamp}
                  </span>
                </div>

                <p className="mt-3 break-all font-mono text-sm text-orange-400">
                  {log.error_code}
                </p>

                <p className="mt-3 whitespace-pre-wrap break-words text-sm leading-relaxed">
                  {log.message}
                </p>

                <div className="mt-4 space-y-1 border-t border-coffeeops-border pt-3 text-xs text-coffeeops-muted">
                  <p>Environment: {log.environment}</p>
                  <p className="break-all">
                    Request ID: {log.request_id ?? 'Independent event'}
                  </p>
                  <p>Loki timestamp (ns): {log.timestamp_ns}</p>
                  {log.dependency && (
                    <p>Dependency: {log.dependency}</p>
                  )}
                  {log.http_status !== null && (
                    <p>HTTP status: {log.http_status}</p>
                  )}
                </div>
              </article>
            ))}

            {visibleLogs.length === 0 && (
              <p className="rounded-xl border border-coffeeops-border p-8 text-center text-sm text-coffeeops-muted">
                No matching error events in the retrieved batch.
              </p>
            )}
          </div>
        </>
      )}

      {!result && !search.isPending && !search.isError && (
        <div className="rounded-xl border border-coffeeops-border p-12 text-center">
          <Terminal size={30} className="mx-auto text-coffeeops-muted" />
          <p className="mt-4 text-sm text-coffeeops-muted">
            Select a time range to investigate historical errors.
          </p>
        </div>
      )}
    </section>
  )
}
