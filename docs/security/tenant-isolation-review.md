# Tenant Isolation Review

**Repository:** SWIFT_SALONE-BACKEND-Kamzy  
**Date:** 2026-12-31  
**Classification:** Investigation and design document (no production changes)

---

## 1. Isolation Architecture

**Application-level isolation only.** All tenant and ownership restrictions are enforced in Django application code (queryset filtering + permission classes). There is **no database-level tenant isolation** (RLS policies are zero on all tables).

| Layer | Enforcement | Status |
|-------|-------------|--------|
| Django queryset filtering | `filter(customer=...)`, `filter(user=...)`, `filter(driver=...)`, `filter(company_id__in=...)` | Implemented |
| Django permission classes | `IsCustomer`, `IsDriver`, `IsFleetManager`, `IsPlatformStaff`, `IsExecutive` | Implemented |
| Object-level permissions | `check_object_permissions()` in viewsets | Implemented |
| PostgreSQL RLS | Zero policies on all tables | NOT IMPLEMENTED |
| Table-level grants | `anon`/`authenticated` have no CRUD | NOT IMPLEMENTED |

---

## 2. Tenant Isolation by ViewSet

### Customers

| ViewSet | Isolation Method | Cross-Customer Protection |
|---------|-----------------|---------------------------|
| `CustomerProfileViewSet` | `filter(user=profile)` | Customers see only own profile |
| `CustomerAddressViewSet` | `filter(customer=profile.customer_profile)` | Customers see only own addresses |

### Drivers

| ViewSet | Isolation Method | Cross-Driver Protection |
|---------|-----------------|---------------------------|
| `DriverDashboardViewSet.assignments` | `filter(driver=driver_profile)` | Drivers see only own assignments |
| `DriverDashboardViewSet.accept/reject` | `filter(id=pk, driver=driver_profile)` | Drivers can only accept/reject own assignments |
| `DriverDashboardViewSet.profile` | `getattr(profile, "driver_profile", None)` | Drivers see only own profile |
| `DriverLocationViewSet` | `filter(driver=driver_profile)` | Drivers see only own location updates |

### Company-Level Isolation

| ViewSet | Isolation Method | Cross-Company Protection |
|---------|-----------------|---------------------------|
| `FleetCompanyViewSet.vehicles` | `filter(company_id=pk)` + membership check | Only company members see company vehicles |
| `VehicleViewSet.get_queryset` | `filter(company_id__in=managed_company_ids)` | Staff see only managed companies' vehicles |
| `DriverVehicleAssignmentViewSet.get_queryset` | `filter(vehicle__company_id__in=managed_company_ids)` | Staff see only managed companies' assignments |
| `BookingViewSet.assign` | `company_memberships.filter(company_id=vehicle.company_id, role__in=["owner","manager"])` | Only owners/managers can assign |

### Bookings

| ViewSet | Isolation Method | Cross-Customer Protection |
|---------|-----------------|---------------------------|
| `BookingViewSet.get_queryset` | `filter(customer=profile.customer_profile)` | Customers see only own bookings |
| `BookingViewSet.cancel` | `cancel_booking_for_customer(customer_profile, pk)` | Scoped by customer profile |
| `BookingViewSet.update/destroy` | `get_queryset()` + `_ensure_customer_can_modify()` | Status + assignment checks |

### Trips

| ViewSet | Isolation Method | Cross-Driver/Customer Protection |
|---------|-----------------|----------------------------------|
| `TripViewSet.get_queryset` | Drivers: `filter(driver=profile.driver_profile)`; Customers: `filter(booking__customer=profile.customer_profile)` | Role-scoped |
| `TripViewSet.start/complete` | `trip_ref["driver_id"] != driver_profile.id` check | Driver can only operate own trips |
| `TripViewSet.cancel` | `is_driver` or `is_customer` check | Driver or customer can cancel |

### Deliveries

| ViewSet | Isolation Method | Protection |
|---------|-----------------|------------|
| `DeliveryRequestViewSet.get_queryset` | `filter(booking__customer=profile.customer_profile)` | Customers see own deliveries |
| `_authorize()` | Customer/driver/ops checks | Multi-role authorization |
| `pickup/in_transit/delivered` | `allow_customer=False` + assignment check | Driver/ops only |
| `cancel` | Ops-only for picked-up deliveries | Role-restricted |

