# Licensing Implementation Report — Swift Salone Backend

**Product:** Swift Salone  
**Component:** Swift Salone Backend  
**Proprietary Owner:** TINKAX BILTƐK  
**Date:** 2026-12-26  
**Status:** Proposed implementation for legal/company review. The license/framework is not final or enforceable until approved. No commit, push, merge, deploy, or production change was made.

## 1. Audit scope and method

Inspected the repository root, `LICENSE`, `README.md`, documentation, source files, dependency manifests, installed package metadata, and available third-party license/NOTICE files. Searched for existing copyright/license/notice files and vendored/third-party source directories.

Findings:
- The existing `LICENSE` was a short proprietary/confidential notice naming "Swift Salone" rather than TINKAX BILTƐK, without a complete restrictions list, third-party carve-out, or legal-review status.
- No `COPYRIGHT`, `NOTICE`, `THIRD_PARTY_LICENSES.md`, or `docs/legal/` files existed.
- No source-code headers or SPDX notices were found.
- No vendored third-party source directories were found, and no third-party source files were modified.
- Direct dependencies and installed metadata were inventoried. `cryptography` is declared in `requirements.txt` but was not installed in the audit environment. Transitive/bundled components were not fully inventoried.
- No company registration details, contributor agreements, assignment records, or legal ownership verification were available.

## 2. Changes made

Files created/updated:
- `LICENSE` — comprehensive proposed proprietary license with ownership, 10 restrictions, third-party carve-out, confidentiality, no-warranty/limitation, termination, reservation of rights, legal-review/confirmation, and no-registration/other-claims language.
- `COPYRIGHT` — consistent TINKAX BILTƐK ownership/copyright notice and limitations.
- `NOTICE` — proprietary/confidentiality and third-party attribution notice.
- `THIRD_PARTY_LICENSES.md` — direct-dependency inventory, copyright/notice lines, obligations, bundled/transitive notes, attribution process, and legal-review flags.
- `docs/legal/proprietary-software-ownership.md` — ownership identity, owned vs third-party/pre-existing IP, contributions, confidentiality/access, license implementation, and legal-review checklist.
- `docs/legal/software-license-terms.md` — plain-language summary/implementation guide cross-referenced to root `LICENSE`.
- `docs/legal/intellectual-property-policy.md` — employee/contractor/external-contributor/pre-existing-IP/third-party contribution requirements and records.
- `docs/legal/third-party-software-attribution.md` — attribution requirements, bundled/transitive handling, build/distribution process, and no-false-ownership rule.
- `docs/legal/source-code-notice-strategy.md` — header/notice strategy for core/new/modified proprietary source and exclusions for third-party/generated files.
- `README.md` — proprietary ownership/license section with the requested wording, third-party carve-out, legal-review/confirmation, and source-notice strategy link.
- `docs/README.md` — added section 20 and source-notice-strategy link.
- `docs/architecture/backend-architecture.md` and `docs/integrations/api-reference.md` — consistent proprietary notices.
- Source headers added to core/new/modified files: `manage.py`, `config/settings/base.py`, `apps/common/authentication.py`, `apps/common/permissions.py`, `apps/bookings/api/views.py`, `apps/trips/api/views.py`, `apps/deliveries/api/views.py`, `apps/payments/api/views.py`, and `apps/organizations/api/views.py`.

No application logic, API behavior, database architecture, service structure, tests, dependencies, or existing functionality were changed for this licensing task.

## 3. Third-party summary

Direct dependencies inventoried: Django 5.2.19 (BSD-3-Clause), DRF 3.16.1 (BSD-3-Clause per license text), psycopg 3.3.10 (LGPL-3.0-only), PyJWT 2.15.1 (MIT), cryptography (declared, not installed; Apache-2.0 OR BSD-3-Clause per upstream), python-dotenv 1.2.4 (BSD-3-Clause), requests 2.34.2 (Apache-2.0), django-cors-headers 4.9.0 (MIT), drf-spectacular 0.30.0 (BSD-3-Clause), pytest 9.2.0 (MIT), and pytest-django 4.14.0 (BSD-3-Clause).

Flags:
- **psycopg/LGPL-3.0-only:** highest-priority legal review, including `psycopg[binary]` bundled components (possibly libpq) and distribution/combined-work obligations.
- **cryptography:** declared but not installed; verify availability/license for PyJWT RS256 verification.
- **Bundled/transitive:** Django bundled assets, psycopg binary components, and transitive dependencies require a full SBOM/license scan.
- No copyleft/source-disclosing dependency was identified among the direct inventory besides psycopg's LGPL; verify transitive/bundled components before release.
- No TINKAX ownership is claimed for third-party code.

## 4. Legal/company items requiring confirmation

1. Exact registered legal name versus TINKAX BILTƐK, and any legal address/registration details (not invented).
2. First publication/creation year and appropriate year range (2026 is the current year).
3. Employee/contractor/external-contributor IP assignments/agreements and pre-existing IP disclosures.
4. Third-party license compatibility and obligations, especially psycopg/LGPL, cryptography availability, bundled/transitive components, and distribution model.
5. Governing law, dispute resolution, required notices/filings, and any trademark/patent positions (none asserted).
6. Whether a CLA/DCO/assignment process is required and how external contributions are accepted.
7. Final review/approval of this framework as enforceable commercial terms.

## 5. Verification and current status

- Root `LICENSE` contains actual proposed proprietary terms, not only a copyright statement.
- Ownership notices are consistent in `COPYRIGHT`, `NOTICE`, root `README.md`, `docs/README.md`, key architecture/API docs, and core source headers.
- Third-party inventory identifies direct dependencies, attribution/obligations, bundled/transitive gaps, and legal-review flags.
- C2 authorization/mutation hardening intentionally changed application permissions/actions and added five regression tests; C3 extracted booking services; C4 added a customer_mobile integration façade. Domain models, URLs, and the unmanaged schema were unchanged. Verification after C4: `python -m compileall` clean; `manage.py check` 0 issues; `makemigrations --check` no changes; full suite `96 passed, 0 failed` with the disposable PostgreSQL test environment.
- This report and the licensing documents are proposed for legal review; they do not constitute legal advice or a final enforceability opinion.
- No commit, push, merge, deploy, production database change, or security sign-off was performed. Git CLI is unavailable in this environment.

## 6. Recommended next steps

1. Legal/company review and confirmation of the items in section 4.
2. Complete a full SBOM/license scan, including transitive/bundled components, and update `THIRD_PARTY_LICENSES.md`.
3. Obtain/record contributor and contractor IP agreements; update the IP policy/process as needed.
4. Finalize the license year/legal name and any governing-law/dispute terms.
5. Approve publication/release only after legal sign-off; then add the approved final wording and distribution notices.