# Authentication Verification Evidence

**Repository:** SWIFT_SALONE-BACKEND-Kamzy  
**Date:** 2026-12-31  
**Classification:** Investigation and design document (no production changes)

---

## 1. Current State

### Verified (PASS)

| Check | Evidence |
|-------|----------|
| Supabase project connectivity | HTTPS/TLS/DNS verified at `https://jnxogzelnzewqkagutal.supabase.co`; `/health` returns 200 "Healthy" |
| OIDC discovery | `/auth/v1/.well-known/openid-configuration` returns 200 with correct `jwks_uri` |
| JWKS key fetch | `/auth/v1/.well-known/jwks.json` returns 200 with 1 EC key (kid: `163b11cf-...`, alg: ES256) |
| Service-role access | `/auth/v1/admin/users` returns 200 with `{"users":[],"aud":"authenticated"}` |
| PostgreSQL connection | Connected to PostgreSQL 17.12 on `aws-0-eu-central-1.pooler.supabase.com:5432` with SSL |
| Algorithm selection | ES256 correctly selected from EC key type; RS256 for RSA keys |
| JWT claim validation | `exp`, `aud`, `iss`, `sub` required; UUID subject mapping verified in unit tests |
| Invalid signature rejection | Correctly produces `InvalidSignatureError` for wrong-key tokens |

### NOT VERIFIED

| Check | Reason |
|-------|--------|
| Positive live user JWT authentication | No valid Supabase user access token available without creating a production Supabase Auth user (prohibited) |
| Suspended/closed account rejection via live token | Requires valid token with suspended/closed profile |
| Expired token rejection via live token | Requires valid token to test expiry path |

---

## 2. Unit Test Results

| Test Category | Passed | Failed | Skipped |
|---------------|--------|--------|---------|
| JWT header validation | 5 | 0 | 0 |
| Token verification (mocked) | 7 | 0 | 0 |
| JWKS client caching | 2 | 0 | 0 |
| Algorithm selection (ES256) | 1 | 0 | 0 |
| DRF user throttle | 1 | 0 | 0 |
| **Total authentication** | **16** | **0** | **0** |

All 90 non-DB tests pass (including 16 authentication-related tests).

---

## 3. What Is Required for Live JWT Verification

### Preferred Approach: Isolated Supabase Test Project

| Component | Specification |
|-----------|---------------|
| Project | Separate Supabase project (non-production/staging) |
| Auth users | Test customer, driver, staff identities |
| JWT tokens | Obtained via Supabase Auth sign-in flow in test project |
| Database | Isolated PostgreSQL with test schema |
| RLS policies | Test policies mirroring production design |

### Verification Steps

```
Step 1: Create isolated Supabase test project
Step 2: Create test auth users (customer, driver, staff)
Step 3: Obtain valid user access token via test sign-in
Step 4: Positive JWT verification through Django API endpoint
Step 5: Test suspended/closed account rejection
Step 6: Test expired token rejection
Step 7: Test wrong-audience token rejection
```

### What Must NOT Be Done

- Do not create a production Super Administrator for testing
- Do not use the production setup endpoint for testing
- Do not paste credentials or access tokens into chat or reports
- Do not verify against production Supabase with test identities
- Do not manufacture tokens signed with non-Supabase keys

---

## 4. Files Inspected

- `apps/common/authentication.py` — JWT verification implementation
- `tests/test_authentication.py` — existing mocked tests (16 tests, all passing)
- `config/settings/base.py` — JWT issuer/audience configuration
- Live Supabase project — connectivity, JWKS, service-role, PostgreSQL verified

---

## 5. Recommendation

Establish an isolated Supabase test project for positive JWT verification. Until then, live authentication remains **NOT VERIFIED** at the integration level, though all unit tests pass and the pipeline is verified to correctly reject invalid tokens.
