# scripts/

Developer & ops automation (SIDA §15).

| Script | Purpose | Platform |
|--------|---------|----------|
| `bootstrap.ps1` | One-command dev setup | Windows (PowerShell) |
| `bootstrap.sh` | One-command dev setup | macOS / Linux |

More scripts (seed, ingest, reindex, arch-check) are added in later phases — see
`docs/dependency-policy.md` and the architecture guides. The `arch-check` script
(dependency-cycle fitness test, LLD §8) is wired into CI in the Backend phase.

All scripts are idempotent and safe to re-run.
