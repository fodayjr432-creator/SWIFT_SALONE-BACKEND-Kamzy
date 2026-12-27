# Post-C2 Backup and Recovery Verification

**Product:** Swift Salone  
**Component:** Swift Salone Backend  
**Date:** 2026-12-26  
**Stage:** After C2 authorization/mutation hardening; before C3/C4 structural work  
**Result:** **PASS**

## 1. Archive

- Archive: `C:\Users\1\AppData\Local\Temp\kilo\swift-salone-backup-post-c2-20261226T225933Z.zip`
- Size: 293,150 bytes
- Included files: 230
- Manifest: `C:\Users\1\AppData\Local\Temp\kilo\post-c2-backup-manifest.json`
- Created UTC: 2026-12-26T22:59:33Z

## 2. Scope

Included:

- `manage.py`, `requirements.txt`, `pyproject.toml`, `.env.example`, `.gitignore`
- `README.md`, `LICENSE`, `COPYRIGHT`, `NOTICE`, `THIRD_PARTY_LICENSES.md`
- `apps/`, `config/`, `api/`, `tests/`, `docs/`

Excluded:

- Real `.env`/secrets/credentials (only `.env.example` is included)
- `__pycache__`, `.pytest_cache`, `.git` metadata, `*.pyc`, `*.pyo`, `*.log`, SQLite databases
- Runtime caches/generated artifacts

The archive was created outside the active project directory under the pre-approved temporary work area after C2 code/tests/docs were in place.

## 3. Verification

- Archive opened successfully with `zipfile`.
- Archive member set exactly matches the selected source file set: 230/230.
- Every included file was SHA-256 and size checked against the source: all matched.
- Key-file hashes were recorded in the manifest and checked after archive creation.
- No archive member set mismatch, hash mismatch, or size mismatch was reported.

Key files at backup time:

| File | SHA-256 |
|---|---|
| `manage.py` | `e20f74e1185bd6cca382f62e791ff4061421fde75e24d8cee4c24222eec2faa9` |
| `requirements.txt` | `5c6fa3cb1c69e38d5306c9bae5ab0ebdd598c44e8179d3fdffdc9161d601a718` |
| `README.md` | `e3328af680372d62f95d3839eaab6cc0da6131cf045e8025033adc04f03da032` |
| `LICENSE` | `95a6d8c9c008310e454a95969b354b5d913e2c4835b94179a271aa5a8a0cf7fd` |
| `apps/bookings/api/views.py` | `2d7c92309fc598032352288f035e7d4b1c4bafd55144e9353980df6a6a494532` |
| `apps/customers/api/views.py` | `4fea1e257ac4138d553af83582d5b156284d090d29dd513783bbdd2c21e43651` |
| `apps/organizations/api/views.py` | `9a706bde2f86cd5f9dcd290bfbbb8a90c3909f05be56f68fd39b02176afc910d` |
| `apps/common/permissions.py` | `f2a4fbbdb3f82ca390bfa39873fb2dc58468db094c5458fbc1f9d8821eb51a56` |
| `apps/deliveries/api/views.py` | `7f74c3ac9593d5ccf6f92a8d0f0b96f2ed93ee0123de907e4cbe767b355226da` |
| `tests/test_new_workflows.py` | `9f493e6828d3ac58198f46121fd968c1b5e9121384b115134ac70f9602c4267c` |
| `tests/test_permissions.py` | `3d7538a559c10e05c079a899b82eda209bfef6bea75b19058edd86a131aecf90` |
| `docs/reports/c2-hardening-verification.md` | `8932f91117ba59aea1f3495ce922f928c1a43ebd1f100079454c5b695f89735a` |
| `docs/reports/legal-review-status.md` | `29fa5f726b7ecaf0354cdb3a8e3a2b1722218a39f109de34b21dbacc0e596ea2` |

## 4. Relationship to the pre-C2 archive

- Pre-C2 archive: `swift-salone-backup-pre-c2-20261226T221701Z.zip` (227 files, 283,199 bytes, all hashes matched).
- Post-C2 archive: 230 files, 293,150 bytes, includes C2 code/tests/docs and the new verification/legal reports.
- Use the post-C2 archive as the recovery point for C3/C4 structural work. Use the pre-C2 archive only for rolling back C2 itself.
- Both are file archives, not Git commits; Git CLI remains unavailable.

## 5. Limitations

- Documentation note: `docs/reports/c2-hardening-verification.md` was updated after this archive to add the current recovery-point section. The archived copy is the pre-update version; the code/test snapshot is unchanged.
- No Git metadata/VCS checkpoint; no branch/commit/history.
- No live database data, Supabase state, environment secrets, or runtime caches.
- Restore should be validated in a non-production location before relying on it for a destructive operation.
- Any changes after this archive require a new recovery point before major restructuring or C4 façade work.

## 6. Next action

Proceed with C3/C4 only after a fresh backup if the working tree changes again. Create a new archive before destructive operations or major façade work, and record its path/hash in a new verification report.