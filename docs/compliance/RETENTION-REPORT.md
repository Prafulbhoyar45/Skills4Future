# Retention Report — RC1 (EDD §12, SIDA §14)

Retention **metadata and mechanisms** exist; **periods are [TBC OI-10]** pending Data Governance/Legal.

| Store | Mechanism | Period | Status |
|-------|-----------|--------|--------|
| Chat / messages | time-range partitions + soft/hard delete | TBC | mechanism ✅ |
| Audit logs | append-only, hash-chained, cold-archive | TBC (compliance-driven) | mechanism ✅ |
| Provider usage / retrieval logs | time-partitioned | TBC | mechanism ✅ |
| Knowledge (KB versions) | immutable; expiry dates on content | per effective/expiry | ✅ |
| Object storage (raw docs) | versioned buckets | TBC | mechanism ✅ |

**Recommendation:** ratify periods + enable automated purge (cleanup worker) before Full GO.
