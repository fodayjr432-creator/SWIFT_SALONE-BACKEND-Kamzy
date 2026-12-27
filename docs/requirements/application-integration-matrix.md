# Application Integration Matrix — Swift Salone

**Status labels:** Implemented and tested · Implemented but not integration-tested · Partially implemented · Documented but not implemented · Awaiting external dependency · Not in MVP scope.  
**Backend:** Django/DRF modular monolith, `/api/v1/`, Supabase JWT.  
**Test state:** 96/96 automated tests pass with `RUN_DB_TESTS=1` on disposable PostgreSQL; live Supabase/provider integration not verified.

---

## 1. Application × capability

| Capability | Customer Mobile | Driver Mobile | Fleet Portal | Notification Portal | Delivery Portal | Admin/Dispatch |
|---|---|---|---|---|---|---|
| Authentication | Supabase JWT (external) | Supabase JWT | Supabase JWT | Supabase JWT | Supabase JWT | Supabase JWT |
| Profile/account | Customer profile read/update (`/profile/me/`) | Driver profile/availability (`/driver/profile/`) | Company membership (`/fleet/me/`) | None (inbox) | None | Platform admin (absent) |
| Addresses/saved places | Addresses CRUD | No | No | No | Pickup/destination via booking | No |
| Bookings | Create/list/retrieve/cancel (`/bookings/`) | Assignment accept/reject (`/driver/{id}/accept|reject/`) | Assign (`/bookings/{id}/assign/`) | No | Create delivery from booking (`/deliveries/delivery-requests/`) | Oversight absent |
| Trips | List/retrieve trips | Start/complete/cancel (`/trips/{id}/start|complete|cancel/`) | No | No | No | Monitoring absent |
| Deliveries | Create/list/retrieve/cancel; tracking metadata | Assigned delivery progress (pickup/in-transit/deliver) | Assign delivery | No | Full lifecycle incl. proof | Monitoring absent |
| Payments | Payment history/cash settlement/refund request | Cash settlement (assigned/completed booking) | No | No | Cash settlement/refund request | No |
| Notifications | Inbox/read/unread (`/notifications/`) | Inbox/read/unread | Inbox/read/unread | Inbox/read/unread + templates | Inbox/read/unread | Inbox/read/unread |
| Driver location | Tracking not exposed | Update/history (`/drivers/location/`) | No | No | No | No |
| Vehicles/fleet | No | No | Manage vehicles/assignments (`/fleet/...`) | No | No | No |
| Ratings/reviews/complaints | Not implemented | Not implemented | Not implemented | Not implemented | Not implemented | Not implemented |
| File/proof upload | Not implemented | Not implemented | Not implemented | Not implemented | Proof metadata only (no upload) | Not implemented |
| Reports/analytics | No | No | Read-only fleet data; reporting absent | Notification history | Delivery history; reporting absent | Absent |

---

## 2. Endpoint integration summary

| Area | Key endpoints | Consumers | Status |
|---|---|---|---|
| Customer profile | `GET/PATCH /api/v1/customers/profile/me/` | Customer | Implemented and tested |
| Addresses | `GET/POST /api/v1/customers/addresses/`, detail | Customer | Implemented, not DB-integrated |
| Bookings | `GET/POST /api/v1/bookings/`, detail, cancel, assign | Customer, fleet | Implemented and tested |
| Trips | `GET /api/v1/trips/`, detail, start, complete, cancel | Driver, customer | Implemented and tested |
| Driver assignment | `GET /api/v1/drivers/driver/assignments/`, accept, reject | Driver | Implemented and tested |
| Driver profile/location | `GET/PATCH /api/v1/drivers/driver/profile/`, `POST/GET /api/v1/drivers/location/` | Driver | Implemented and tested |
| Delivery | `GET/POST /api/v1/deliveries/delivery-requests/`, assign, pickup, in_transit, delivered, cancel | Customer, driver, fleet | Implemented and tested |
| Payments | `GET /api/v1/payments/`, cash settlement, refunds, payment methods | Customer, driver, fleet ops | Implemented and tested (cash/refund request) |
| Fleet | `/fleet/me/`, companies, vehicles, assignments, drivers, unassign | Fleet | Implemented and tested |
| Notifications | `/api/v1/notifications/`, mark read, unread count, templates | All authenticated | Implemented and tested for in-app |

---

## 3. Cross-application integration flows

1. **Ride:** Customer creates booking → fleet assigns driver/vehicle → driver accepts → trip starts/completes → customer receives notifications/history → driver/ops settles cash (or future provider).
2. **Delivery:** Customer creates delivery from booking → fleet assigns driver/vehicle → driver accepts → pickup/in-transit/delivered with proof → customer notified/completed → payment/refund.
3. **Fleet:** Owner/manager registers vehicle and assigns driver-vehicle; assignment/booking/delivery actions are scoped to the company.
4. **Notifications:** Domain events create in-app notifications; users read/mark read. External channels/templates/admin creation are not implemented.

---

## 4. Integration risks / unverified interfaces

- Live Supabase JWT verification, JWKS rotation, RLS/grants.
- Payment provider callbacks/settlement (cash only).
- Push/SMS/email delivery, templates, retries, delivery status.
- Realtime location/tracking.
- File upload/storage policies.
- Platform-admin/dispatch roles and oversight.
- Fare/commission/cancellation/refund/verification business rules.
- Load/performance and cross-region/database failover.
- Contract compatibility of compatibility aliases (`/bookings/bookings/`, `/trips/trips/`).

These are tracked in `docs/reports/outstanding-issues.md`.