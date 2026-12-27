# Legal Review Status — Swift Salone Backend

**Product:** Swift Salone (TINKAX BILTƐK)  
**Component:** Swift Salone Backend  
**Date:** 2026-12-26  
**Status:** **Draft-only for legal review. Not legal advice and not final enforceable commercial terms.**

## 1. Documents in place

- `LICENSE` — proposed proprietary terms and restrictions.
- `COPYRIGHT` — ownership/copyright notice.
- `NOTICE` — proprietary/confidentiality and third-party attribution notice.
- `THIRD_PARTY_LICENSES.md` — direct-dependency inventory, obligations, and legal-review flags.
- `docs/legal/proprietary-software-ownership.md` — ownership, contributions, confidentiality, and distribution framework.
- `docs/legal/software-license-terms.md` — plain-language summary of the proposed license.
- `docs/legal/intellectual-property-policy.md` — IP/contribution/assignment policy.
- `docs/legal/third-party-software-attribution.md` — attribution/distribution process.
- `docs/legal/source-code-notice-strategy.md` — header/notice strategy.
- `docs/legal/licensing-implementation-report.md` — licensing implementation and verification status.

The framework is intentionally limited to original TINKAX BILTƐK components. It does not claim ownership of third-party code, pre-existing contributor IP, or any registered trademark/patent/copyright/address/registration status.

## 2. Direct-dependency and license status

The direct-dependency inventory covers Django, DRF, psycopg, PyJWT, cryptography, python-dotenv, requests, django-cors-headers, drf-spectacular, pytest, and pytest-django. Key legal-review flags:

- **psycopg / psycopg[binary] — LGPL-3.0-only:** highest-priority review. Confirm dynamic-linking/combined-work treatment, object-code/source obligations, bundled libpq/components, and compatibility with the proprietary distribution model.
- **cryptography — declared but not installed in the audit environment:** verify target availability and the exact Apache-2.0 OR BSD-3-Clause distribution/notice terms. It is required for PyJWT RS256 verification.
- **Transitive/bundled components:** not fully inventoried. Django bundled assets, psycopg binary components, and transitive dependencies require a complete SBOM/license scan before distribution.
- **No vendored third-party source** was found; no third-party source files were modified.
- Source headers: 9 of 89 Python files currently carry the proposed two-line proprietary header. The remaining core files are queued for a staged header rollout; this is supplemental to `LICENSE`/`COPYRIGHT`, not a substitute for them. No third-party/vendored files should be stamped.

A full SBOM/license scan, including transitive and bundled components, is still required. The existing inventory is not a substitute for one.

## 3. Confirmations required before final terms

1. Exact registered legal name and any distinction from TINKAX BILTƐK; corporate registration/address if required (not invented).
2. First publication/creation year and any year range (2026 is the current year).
3. Ownership/assignment records for employees, contractors, and external contributors; pre-existing IP disclosures.
4. Third-party license compatibility and obligations, especially psycopg/LGPL, cryptography availability, bundled/transitive components, and the distribution model.
5. Governing law, dispute resolution, required notices/filings, and any trademark/patent positions (none asserted).
6. Whether a CLA/DCO/assignment/contribution process is required and how external contributions are accepted.
7. Final legal/company review and approval of the framework as enforceable commercial terms.

Until these are confirmed, the documents remain draft-only and must not be presented as final enforceable terms.

## 4. Verification performed

- `python -m compileall -q apps config api tests` → clean.
- `python manage.py check` → 0 issues.
- `python manage.py makemigrations --check --dry-run` → no changes detected.
- Full suite with `RUN_DB_TESTS=1` on disposable PostgreSQL → **96 passed, 0 failed**.
- No production database change, deployment, merge, commit, push, or security sign-off.

## 5. Recommended next steps

1. Complete legal/company review and confirm the items in section 3.
2. Run a full SBOM/license scan (transitive/bundled) and update `THIRD_PARTY_LICENSES.md`.
3. Record employee/contractor/contributor IP agreements and pre-existing IP disclosures.
4. Stage the source-header rollout for remaining core files after legal/tooling review; preserve third-party notices.
5. Finalize the copyright year/legal name and governing-law terms, then update `LICENSE`, `COPYRIGHT`, `NOTICE`, and the related docs.
6. Re-run the full suite and verification checks after any final wording/header changes.

No final enforceable license should be published or relied upon until steps 1-3 are complete and legal approval is recorded.