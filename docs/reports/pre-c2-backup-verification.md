# Pre-C2 Backup and Recovery Verification

**Product:** Swift Salone  
**Component:** Swift Salone Backend  
**Date:** 2026-12-26  
**Stage:** Before Phase C2 authorization/mutation hardening  
**Result:** **PASS**

## 1. Archive

- Archive: `C:\Users\1\AppData\Local\Temp\kilo\swift-salone-backup-pre-c2-20261226T221701Z.zip`
- Size: 283,199 bytes
- Included files: 227
- Manifest: `C:\Users\1\AppData\Local\Temp\kilo\pre-c2-backup-manifest.json`
- Created UTC: 2026-12-26T22:17:01Z

## 2. Scope

Included:

- `manage.py`, `requirements.txt`, `pyproject.toml`, `.env.example`, `.gitignore`
- `README.md`, `LICENSE`, `COPYRIGHT`, `NOTICE`, `THIRD_PARTY_LICENSES.md`
- `apps/`, `config/`, `api/`, `tests/`, `docs/`

Excluded:

- Real `.env`/secrets/credentials (only `.env.example` is included)
- `__pycache__`, `.pytest_cache`, `.git` metadata, `*.pyc`, `*.pyo`, `*.log`, SQLite databases
- Any runtime caches or generated artifacts

The archive was created outside the active project directory under the pre-approved temporary work area. It was created before C2 code changes.

## 3. Verification

- Archive opened successfully with `zipfile`.
- Archive member set exactly matches the selected source file set: 227/227.
- Every included file was SHA-256 and size checked against the source: all matched.
- Key-file hashes were recorded in the manifest and checked again after archive creation.
- No archive member set mismatch, hash mismatch, or size mismatch was reported.

Key files at backup time:

| File | SHA-256 |
|---|---|
| `manage.py` | `e20f74e1185bd6cca382f62e791ff4061421fde75e24d8cee4c24222eec2faa9` |
| `requirements.txt` | `5c6fa3cb1c69e38d5306c9bae5ab0ebdd598c44e8179d3fdffdc9161d601a718` |
| `README.md` | `e3328af680372d62f95d3839eaab6cc0da6131cf045e8025033adc04f03da032` |
| `LICENSE` | `95a6d8c9c008310e454a95969b354b5d913e2c4835b94179a271aa5a8a0cf7fd` |
| `COPYRIGHT` | `e7c438a8fdadb32dd4312b33cc568f05336a0c61583c64fd8127e86e07ad772c` |
| `NOTICE` | `1b9efdcfcd31a038c0c1326f12b3b46eb409330a028137f8330abcbf6bb3f29d` |
| `THIRD_PARTY_LICENSES.md` | `884c7277eb602166052427dea0d2d0398d5e627601d8bdde0d0bf3ccf73ce634` |
| `apps/bookings/api/views.py` | `329f30c4fbcbb39363dc1ccee5c048b555892db9a5ff0436fbbab54adc4706c0` |
| `apps/customers/api/views.py` | `0fdd0480b88ab1390dc8e428d3c255310f6650b48508e3ee9b3dd79cc3cd1ecf` |
| `apps/organizations/api/views.py` | `a5776c2ea9ecf69616bfa6251e8e91e487be53eb36965dea6b0694b312d594a9` |
| `apps/common/permissions.py` | `aee831dd438d05b746ffe9d5ed69029ab3daeb3ecc424e9a903149dc5e95bd9e` |

## 4. Relationship to the C1 backup

The C1 archive remains a historical recovery point: `swift-salone-backup-20261226T220007Z.zip` (478,504 bytes, 216/216 files, 16/16 key hashes matched). This pre-C2 archive is the current recovery point for C2 work and includes the later documentation/licensing state. The C1 report remains valid for its own date and scope.

## 5. Limitations

- Git CLI is unavailable; this is a file/archive backup, not a Git branch, commit, or recoverable VCS checkpoint.
- The archive does not include live database data, Supabase state, environment secrets, or generated runtime caches.
- Restore should be validated in a non-production location before relying on it for a destructive operation.
- Any code changes made after this backup require a new recovery point before major restructuring or C4 façade work.

## 6. Next action

Use this archive as the rollback point for the approved C2 work. Create a fresh backup before C3/C4 structural changes unless a new approved recovery point is recorded.