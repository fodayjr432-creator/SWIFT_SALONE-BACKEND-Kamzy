# API conventions

## Versioning

All endpoints are intended to be mounted under `/api/v1/`.

## Base conventions

- JSON request/response format
- explicit HTTP status codes
- central validation handling
- pagination on list endpoints
- correlation IDs for request traces
- structured error responses

## Authorization

- bearer JWTs are required for all protected endpoints
- application profile lookup occurs against `public.users`
- role-specific access is enforced in the service layer and policy checks

## Security constraints

- Do not expose private or internal fields by default
- Do not leak provider secrets or sensitive payment payloads
- Redact secrets from logs and responses

## Implementation status

The repo is in early foundation phase. Endpoint contracts will be implemented and tested only once the schema and auth mapping are validated in their actual environment.
