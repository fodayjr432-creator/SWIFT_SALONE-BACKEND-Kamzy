# Source-Code Copyright Notice Strategy — Swift Salone Backend

**Product:** Swift Salone  
**Component:** Swift Salone Backend  
**Proprietary Owner:** TINKAX BILTƐK  
**Status:** Proposed strategy for legal review.

## 1. Ownership and coverage

Original Swift Salone Backend source code, architecture, APIs, and proprietary documentation are owned by TINKAX BILTƐK or by authorized contributors who have assigned/licensed their rights to TINKAX BILTƐK. All original source is proprietary and confidential and is covered by root `LICENSE`/`COPYRIGHT`, regardless of whether an individual file carries a header.

Third-party source, libraries, and bundled assets are not owned by TINKAX and must retain their upstream notices/licenses. Do not apply the TINKAX proprietary header to third-party code.

## 2. Header strategy

- Add a concise header to core/new/modified proprietary source files, for example:
  ```python
  # Copyright © 2026 TINKAX BILTƐK. All Rights Reserved.
  # Swift Salone Backend - Proprietary and Confidential. See LICENSE.
  ```
- Core entry points, settings, authentication/authorization, and primary API/business logic files are appropriate for headers. New files should include the header unless legal/tooling determines a centralized approach is preferred.
- Headers are supplemental to `LICENSE`/`COPYRIGHT`; they are not a substitute for the license or third-party notices.
- Do not add headers to generated/vendored third-party files. Preserve upstream notices there.
- If a file is a generated artifact or third-party vendored code, follow the upstream license/notice and do not stamp it with TINKAX ownership.

## 3. Build/distribution and records

- Include `LICENSE`, `COPYRIGHT`, `NOTICE`, and `THIRD_PARTY_LICENSES.md` in source/binary distributions as appropriate.
- Preserve third-party license/NOTICE texts/attributions; include an SBOM/license inventory for releases.
- Record header/notice decisions and any exceptions in the legal/licensing review.
- Update headers/year ranges when the copyright year/first publication/legal name is confirmed.

## 4. Legal review

This strategy is proposed for legal review. Confirm the exact registered legal name, first publication/creation year, contributor assignments/agreements, third-party compatibility, and required notices before treating it as final enforceable practice.