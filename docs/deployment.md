# Deployment and operations

## Production posture

- `DEBUG=False` in production settings
- explicit `ALLOWED_HOSTS` allowed via environment configuration
- HTTPS and secure cookies required
- CORS restricted to approved domains
- secrets kept in environment variables and excluded from Git

## Monitoring and operations

- health checks should be added via deployment platform tooling
- structured logging with secret redaction is encouraged
- request quotas and pagination limits should be enforced at the API layer
- backups and recovery plans must be reviewed with the database owner before launch

## Deployment readiness

The project is not yet production-ready because live database verification, RLS testing, and provider integration review are still required.
