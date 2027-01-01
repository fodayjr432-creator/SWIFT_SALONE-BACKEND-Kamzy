# Authentication Verification Strategy

**Repository:** SWIFT_SALONE-BACKEND-Kamzy  
**Date:** 2026-12-31  
**Classification:** Investigation and design document (no production changes)

---

## 1. Current State

Live Supabase JWT verification has been **partially verified**:
- JWKS endpoint reachable via OIDC discovery (returns 1 ES256 signing key)
- JWT verification pipeline works (algorithm selection from key type, claim validation)
- Invalid signatures correctly rejected (`InvalidSignatureError`)
- Service-role key can access Supabase Admin API

**Not yet verified:** Positive authentication with a **valid Supabase-issued user access token**. No test user token is available without creating a production Supabase Auth user (prohibited).

---

## 2. Verification Options (Ranked)

### Option A: Isolated Supabase Test Project (Preferred)

Create a separate Supabase project exclusively for testing:

| Component | Specification |
|-----------|---------------|
| Project | New Supabase project (non-production) |
| Auth users | Test customers, drivers, staff created via Supabase Auth |
| JWT tokens | Obtained via Supabase Auth sign-in flow in test |
| Database | Isolated PostgreSQL with test schema |
| RLS policies | Test policies mirroring production design |
| API keys | Separate anon and service-role keys |

**Advantages:** Complete isolation, no production risk, full control over test identities.

**Disadvantages:** Requires creating a new Supabase project (infrastructure cost).

### Option B: Controlled Non-Production Test Identity

Use an existing non-production Supabase project (staging/development):

| Component | Specification |
|-----------|---------------|
| Project | Existing staging Supabase project |
| Auth users | Pre-existing test identities |
| JWT tokens | Obtained via test sign-in flow |
| Database | Staging database (isolated from production) |

**Advantages:** No new infrastructure required.

**Disadvantages:** Depends on availability of staging project and test identities.

### Option C: Mock-Based Verification (Current)

Already implemented in `tests/test_authentication.py`:

- Mocks `PyJWKClient.get_signing_key_from_jwt()`
- Mocks `jwt.decode()`
- Verifies algorithm selection, claim requirements, profile mapping

**Advantages:** No external dependencies, fast, safe.

**Disadvantages:** Does not verify actual Supabase connectivity or real JWT signatures.

---

## 3. Recommended Verification Sequence

```
Step 1: Mock-based unit tests (DONE - 90 passed)
Step 2: Isolated Supabase test project with test auth user
Step 3: Obtain valid user access token via test sign-in
Step 4: Positive JWT verification through Django API endpoint
Step 5: Test suspended/closed account rejection
Step 6: Test expired token rejection
Step 7: Test wrong-audience token rejection
```

---

## 4. What Must NOT Be Done

- Do not create a production Super Administrator for testing
- Do not use the first Super Administrator setup endpoint as a test
- Do not paste credentials or access tokens into chat or reports
- Do not verify against production Supabase with test identities
- Do not manufacture tokens or sign them with non-Supabase keys for "positive" verification

---

## 5. Test Claims to Verify

When a valid test token is available, verify:

| Claim | Test |
|-------|------|
| Signature | Token verifies against Supabase JWKS signing key |
| Algorithm | ES256 (or RS256) matches key type |
| Issuer | `SUPABASE_JWT_ISSUER` matches token `iss` |
| Audience | `SUPABASE_JWT_AUDIENCE` matches token `aud` |
| Expiration | Token not expired; expired token rejected |
| Subject | `sub` is a valid UUID mapping to `UserProfile.auth_user_id` |
| Account status | Suspended/closed profiles rejected |
| Profile not found | Unknown `sub` rejected |

---

## 6. Files Inspected

- `apps/common/authentication.py` — JWT verification implementation
- `tests/test_authentication.py` — existing mocked tests
- `config/settings/base.py` — JWT issuer/audience configuration

---

## 7. Recommendation

**Establish an isolated Supabase test project** for positive JWT verification. Until then, authentication remains "NOT VERIFIED" at the live integration level, though all unit tests pass and the pipeline is verified to correctly reject invalid tokens.
