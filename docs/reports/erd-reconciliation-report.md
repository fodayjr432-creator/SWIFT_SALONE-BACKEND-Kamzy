# SWIFT SALONE — PHASE 1: READ-ONLY DATABASE AND ERD RECONCILIATION REPORT

## 1. Executive Summary

The ERD (46 entities) is a forward-looking target schema, not a representation of the current backend. Classification: 22 EXISTING, 1 EXISTING* (delivery_proof), 23 PROPOSED. The Django backend implements 23 unmanaged models mapping to `public.*` tables. All models use `managed = False`; schema is externally owned by Supabase/PostgreSQL and was not inspected (no credentials). No SQL baseline file exists in the repository despite documentation referencing `swift_salone_schema_v3_supabase.sql`.

Critical findings:
- 23 ERD entities have no Django model (governance/RBAC, finance/ledger, verification, delivery assignment/history, notification devices/attempts, service areas). These are PROPOSED only.
- ERD `users` differs from Django `UserProfile`: ERD lacks `full_name`, `email_verified_at`, `phone_verified_at`, `updated_at`; Django lacks `auth_user_id`? Actually Django has auth_user_id. ERD users has auth_user_id. ERD has no full_name. Discrepancy.
- ERD `customer_profiles` lacks `date_of_birth`, `profile_photo_path`, `preferred_language`, `updated_at` vs Django.
- ERD `driver_profiles` lacks `driver_code`, `rating`, `joined_at`, `verified_at`.
- ERD `vehicles` lacks `make`, `model`, `manufacture_year`, `passenger_capacity`.
- ERD `payments` uses `booking_id/delivery_id` nullable instead of Django's `booking` FK only; ERD lacks `payment_reference`, `idempotency_key`, `provider_reference`, `verified_at`.
- ERD `bookings` uses FK `pickup_address_id` instead of inline pickup fields; ERD lacks `booking_reference`, `estimated_fare`, `final_fare`, `currency`, `notes`, `updated_at`, `scheduled_for`? ERD has requested_at only.
- ERD `delivery_requests` uses `delivery_status` vs Django `status`; lacks sender/recipient phones, parcel fields naming differs (declared_value vs parcel_value), pickup_address_id vs inline.
- ERD `delivery_proof` marks [EXISTING*] (uncertain); Django table `delivery_proof` matches name but ERD columns differ (storage_key vs storage_path).
- ERD `delivery_assignments` is PROPOSED; Django has `BookingAssignment` only (no separate delivery assignment table).
- Live database verification: UNVERIFIED (no credentials).

## 2. Repository State and Inspection Scope

- Working directory: C:\Users\1\Desktop\SWIFT_SALONE-BACKEND-Kamzy
- Branch: phase1/django-correctness-optimisation
- Working tree: clean (no uncommitted changes)
- Apps inspected: accounts, audit, bookings, customers, deliveries, drivers, location_tracking, notifications, organizations, payments, trips, vehicles
- Docs inspected: schema-documentation.md, schema-appendix.md, architecture, security, requirements
- No SQL files found in repo.
- No migrations found (managed=False).

## 3. ERD Entity Inventory

49 entities: 22 marked [EXISTING]/[EXISTING*], 27 marked [PROPOSED]. See ERD source. Tables include users, roles, permissions, user_role_assignments, role_permissions, transport_companies, company_users, regions, regional_offices, departments, staff_profiles, approval_requests, approval_decisions, customer_profiles, customer_addresses, driver_profiles, vehicles, driver_vehicle_assignments, verification_cases, verification_documents, bookings, booking_stops, booking_assignments, trips, trip_status_history, delivery_requests, delivery_items, delivery_assignments, delivery_proof, delivery_status_history, payment_methods, payments, payment_transactions, refunds, commission_rules, ledger_accounts, journal_entries, journal_lines, settlements, payouts, notifications, notification_devices, notification_attempts, driver_location_updates, audit_logs, service_areas.

## 4. Django Model Inventory

23 models (all managed=False, db_table public.*): UserProfile, TransportCompany, CompanyUser, CustomerProfile, CustomerAddress, DriverProfile, Vehicle, DriverVehicleAssignment, Booking, BookingStop, BookingAssignment, Trip, TripStatusHistory, DeliveryRequest, DeliveryItem, DeliveryProof, PaymentMethod, Payment, PaymentTransaction, Refund, Notification, DriverLocationUpdate, AuditLog.

## 5. Table-by-Table Reconciliation Matrix (summary)

Implemented in Django and present in ERD (name match): users, transport_companies, company_users, customer_profiles, customer_addresses, driver_profiles, vehicles, driver_vehicle_assignments, bookings, booking_stops, booking_assignments, trips, trip_status_history, delivery_requests, delivery_items, delivery_proof, payment_methods, payments, payment_transactions, refunds, notifications, driver_location_updates, audit_logs.

ERD-only (PROPOSED, no Django model): roles, permissions, user_role_assignments, role_permissions, regions, regional_offices, departments, staff_profiles, approval_requests, approval_decisions, verification_cases, verification_documents, delivery_assignments, delivery_status_history, commission_rules, ledger_accounts, journal_entries, journal_lines, settlements, payouts, notification_devices, notification_attempts, service_areas.

Django-only (not in ERD as separate): none beyond naming differences.

