import {
  Database,
  Clock3,
  BookOpen,
  CircleAlert,
} from 'lucide-react'
import { statusSchema } from '../../lib/api'
import type { Incident, IncidentStatus } from '../../lib/api'

type Props = {
  incident: Incident
  pending: boolean
  onStatusChange: (status: IncidentStatus) => void
}

const severityColors = {
  CRITICAL: 'text-red-400',
  HIGH: 'text-orange-400',
  MEDIUM: 'text-yellow-400',
  LOW: 'text-emerald-400',
}

export default function IncidentDetails({
  incident,
  pending,
  onStatusChange,
}: Props) {
  const snapshot = incident.snapshot
  const diagnostic = snapshot.diagnostic
  const runbook = snapshot.runbook

  const events = [...snapshot.events].sort((a, b) => {
    const first = BigInt(a.timestamp_ns)
    const second = BigInt(b.timestamp_ns)

    return first < second ? -1 : first > second ? 1 : 0
  })

  const phases = [
    { title: 'Investigation', steps: runbook.investigation },
    { title: 'Remediation', steps: runbook.remediation },
    { title: 'Recovery validation', steps: runbook.verification },
  ]

  return (
    <article className="min-w-0 space-y-6 rounded-xl border border-coffeeops-border bg-coffeeops-surface p-5">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div className="min-w-0">
          <p className="text-xs font-semibold tracking-wider text-coffeeops-brand">
            INCIDENT INVESTIGATION
          </p>
          <h2 className="mt-2 text-xl font-bold">
            {diagnostic.title}
          </h2>
          <p className="mt-2 break-all font-mono text-[11px] text-coffeeops-muted">
            {incident.incident_id}
          </p>
        </div>

        <select
          aria-label="Incident status"
          disabled={pending}
          value={incident.status}
          onChange={(event) =>
            onStatusChange(statusSchema.parse(event.target.value))
          }
          className="rounded-lg border border-coffeeops-border bg-coffeeops-canvas px-3 py-2 text-xs disabled:opacity-50"
        >
          {statusSchema.options.map((status) => (
            <option key={status}>{status}</option>
          ))}
        </select>
      </div>

      {snapshot.synthetic && (
        <p className="rounded-lg border border-amber-500/30 bg-amber-500/10 p-3 text-xs text-amber-300">
          Synthetic incident - not a real production failure.
        </p>
      )}

      <div className="grid grid-cols-2 gap-3 xl:grid-cols-4">
        {[
          {
            label: 'Severity',
            value: snapshot.severity,
            color: severityColors[snapshot.severity],
          },
          {
            label: 'RCA confidence',
            value: diagnostic.confidence,
            color: 'text-blue-400',
          },
          {
            label: 'Services',
            value: snapshot.services.length,
            color: 'text-white',
          },
          {
            label: 'Observed interval',
            value: `${snapshot.duration_ms} ms`,
            color: 'text-white',
          },
        ].map((metric) => (
          <div
            key={metric.label}
            className="rounded-lg border border-coffeeops-border bg-coffeeops-canvas p-3"
          >
            <p className="text-xs text-coffeeops-muted">
              {metric.label}
            </p>
            <p className={`mt-2 text-lg font-bold ${metric.color}`}>
              {metric.value}
            </p>
          </div>
        ))}
      </div>

      <div className="rounded-lg border border-coffeeops-border bg-coffeeops-canvas p-4">
        <div className="flex items-center gap-2 text-sm font-semibold">
          <Database size={17} className="text-orange-400" />
          Suspected component
        </div>
        <p className="mt-2 break-words font-mono text-sm">
          {diagnostic.suspected_component ?? 'Undetermined'}
        </p>
        <p className="mt-3 text-sm leading-relaxed text-coffeeops-muted">
          {diagnostic.explanation}
        </p>
        <p className="mt-3 text-xs text-coffeeops-muted">
          {snapshot.severity_reason}
        </p>
        <p className="mt-3 text-xs text-coffeeops-brand">
          Rule: {diagnostic.rule_id} / Engine {diagnostic.engine_version}
        </p>
      </div>

      <div>
        <h3 className="mb-3 flex items-center gap-2 font-semibold">
          <Clock3 size={18} />
          Evidence timeline
        </h3>

        <p className="mb-4 break-all text-xs text-coffeeops-muted">
          Request ID: {snapshot.request_id ?? 'Independent event'}
          {' / '}{snapshot.environment}
        </p>

        <div className="space-y-3">
          {events.map((event, index) => {
            const evidence = diagnostic.evidence_ids.includes(event.event_id)
            const symptom = diagnostic.symptom_ids.includes(event.event_id)

            const elapsed =
              BigInt(event.timestamp_ns) - BigInt(snapshot.first_seen_ns)

            const elapsedMs = Number(elapsed) / 1000000

            return (
              <div
                key={`${event.event_id}-${index}`}
                className="rounded-lg border border-coffeeops-border bg-coffeeops-canvas p-4"
              >
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="flex items-center gap-2">
                    <CircleAlert size={16} className="text-red-400" />
                    <span className="text-sm font-medium">
                      {event.service}
                    </span>
                  </div>

                  <span className="font-mono text-xs text-coffeeops-muted">
                    +{elapsedMs.toFixed(3)} ms
                  </span>
                </div>

                <p className="mt-2 break-all font-mono text-xs text-red-400">
                  {event.error_code}
                </p>

                <p className="mt-2 text-xs text-coffeeops-muted">
                  {event.timestamp}
                </p>

                <p className="mt-1 break-all text-xs text-coffeeops-muted">
                  {event.event}
                  {event.http_status && ` / HTTP ${event.http_status}`}
                </p>

                <p className="mt-3 text-xs font-semibold text-blue-400">
                  {evidence ? 'EVIDENCE' : symptom ? 'SYMPTOM' : 'RELATED EVENT'}
                </p>
              </div>
            )
          })}
        </div>
      </div>

      <div className="rounded-lg border border-coffeeops-border bg-coffeeops-canvas p-4">
        <h3 className="flex items-center gap-2 font-semibold">
          <BookOpen size={18} className="text-blue-400" />
          Recommended runbook
        </h3>

        <p className="mt-3 text-sm font-medium">
          {runbook.runbook_id} - {runbook.title}
        </p>

        <p className="mt-3 text-sm leading-relaxed text-coffeeops-muted">
          {diagnostic.next_action}
        </p>

        {phases.map((phase) => (
          <section key={phase.title} className="mt-5">
            <h4 className="text-xs font-bold uppercase tracking-wider text-coffeeops-brand">
              {phase.title}
            </h4>
            <ol className="mt-2 list-decimal space-y-2 pl-5 text-sm text-coffeeops-muted">
              {phase.steps.map((step, index) => (
                <li key={`${index}-${step}`}>{step}</li>
              ))}
            </ol>
          </section>
        ))}
      </div>

      <p className="text-xs leading-relaxed text-coffeeops-muted">
        Diagnostics and severity are heuristic. Correlation is not proof
        of causality. Runbook actions require operator verification.
      </p>
    </article>
  )
}
