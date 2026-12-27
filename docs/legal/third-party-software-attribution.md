# Third-Party Software Attribution — Swift Salone Backend

**Product:** Swift Salone Backend  
**Proprietary Owner:** TINKAX BILTƐK  
**Date:** 2026-12-26  
**Status:** Proposed attribution/distribution process for legal review. This is not legal advice.

## 1. Principle

TINKAX BILTƐK owns only original Swift Salone Backend components it created or has rights to. Third-party software remains under its applicable license. Attribution must preserve upstream copyright notices, license texts, and NOTICE files. The TINKAX proprietary notice must not be applied to third-party code.

## 2. Direct dependency inventory

See `THIRD_PARTY_LICENSES.md` for the current direct-dependency table. It includes Django, DRF, psycopg, PyJWT, cryptography (declared/not installed), python-dotenv, requests, django-cors-headers, drf-spectacular, pytest, and pytest-django, with license identifiers, copyright lines, obligations, and legal-review flags.

## 3. Attribution requirements by license type

- **MIT/BSD-2/BSD-3:** retain copyright notice, license text, and disclaimer; include in source/binary distributions/documentation as required; comply with no-endorsement clauses.
- **Apache-2.0:** include the Apache license, NOTICE file contents if present, and attribution; retain changes notices if required; comply with patent/ trademark clauses.
- **LGPL/AGPL/copyleft:** legal review required; determine dynamic/static linking, combined-work/object-code/source obligations, and whether the proprietary distribution model is compatible. Include required license/GPL text and notices. Do not assume the proprietary license overrides LGPL/AGPL.
- **Other/proprietary third-party:** follow the upstream agreement; preserve restrictions/attribution; legal review.

## 4. Bundled/transitive components

- Django includes bundled third-party static assets (for example, jQuery, Select2, XRegExp, GDAL/GEOS-related assets) with their own licenses; include them in a full SBOM/notice review.
- `psycopg[binary]` may bundle libpq/other components; verify bundled licenses/obligations.
- Transitive dependencies (including requests' HTTP/TLS/IDN dependencies) must be covered by a complete SBOM/license scan, not just direct dependencies.
- If vendored third-party source is added, inventory it separately and preserve its notices.

## 5. Build/distribution process

1. Pin/record dependency versions and generate an SBOM/license inventory.
2. Run a license scan and review high-risk/copyleft/bundled/transitive components.
3. Include required upstream `LICENSE`/`NOTICE`/attribution texts in distributions and documentation.
4. Keep the TINKAX proprietary notice only for original TINKAX components.
5. Obtain legal/approval sign-off for high-risk dependencies before release.
6. Record the SBOM, scan results, approvals, and distribution contents.
7. Update the inventory when dependencies/versions/builds change.

## 6. No false ownership / no removal

Do not claim TINKAX ownership of third-party code or pre-existing contributor IP. Do not remove/alter upstream copyright, license, or attribution notices. Do not use third-party names to imply endorsement. Preserve the proprietary notices for TINKAX components.

## 7. Legal review and limitations

This document is proposed for legal review. Confirm exact legal names, first publication year, contributor assignments, third-party license compatibility (especially psycopg/LGPL and bundled/transitive components), governing law, and required notices/filings. This is not legal advice.