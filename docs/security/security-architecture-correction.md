# Security Architecture Correction — Phase 5

**Repository:** SWIFT_SALONE-BACKEND-Kamzy  
**Date:** 2027-01-01  
**Classification:** Documentation and design document (no production changes)

---

## 1. Current Architecture (Accurate)

```
Frontend/mobile clients → Django REST API → PostgreSQL (Supabase)
                              ↓
                    Supabase Auth (JWT issuance, credential lifecycle)
```

| Layer | Responsibility |
|-------|---------------|
| Frontend/mobile | Sends Supabase Bearer JWT to Django API |
| Django API | Verifies JWT (signature, issuer, audience, expiry), maps `sub` to `public.users` |
| Django ORM | Executes queries with application-level tenant isolation |
| PostgreSQL | Stores data; Django connects as `postgres` with BYPASSRLS |
| Supabase Auth | Issues JWTs; manages credentials; not used for data access |

**Key point:** The frontend communicates exclusively through Django APIs. Direct client-side Supabase database CRUD is **not required**.

---

## 2. NOT Currently Required: Direct Client-Side Supabase Database CRUD

| Feature | Required? | Reason |
|---------|-----------|--------|
| Direct browser/mobile Supabase DB access | No | Frontend uses Django REST API |
| RLS policies for `anon`/`authenticated` | No | No client-side database access |
| Table grants for `anon`/`authenticated` | No | No client-side database access |
| Supabase Storage direct access | No | Delivery proofs use `storage_path` string only |

**Classification:** The absence of RLS policies is **NOT an automatic integration blocker** while direct client-side database access is not required.

---

## 3. Implications of Django Using BYPASSRLS

### 3.1 Current State

- Django connects as `postgres` with `BYPASSRLS: True`
- `postgres` owns all application tables
- All tenant isolation is enforced in Django application code (queryset filtering + permission classes)
- Database-level isolation (RLS) is zero on all tables

### 3.2 Risk

| Risk | Severity | Description |
|------|----------|-------------|
| Application bug could expose data | Medium | A queryset filtering bug could leak cross-tenant data because RLS doesn't protect against Django |
| No defense-in-depth at DB layer | Medium | RLS would catch application-level bugs, but policies don't exist |
| Future direct client access | Medium | If added, RLS policies must be created first |
| Least-privilege not enforced | Medium | `postgres` has full CRUD on all tables including Supabase internal schemas |

### 3.3 Required Mitigations

1. **Strong application authorization** — Already implemented (queryset filtering + permission classes). Verified by 27 tenant isolation unit tests.
2. **Least-privilege database role** — `swift_salone_app` proposed but not yet created. Requires approval.
3. **RLS policies** — Recommended if direct client access is ever added or if defense-in-depth is desired. Not currently required.
4. **Monitoring** — Log unauthorized access attempts and review queryset scopes.

---

## 4. Recommended Architecture for Future

### 4.1 Short-term (Current)

- Keep Django as the sole database access layer
- Maintain application-level tenant isolation
- Continue monitoring for authorization gaps
- Document that RLS is not required for current operation

### 4.2 Medium-term (Optional Defense-in-Depth)

If desired:
1. Create `swift_salone_app` role without BYPASSRLS
2. Grant least-privilege CRUD on application tables
3. Update `DATABASE_URL` to use new role
4. Verify Django ORM works without BYPASSRLS
5. Optionally create RLS policies for defense-in-depth

### 4.3 Long-term (If Direct Client Access Added)

1. Create RLS policies on all sensitive tables
2. Grant CRUD to `anon`/`authenticated` via grants
3. Configure Supabase Auth with proper JWT claims
4. Test cross-tenant isolation at DB level

---

## 5. Architecture Decision Record

| Decision | Rationale |
|----------|-----------|
| Django-mediated access only | Frontend uses REST APIs; no direct DB access required |
| No RLS policies | No client-side database access; RLS is defense-in-depth |
| `postgres` connection works | Functionally correct; not least-privilege but operational |
| Application-level tenant isolation | Correctly implemented across all viewsets |
| 27 unit tests for isolation | Verified cross-tenant and cross-role boundaries |
| DB-backed tests blocked | No isolated test database available |
| Live JWT verification blocked | No isolated Supabase test project available |

---

## 6. Files Inspected

- `config/settings/base.py` — database and JWT configuration
- `apps/common/authentication.py` — JWT verification
- `apps/common/permissions.py` — permission classes
- All view files across 15 apps — tenant isolation implementation
- `docs/architecture/backend-architecture.md` — architecture baseline
- `docs/security/database-access-architecture-audit.md` — access path inventory

---

## 7. Recommendation

**Do not classify absence of RLS policies as an automatic integration blocker.** Current architecture (Django-mediated access) is valid and secure at the application layer. RLS is recommended for future defense-in-depth or if direct client-side database access is introduced.

**The key blockers for Integration Ready are:**
1. No isolated test database (41 DB-backed tests skipped)
2. No isolated Supabase test project (live JWT verification NOT VERIFIED)
3. Django connects as `postgres` (not least-privilege, but operational)
