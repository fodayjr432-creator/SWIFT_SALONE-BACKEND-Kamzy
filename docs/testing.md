# Testing approach

## Current status

The repository is in its foundation phase. The code includes Django project scaffolding and JWT authentication placeholders, but the full business and API test suite is not yet implemented.

## Planned coverage

- database constraints and field validation
- authentication and JWT verification failures
- profile lookup and authorization gating
- role-based access checks for customer/driver/company operations
- payment verification and idempotency logic
- trip and booking workflow transitions
- API response and validation behavior

## Execution baseline

- `py -3 manage.py check`
- `py -3 -m pytest`

## Principle

Tests must validate actual behavior rather than rely on a greenfield shape or fake integrations.
