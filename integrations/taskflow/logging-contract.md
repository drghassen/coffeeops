# CoffeeOps - Application Logging Contract

Version: 1.0

## Transport

- UTF-8 JSON Lines without BOM.
- One JSON object per line.
- Append-only log files with rotation.
- File extension: .jsonl.
- Configurable output directory.
- Local collection directory: data/logs/.

## Required Fields

- timestamp: UTC ISO 8601
- level: DEBUG, INFO, WARN, ERROR or FATAL
- service: stable service identifier
- environment: sandbox, development, demo or production
- event: stable event identifier
- message: sanitized diagnostic message
- synthetic: boolean

## Conditional Fields

- error_code: required for errors
- request_id: UUID for request-related events

Independent events may omit request_id
or set it to null.

## Optional Fields

- http_status
- duration_ms
- dependency
- exception_type
- trace_id
- span_id

## TaskFlow Service Names

- taskflow-frontend
- taskflow-backend
- taskflow-postgres

## Standard Error Codes

- DB_CONNECTION_FAILED
- DB_QUERY_FAILED
- HTTP_500
- HTTP_503
- VALIDATION_FAILED
- API_REQUEST_FAILED
- FRONTEND_RUNTIME_ERROR
- REQUEST_TIMEOUT

## Request Correlation

- Propagate X-Request-ID across HTTP boundaries.
- Validate incoming request IDs.
- Generate a UUID when no valid ID is available.
- Return request IDs in HTTP responses.
- Preserve request IDs across related application logs.
- Never fabricate request IDs for native database logs.

## Source Attribution

The service field identifies the actual log producer.

Database failures detected by the backend must be
attributed to the backend, with the database identified
in the dependency field.

## Security

Never log:

- Passwords
- Access tokens
- Authorization headers
- Session cookies
- Database connection strings
- Sensitive personal information
- Unfiltered HTTP request bodies

Browser-generated events must be validated server-side.
Service names and environment values must be controlled.

## Integration

- Applications remain independent of Loki.
- Alloy collects structured application logs.
- Logging must remain available when the business
  database is unavailable.
- Synthetic events must be distinguishable from real events.

## Acceptance Criteria

- Valid JSON Lines.
- Correct UTC timestamps.
- Stable service labels.
- Sanitized diagnostic messages.
- Request correlation across application layers.
- No secrets in collected events.
- Successful collection through Alloy and Loki.
