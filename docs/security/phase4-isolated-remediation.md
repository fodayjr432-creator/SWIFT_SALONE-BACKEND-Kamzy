# Phase 4 Isolated Migration and Security Remediation

## Migration verification

Migrations `0005_setupattempt` and `0006_setupstate_singleton` were verified on
the loopback disposable PostgreSQL cluster, not on the configured Supabase
database.

The migration test verifies:

- migration `0005` creates `public.setup_attempt`;
- primary, unique, and status/lease index objects exist;
- migration `0006` preserves one `setup_state` row at ID 1;
- reversing migration `0005` removes `setup_attempt`;
- reapplying migrations `0005` and `0006` preserves the singleton;
- `makemigrations --check --dry-run` reports no drift.

## Least-privilege role proposal

### Migration role

The migration role should own or have explicit DDL rights for Django-managed
tables and be prohibited from serving application traffic. It should receive
schema and table ownership or required `CREATE`, `ALTER`, `DROP`, sequence,
and migration-table privileges.

### Runtime role

The runtime role should receive only:

- `USAGE` on the `public` schema;
- `SELECT`, `INSERT`, `UPDATE`, and `DELETE` on explicitly approved public
  application tables;
- `USAGE`, `SELECT`, and `USAGE ... NEXTVAL` where Django-managed sequences
  require it;
- no direct privileges on `auth.users`;
- no schema-owner, `BYPASSRLS`, `SUPERUSER`, or role-membership privileges.

No runtime grant change is proposed for `auth.users`. Supabase Auth
administration should remain entirely through the server-side Admin API.

### Supabase Auth credentials

The service-role key and anon key are server-side credentials. They must not be
included in browser JavaScript or logging output. Direct database access to
`auth.users` is not required by the Django runtime role.

## RLS access model preparation

The following model must be reviewed before policy SQL is generated.

### Platform Executive

May read and administer platform-wide staff, setup, audit, finance, fleet, and
operational records according to backend permission actions. This role must not
be inferred from a company membership or JWT claim.

### Platform Staff

May read records approved for operational staff. Central, Finance, and
Dispatcher roles require role-specific table and action boundaries rather than
generic unrestricted staff access.

### Company Owner

May read and manage records belonging to its own company, including company
memberships, vehicles, assignments, and dispatch operations authorized by the
backend.

### Fleet Manager

May manage fleet-owned vehicles and assignments within the manager's company.
It must not access other companies or Platform Executive-only setup/audit data.

### Dispatcher

May view and assign dispatch work within the authorized company or national
scope. The exact dispatch scope must be encoded from `CompanyUser` and assigned
fleet relationships.

### Customer

May read and change only their own profile, addresses, bookings, deliveries,
payments, trips, and notifications.

### Driver

May read and update its own profile and availability, locations, accepted
deliveries, assigned trips, and scoped assignment records.

## Tables requiring isolation

- `public.users`
- `public.customer_profiles`
- `public.customer_addresses`
- `public.driver_profiles`
- `public.transport_companies`
- `public.company_users`
- `public.vehicles`
- `public.driver_vehicle_assignments`
- `public.bookings`
- `public.booking_assignments`
- `public.booking_stops`
- `public.trips`
- `public.trip_status_history`
- `public.delivery_requests`
- `public.delivery_items`
- `public.delivery_proof`
- `public.payments`
- `public.payment_methods`
- `public.payment_transactions`
- `public.refunds`
- `public.notifications`
- `public.audit_logs`
- `public.platform_staff`
- `public.setup_attempt`
- `public.setup_state`

Policy SQL must not be generated until JWT claim names, Supabase database roles,
company ownership relationships, and service-role bypass behavior are reviewed
in a dedicated isolated test project.