### Payments

| ViewSet | Isolation Method | Protection |
|---------|-----------------|------------|
| `PaymentViewSet.get_queryset` | `filter(user=profile)` | Users see own payments |
| `PaymentMethodViewSet.get_queryset` | `filter(user=profile)` | Users see own payment methods |
| `CashSettlementView` | `is_driver` or `is_ops` check | Driver/company ops only |
| `RefundRequestView` | `is_customer` (payment.user_id == profile.id) or `is_ops` | Customer/company ops only |

### Notifications

| ViewSet | Isolation Method | Protection |
|---------|-----------------|------------|
| `NotificationViewSet.get_queryset` | `filter(user=profile)` | Users see own notifications |

### Administration

| ViewSet | Isolation Method | Protection |
|---------|-----------------|------------|
| `PlatformStaffViewSet` | `IsPlatformStaff` / `IsExecutive` permissions | Role-based |
| `AdminDashboardAPIView` | `IsPlatformStaff` | Staff only |
| `AuditActivityView` | `IsPlatformStaff` | Staff only |
| `IdentityMeView` | `IsSupabaseAuthenticated` + `PlatformStaff` lookup | Self + staff |

---

## 3. Cross-Tenant Security Risks

| Risk | Severity | Description |
|------|----------|-------------|
| No database-level isolation | Medium | RLS zero policies; all protection in application code |
| Application bug could expose data | Medium | A queryset filtering bug could leak cross-tenant data |
| No `anon`/`authenticated` table grants | N/A | Direct DB access not possible for these roles |
| Django connects as `postgres` (BYPASSRLS) | Medium | RLS would not protect against Django bugs anyway |

---

## 4. Recommended Negative Tests

If an isolated test database is configured, the following tests should be added:

### Cross-Customer Tests

| Test | Scenario | Expected |
|------|----------|----------|
| Customer A GETs Customer B's profile | API call as Customer A, profile ID of Customer B | 404 |
| Customer A GETs Customer B's addresses | API call as Customer A, list addresses of Customer B | Empty list |
| Customer A GETs Customer B's bookings | API call as Customer A, booking ID of Customer B | 404 |
| Customer A updates Customer B's profile | API call as Customer A, profile ID of Customer B | 403/404 |

### Cross-Company Tests

| Test | Scenario | Expected |
|------|----------|----------|
| Company 1 driver sees Company 2 vehicles | API call as Company 1 driver, list vehicles | Empty list (Company 2 vehicles not present) |
| Company 1 manager assigns Company 2 vehicle | API call as Company 1 manager, vehicle_id of Company 2 | 403 |
| Company 1 dispatcher books for Company 2 customer | API call as Company 1 dispatcher, customer_id of Company 2 | 403 |

### Cross-Driver Tests

| Test | Scenario | Expected |
|------|----------|----------|
| Driver A accepts Driver B's assignment | API call as Driver A, assignment ID of Driver B | 404 |
| Driver A updates Driver B's availability | API call as Driver A, profile of Driver B | 403/404 |

### Role Escalation Tests

| Test | Scenario | Expected |
|------|----------|----------|
| Customer accesses admin endpoints | API call as customer, `/api/v1/admin/` | 403 |
| Staff accesses finance functions | API call as staff (non-finance), refund approval | 403 |
| Dispatcher accesses executive functions | API call as dispatcher, staff management | 403 |
| Non-executive creates executive staff | API call as non-executive, PlatformStaff create with EXECUTIVE role | 403 |

---

## 5. Files Inspected

All view files across 15 apps (listed in PostgreSQL role assessment).

---

## 6. Recommendation

**Application-level tenant isolation is correctly implemented** across all viewsets with proper queryset filtering and permission classes. However, **database-level isolation (RLS) is not implemented**. If direct client-side Supabase database access is ever added, RLS policies must be created first.

**Do not claim database-level tenant isolation.** Only application-level isolation exists.
