# Intellectual Property Policy — Swift Salone Backend

**Product:** Swift Salone  
**Component:** Swift Salone Backend  
**Proprietary Owner:** TINKAX BILTƐK  
**Status:** Proposed policy for legal/company review. This document is not legal advice.

## 1. Purpose and scope

This policy establishes how intellectual property (IP) in the Swift Salone Backend repository and related materials is identified, owned, contributed, licensed, and protected. It applies to employees, contractors, external contributors, partners, and authorized users. It covers original source code, architecture, documentation, APIs, designs, models, data structures, build artifacts, and proprietary materials, subject to third-party rights and applicable law.

## 2. Ownership principles

- TINKAX BILTƐK owns original Swift Salone Backend code/proprietary components created by TINKAX BILTƐK or by authorized contributors who have assigned or licensed their rights to TINKAX BILTƐK.
- Repository access is not ownership. Committing code does not automatically transfer IP.
- Third-party software remains under its applicable license; TINKAX does not claim ownership of it.
- Pre-existing IP belongs to its owner unless validly assigned/licensed.
- Work created by employees within employment responsibilities is generally owned by the employer under applicable law/agreements; confirm with counsel.
- Contractors and external contributors require written assignment/license/contribution agreements where legally necessary.
- Do not assume that a contribution, commit, pull request, or repository presence grants ownership or rights.

## 3. Contribution types and requirements

| Contribution type | Ownership/permission expectation | Required documentation |
|---|---|---|
| TINKAX employee, within employment | Employer-owned under law/employment agreement | Employment/IP agreement; records |
| Independent contractor | Contractually assigned/licensed to TINKAX | Written contractor IP assignment/license/statement of work |
| External contributor | TINKAX receives necessary rights; contributor retains pre-existing IP unless assigned | Contribution/assignment/CLA or suitable DCO/license process; legal review |
| Pre-existing IP | Owner retains unless assigned/licensed | Disclosure and assignment/license/commissioning agreement |
| Third-party library/component | Under upstream license; no TINKAX ownership claim | License inventory, notices, compatibility review, SBOM |

Do not accept external contributions without confirmed rights. Use an appropriate contribution mechanism (e.g., assignment/CLA or DCO plus IP agreement) determined by legal counsel. Repository access and contributor agreements should be distinguished.

## 4. Third-party and open-source components

- Inventory direct/transitive/bundled dependencies; identify licenses, notices, obligations, and copyleft/source-code implications.
- Preserve required copyright/license/NOTICE texts and attributions.
- Do not apply the TINKAX proprietary license/notice to third-party code.
- Obtain legal review for high-risk dependencies (for example, LGPL/AGPL or other source/disclosing/copyleft terms) before distribution.
- Maintain a current SBOM/license inventory and update it when dependencies change.
- See `THIRD_PARTY_LICENSES.md` and `docs/legal/third-party-software-attribution.md`.

## 5. Confidentiality and access

Proprietary source code, architecture, technical documentation, API specifications, and confidential business information are confidential. Access must be authorized and role-based. Recommended controls include restricted repository access, MFA where available, protected main branch, reviewed pull requests, least privilege, secure credential handling, no private secrets in repositories/builds, auditing, offboarding/revocation, and developer confidentiality/employment/contractor agreements.

A proprietary license is not a complete security, confidentiality, or privacy agreement.

## 6. Records and enforcement

Maintain records of:
- Contributor agreements/assignments/licenses.
- Employee/contractor IP terms.
- Third-party license inventories/SBOMs and approvals.
- Release/ownership approvals.
- Notice/attribution compliance.
- Disputes/claims and remediation.

TINKAX may enforce its IP rights and require removal/remediation of unauthorized use or rights gaps. This policy does not create legal rights for third parties or waive existing rights.

## 7. Legal review and confirmation

Before relying on this policy as final, TINKAX BILTƐK must confirm the exact registered legal name, first publication/creation year, employment/contractor/contributor agreements, third-party license compatibility, governing law, and any required filings/notices. This document is proposed for legal review and is not legal advice.