Column discrepancies: documented in Executive Summary and require per-column diff; live DB UNVERIFIED.

## 6. Relationship and Cardinality Discrepancies

- ERD payments: booking_id/delivery_id nullable dual FK; Django Payment only booking FK. Delivery-payment linkage not modeled at payment level in Django (payment tied to booking only).
- ERD trips: booking FK nullable? ERD says FK booking_id (nullable?) not specified; Django booking OneToOne RESTRICT.
- ERD bookings: pickup_address_id FK vs Django inline pickup fields. Mismatch.
- ERD delivery_requests: pickup_address_id FK vs Django inline? Django DeliveryRequest has no address FK; relies on booking.

## 7. Five-Application Coverage

1. Administration Portal: Partial. Basic users, companies, audit logs exist. RBAC (roles/permissions), regions/offices/departments, staff profiles, approval workflows, finance segregation NOT implemented. HIGH gap.
2. Fleet Management Portal: Partial. Companies, drivers, vehicles, assignments exist. Verification cases/documents, maintenance, dispatch richer flows NOT implemented. MEDIUM.
3. Delivery Management Portal: Partial. Delivery requests/items/proof exist. Delivery assignments table, status history, tracking/reporting NOT implemented. MEDIUM.
4. Customer Mobile App: Partial. Profiles, addresses, bookings, payments, refunds, notifications exist. Ratings, support NOT implemented. MEDIUM.
5. Driver Mobile App: Partial. Profiles, availability, assignments, trips, location exist. Earnings/payouts NOT implemented. HIGH.

## 8. Financial and Accounting Gaps

- No commission_rules, ledger_accounts, journal_entries/lines, settlements, payouts models. Refund approval workflow lacks decided_by/decision tables. Payment idempotency key exists in Django (good) but ERD payments lacks it. CRITICAL for finance.

## 9. Administration and Governance Gaps

- No RBAC, approval workflows, regional scoping, staff profiles. CRITICAL.

## 10. Security and Supabase Verification Gaps

- No evidence of RLS policies, grants, or auth.uid() usage in repo. All UNVERIFIED. Security architecture docs exist but no DB-level evidence. CRITICAL.

## 11. Critical Risks and Prioritised Findings

CRITICAL:
- R1: Live DB schema unverified; all managed=False models assume tables exist. (Impact: runtime failures)
- R2: Finance/accounting tables entirely proposed, no implementation. (Impact: no financial integrity)
- R3: Governance/RBAC entirely proposed. (Impact: no admin control)
- R4: No RLS/grants evidence. (Impact: data isolation unproven)
HIGH:
- R5: ERD vs Django column mismatches (users, customer_profiles, driver_profiles, vehicles, payments, bookings, delivery_requests).
- R6: Delivery assignment ownership and status history not modeled.
- R7: Driver earnings/payouts not modeled.
MEDIUM:
- R8: Verification workflow tables proposed only.
- R9: Notification device tracking proposed only.
- R10: Service areas/geography proposed only.
LOW/INFO:
- R11: ERD naming inconsistencies (delivery_proof [EXISTING*]).
- R12: Payment linkage to delivery not in Django.

## 12. Recommended Corrections

- Reconcile ERD to actual Django models before implementation; decide ERD is target, not current.
- Add missing Django models only after approval (Phase 2).
- Inspect live Supabase schema read-only to verify tables/columns/constraints.
- Add RLS policies and grants evidence.
- Align ERD column sets with Django (or vice versa) via approved migration plan.

## 13. Proposed Implementation Sequence

1. Read-only Supabase schema export and diff.
2. Finalize canonical schema (ERD v4) aligned with Django + approved additions.
3. Approve Phase 2.
4. Implement governance, finance, verification, delivery assignment modules.
5. Add RLS + tests.

## 14. Items Requiring Business Approval

- Adoption of RBAC/approval workflows.
- Finance ledger/settlement/payout scope.
- Driver earnings model.
- Data retention for location tracking.
- Regional access rules.

## 15. Final Engineering Recommendation

Do not implement database changes until reconciliation findings reviewed and approved. Treat current ERD as proposed target, not verified current state. Next engineering task: obtain read-only Supabase schema export and perform automated diff against Django model mapping.

## Report Corrections and Reconciliation Validation

Previous report errors corrected:
1. ERD entity count was stated as 49; actual ERD contains 46 entities (ids 3-48).
2. Classification counts corrected: 22 EXISTING + 1 EXISTING* (delivery_proof) + 23 PROPOSED = 46.
3. "26 ERD entities without Django models" corrected to 23 (all PROPOSED). delivery_proof matches a Django model (DeliveryProof) despite column differences.
4. Django model count remains 23; all 23 correspond to an ERD entity (22 EXISTING + delivery_proof EXISTING*).
5. users comparison: Django UserProfile genuinely has full_name, public_id, email_verified_at, phone_verified_at, updated_at which the ERD users entity lacks. ERD has no columns beyond Django except the implicit id PK. auth_user_id present in both.
6. Column-level discrepancies confirmed by source inspection of all 13 models.py files and schema-documentation.md; live DB remains UNVERIFIED.

Files inspected for correction: apps/*/models.py (13 files), docs/database/schema-documentation.md, docs/database/schema-appendix.md, ERD source (46 entities).
