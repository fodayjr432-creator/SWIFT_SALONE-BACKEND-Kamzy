# Business Logic Guide

## Where business logic lives

- **Serializers:** input validation and field-level constraints only. No cross-model business rules.
- **Views:** HTTP request/response handling, queryset scoping, action dispatch. Minimal logic.
- **Services (guideline):** complex business logic and transaction coordination should live in plain service functions called by views, not bloated view methods. Currently, booking create and trip start contain logic in views; migrate to services as the codebase grows.
- **Permissions:** authorization only (authentication + role/organisation/ownership). No business rules.
- **Models:** database representation and essential behaviour (unmanaged). No schema migrations.

## Shared business logic (do not duplicate)

- **Booking creation:** one implementation in `apps/bookings/api/views.py` `create()`. Customer, driver, admin, fleet, and business apps all use it through their authorized endpoints.
- **Assignment accept/reject:** one implementation in `apps/drivers/api/views.py`. Shared booking-assignment state.
- **Trip start/complete:** one implementation in `apps/trips/api/views.py`. Enforces driver-trip ownership and booking preconditions.
- **Delivery create/status:** one implementation in `apps/deliveries/api/views.py`. Scoped to customer bookings.

## Rules that must NOT be hardcoded

- Commission percentages, settlement policies, refund rules, cancellation charges, driver penalties, verification policies.
- These are awaiting product confirmation. Where a rule is not confirmed, implement configurable/extensible behaviour (status enums, permission classes) rather than arbitrary hardcoded decisions.

## Idempotency

- `Payment.idempotency_key` exists for duplicate-payment prevention (logic not yet implemented).
- Booking/trip/delivery create should be idempotent where client retries may occur (guideline).

## Transactions

- Use database transactions (`django.db.transaction.atomic`) for multi-model state changes (e.g., trip start activates assignment + creates history + updates trip).

## Extending safely

1. Add business logic to a service function, not directly in a view method.
2. Call the service from the view; keep the view thin.
3. Write a test covering the happy path, invalid input, unauthorized access, and cross-tenant isolation.
4. Update `docs/modules/module-catalog.md` if responsibilities change.
