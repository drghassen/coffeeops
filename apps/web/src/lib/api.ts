import { z } from 'zod'

export const scopeSchema = z.enum(['real', 'synthetic', 'all'])

export type Scope = z.infer<typeof scopeSchema>

const count = z.number().int().nonnegative()

const ns = z.string().regex(/^[0-9]{1,19}$/)

export const severitySchema = z.enum([
  'CRITICAL', 'HIGH', 'MEDIUM', 'LOW',
])

export const statusSchema = z.enum([
  'OPEN', 'ACKNOWLEDGED', 'RESOLVED',
])

export type IncidentStatus = z.infer<typeof statusSchema>

const summarySchema = z.object({
  scope: scopeSchema,
  environment: z.string().nullable(),
  total_incidents: count,
  unique_events: count,
  affected_services: count,
  multiservice_incidents: count,
  open_incidents: count,
  acknowledged_incidents: count,
  resolved_incidents: count,
  critical_incidents: count,
  high_incidents: count,
  medium_incidents: count,
  low_incidents: count,
})

export type Summary = z.infer<typeof summarySchema>

const eventSchema = z.object({
  event_id: z.string(),
  timestamp_ns: ns,
  timestamp: z.string(),
  service: z.string(),
  level: z.string(),
  event: z.string(),
  error_code: z.string(),
  dependency: z.string().nullable(),
  http_status: z.number().int().nullable(),
})

const diagnosticSchema = z.object({
  rule_id: z.string(),
  title: z.string(),
  suspected_component: z.string().nullable(),
  confidence: z.enum(['HIGH', 'MEDIUM', 'LOW']),
  explanation: z.string(),
  next_action: z.string(),
  engine_version: z.string(),
  evidence_ids: z.array(z.string()),
  symptom_ids: z.array(z.string()),
})

const runbookSchema = z.object({
  runbook_id: z.string(),
  title: z.string(),
  investigation: z.array(z.string()),
  remediation: z.array(z.string()),
  verification: z.array(z.string()),
})

const incidentSchema = z.object({
  incident_id: z.string().regex(/^inc-v1-[a-f0-9]{64}$/),
  status: statusSchema,
  created_at_ns: ns,
  updated_at_ns: ns,
  snapshot: z.object({
    schema_version: z.literal(1),
    request_id: z.string().nullable(),
    environment: z.string(),
    synthetic: z.boolean(),
    services: z.array(z.string()),
    fingerprints: z.array(z.string()),
    event_count: count,
    first_seen_ns: ns,
    last_seen_ns: ns,
    duration_ms: z.number().nonnegative(),
    severity: severitySchema,
    severity_reason: z.string(),
    diagnostic: diagnosticSchema,
    runbook: runbookSchema,
    events: z.array(eventSchema),
  }),
})

export type Incident = z.infer<typeof incidentSchema>

export class ApiError extends Error {
  readonly status: number

  constructor(status: number, message: string) {
    super(message)
    this.name = 'ApiError'
    this.status = status
  }
}

type RequestOptions = {
  method: 'GET' | 'PATCH' | 'POST'
  body?: unknown
  timeoutMs?: number
}

export async function apiRequest<T>(
  path: string,
  token: string,
  schema: z.ZodType<T>,
  signal?: AbortSignal,
  options: RequestOptions = { method: 'GET' },
): Promise<T> {
  if (!path.startsWith('/api/v1/')) {
    throw new Error('Invalid API path')
  }

  const timeout = AbortSignal.timeout(options.timeoutMs ?? 10000)

  const response = await fetch(path, {
    method: options.method,
    headers: {
      Authorization: `Bearer ${token}`,
      Accept: 'application/json',
      ...(options.body !== undefined
        ? { 'Content-Type': 'application/json' }
        : {}),
    },
    body: options.body !== undefined
      ? JSON.stringify(options.body)
      : undefined,
    credentials: 'omit',
    cache: 'no-store',
    redirect: 'error',
    signal: signal
      ? AbortSignal.any([signal, timeout])
      : timeout,
  })

  if (!response.ok) {
    throw new ApiError(
      response.status,
      response.status === 401
        ? 'Invalid operator token'
        : `API request failed (${response.status})`,
    )
  }

  const result = schema.safeParse(await response.json())

  if (!result.success) {
    throw new Error('Invalid API response')
  }

  return result.data
}

export function getSummary(
  token: string,
  scope: Scope = 'real',
  signal?: AbortSignal,
) {
  return apiRequest(
    `/api/v1/summary?scope=${scope}`,
    token,
    summarySchema,
    signal,
  )
}

export function getIncidents(
  token: string,
  signal?: AbortSignal,
) {
  return apiRequest(
    '/api/v1/incidents?limit=100',
    token,
    z.array(incidentSchema),
    signal,
  )
}

export function getIncident(
  token: string,
  id: string,
  signal?: AbortSignal,
) {
  return apiRequest(
    `/api/v1/incidents/${encodeURIComponent(id)}`,
    token,
    incidentSchema,
    signal,
  )
}

export function updateIncidentStatus(
  token: string,
  id: string,
  status: IncidentStatus,
) {
  return apiRequest(
    `/api/v1/incidents/${encodeURIComponent(id)}/status`,
    token,
    incidentSchema,
    undefined,
    { method: 'PATCH', body: { status } },
  )
}


export type TimeRange = {
  start_ns: string
  end_ns: string
  limit: number
}

export type LogSearchInput = TimeRange & {
  scope: Scope
  environment?: string
  service?: string
}

const historicalLogSchema = eventSchema.extend({
  message: z.string(),
  environment: z.string(),
  request_id: z.string().nullable(),
  synthetic: z.boolean(),
})

const logSearchSchema = z.object({
  received: count,
  accepted: count,
  rejected: count,
  matched: count,
  limit_reached: z.boolean(),
  partial: z.boolean(),
  logs: z.array(historicalLogSchema),
})

const refreshSchema = z.object({
  received_events: count,
  incident_count: count,
  incidents: z.array(incidentSchema),
})

export function searchLogs(
  token: string,
  input: LogSearchInput,
  signal?: AbortSignal,
) {
  return apiRequest(
    '/api/v1/logs/search',
    token,
    logSearchSchema,
    signal,
    {
      method: 'POST',
      body: input,
      timeoutMs: 30000,
    },
  )
}

export function analyzeErrors(
  token: string,
  input: TimeRange,
) {
  return apiRequest(
    '/api/v1/incidents/refresh',
    token,
    refreshSchema,
    undefined,
    {
      method: 'POST',
      body: input,
      timeoutMs: 30000,
    },
  )
}
