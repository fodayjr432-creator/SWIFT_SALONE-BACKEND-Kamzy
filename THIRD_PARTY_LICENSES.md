# Third-Party Software Licensing Inventory

**Product:** Swift Salone Backend  
**Proprietary Owner:** TINKAX BILTƐK  
**Date:** 2026-12-26  
**Status:** Proposed for legal review. This is a direct-dependency inventory, not legal advice or a substitute for a full software bill of materials (SBOM)/license scan.

## 1. Scope and ownership

TINKAX BILTƐK owns only the original Swift Salone Backend code and proprietary components it created or has rights to. Third-party libraries, frameworks, packages, and bundled assets remain under their applicable licenses. The proprietary LICENSE does not claim ownership of third-party code.

This review inspected `requirements.txt`, installed package metadata, and available upstream `LICENSE`/`NOTICE` files. No vendored third-party source directories were found, and no third-party source files were modified. Direct dependencies were audited. Transitive and bundled components are noted but not fully inventoried; a complete SBOM/license scan is required before distribution.

## 2. Direct dependency inventory

| Package | Version | License | Copyright/notice identified | Required attribution/obligations | Legal review |
|---|---|---|---|---|---|
| Django | 5.2.19 | BSD-3-Clause | Copyright (c) Django Software Foundation and individual contributors. | Retain copyright, license, and disclaimer; do not use Django names to endorse derived products without permission. | Low |
| djangorestframework | 3.16.1 | BSD-3-Clause (per license text; metadata says "BSD") | Copyright (c) 2011-present, Encode OSS Ltd. | Retain copyright/license/disclaimer; no endorsement. | Low |
| psycopg (including `psycopg[binary]`) | 3.3.10 | LGPL-3.0-only | GNU Lesser General Public License v3; Copyright (C) 2007 Free Software Foundation, Inc. | LGPL v3 obligations for the library/combined work; include license/GPL text and provide required notices where applicable. The `binary` extra may bundle libpq/other components; verify bundled components. | **High — legal review** |
| PyJWT | 2.15.1 | MIT | Copyright (c) 2015-2022 José Padilla. | Include copyright and permission notice in distributions/source. | Low |
| cryptography | Declared `>=42,<45`; not installed in the audit environment | Apache-2.0 OR BSD-3-Clause (upstream dual license; verify exact distribution) | Not extracted because the package was not installed. | Verify installed version and license; required for PyJWT RS256 verification. | Medium/operations |
| python-dotenv | 1.2.4 | BSD-3-Clause | Copyright (c) 2014, Saurabh Kumar (python-dotenv); 2013, Ted Tieken (django-dotenv-rw); 2013, Jacob Kaplan-Moss (django-dotenv). | Retain copyright/license/disclaimer. | Low |
| requests | 2.34.2 | Apache-2.0 | Copyright 2019 Kenneth Reitz; upstream `NOTICE` present. | Include Apache license and NOTICE/attribution; retain notices. | Low |
| django-cors-headers | 4.9.0 | MIT | MIT License; Copyright (c) 2017 Otto Yiu and other contributors. | Include copyright/permission notice. | Low |
| drf-spectacular | 0.30.0 | BSD-3-Clause | Copyright (c) 2011-present, Encode OSS Ltd.; 2019-2021, T. Franzel / Cashlink Technologies GmbH; 2021-present, T. Franzel. | Retain copyright/license/disclaimer. | Low |
| pytest | 9.2.0 | MIT | Copyright (c) 2004 Holger Krekel and others. | Include copyright/permission notice; test-only dependency. | Low |
| pytest-django | 4.14.0 | BSD-3-Clause | Copyright (c) 2015-2018, pytest-django authors (see AUTHORS); fork of pytest_django by Ben Firshman, Copyright (c) 2009. | Include copyright/license/disclaimer; test-only dependency. | Low |

## 3. Bundled and transitive components

- Django's distribution includes bundled third-party static/third-party assets (for example, jQuery, Select2, XRegExp, and GDAL/GEOS-related assets) under their own licenses. These are not separate direct dependencies in `requirements.txt`; they must be covered by a full SBOM/license scan and notices retained.
- `psycopg[binary]` may bundle libpq or other components with separate licenses. Verify the exact binary contents and obligations for the deployed build.
- Transitive dependencies (including requests' HTTP/TLS/IDN dependencies and other package dependencies) were not fully inventoried. Run a complete dependency/SBOM license scan before distribution.
- No vendored third-party source code was found in the repository. If any is added later, inventory it separately and do not apply the TINKAX proprietary notice to it.

## 4. Attribution and notice preservation

- Preserve upstream copyright notices, license texts, and `NOTICE` files in source distributions, binaries, documentation, and product materials as required by each license.
- Include this inventory and the applicable license texts/attributions in distributions; this document is an inventory, not a substitute for the full upstream licenses.
- Do not apply the TINKAX BILTƐK proprietary copyright/ownership notice to third-party code. Proprietary notices apply only to original TINKAX BILTƐK components.
- Use a release/build process that generates or verifies a license/SBOM report, includes required notices, and records dependency versions/license determinations.
- Update this inventory whenever dependencies, versions, bundled components, or distribution models change.

## 5. Legal-review flags

1. **psycopg LGPL-3.0-only:** confirm dynamic-linking/combined-work treatment, object-code/source obligations, `psycopg[binary]` bundled components (possibly libpq), and compatibility with the proprietary license. This is the highest-priority third-party legal review.
2. **cryptography not installed:** verify that the declared dependency is available in the target environment and that its license (Apache-2.0 OR BSD-3-Clause) and copyright/notice requirements are satisfied.
3. **Transitive/bundled components:** complete an SBOM/license scan; identify any copyleft, source-disclosing, or otherwise non-proprietary obligations.
4. **License compatibility:** confirm that the proprietary license and TINKAX distribution model are compatible with each third-party license, especially LGPL and any attribution/endorsement restrictions.
5. **Trademark/name/endorsement:** comply with no-endorsement clauses; do not imply TINKAX endorsement of third-party products or vice versa.
6. **No false ownership:** do not claim TINKAX ownership of third-party code or pre-existing contributor IP.

## 6. Evidence and limitations

Sources: `requirements.txt`, installed package metadata, and upstream license/NOTICE files as of 2026-12-26. License identifiers were taken from distribution metadata/upstream texts; some metadata fields are abbreviated (for example, "BSD"). Verify exact license texts and copyright lines against the pinned/upstream artifacts at release.

This document is not legal advice. Legal review is required before treating these determinations as final, especially for psycopg/LGPL, cryptography availability, transitive dependencies, and the proprietary/proprietary-third-party boundary.