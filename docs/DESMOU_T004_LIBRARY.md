# DESMOU-T004 — SQLite private library

Candidate 0.4.0, branch lab-desmou-0.4.0-library. Parent d0b6d59e4539b2fff09514315078f1d72174eacb (T003 foundation CI 45842218867 and source replay 45842218904 passed). See DESMOU_T003_SOURCE_REPLAY.md for the source reconciliation. No main merge.

## Implemented

- Standard-library SQLite, OS-specific per-user workspace, private library.sqlite3, separate designated cache/portable/community paths; only private storage created. No networking or publication code.
- Schema version 2 with application ID, transactional migrations from empty/v1, WAL, foreign keys, bounded writes, optimistic revision checks, append-only history, tombstones, no-op detection, atomic batches. RevisionConflict requires explicit caller resolution.
- Typed private records: selected courses, exam observations and separate personal overrides, study plans/tasks, notes/drafts, problem/topic progress, collections, tags, favorites with pinned source revision and many-to-many membership, named view layouts, preferences, per-observation reminder offsets. Canonical-reference identifiers are not independent proof of course identity; unresolved references remain distinct.
- Portable v1 snapshots validated by existing contract, staged in private database, duplicate/content and parent conflicts detected, explicit acceptance advances a snapshot head only. No automatic application to personal records, deletion, merge or publication.
- SQLite online backup, integrity and foreign-key checks, schema object allowlist, atomic rename; restore to a new nonexisting workspace, never overwrite original. Trusted local backups only; not an untrusted SQLite import validator.

## Evidence and limits

Local targeted Python suite: 12 library tests plus one catalogue conflict regression, all passed. Synthetic tests cover concurrent stale writes, rollback, simulated SQLite disk exhaustion via page limit, migration failure, portable conflict, private scope isolation, backup/restore, unexpected view and symlink checks. Full cross-platform suite and exact HEAD CI still required. No real private inputs used. Existing checker must pass on all outgoing files; CI checks committed tree.

No full dock tree or monitor clamping yet; views support distinct IDs, document IDs, groups, visibility, page, zoom, geometry. Recommendations: selection/progress/preferences foundation only; no ranking or ratings transport. Reminders: preferences only, no alarm or calendar integration. No GUI, mobile, forum, managed binary blob storage, public sync, actual export/merge UI or community contributions. POSIX creation modes are restrictive; no encryption or Windows ACL guarantee. Backup covers SQLite data, not external files; no automatic cleanup of incomplete new restore on failure. Schema allowlist checks object names/types, not all SQL definitions. Local full checkout unavailable in this chat; targeted code tested locally, entire tree in CI.

## Optimization / next gates

OPT-004: benchmark Library.apply, favorites, history and backup on synthetic 100/1k/10k records, p50/p95 write/query latency, contention, WAL growth and backup size; preserve atomicity and private isolation. Review connection overhead, bounded writer scheduling, retention/compaction and recovery under interruption with Opus/Fable later. No measured performance claims. OPT-015: preserve provenance and unresolved course identifiers across T005 source updates. T006-A/B: complete validated docking state, planner UI, export selection/preview and explicit import merge; T008-T010 ratings and T011 Forum remain deferred. T005 starts only after T004 certification and separate user instruction. Main stays at v0.2.0 unless explicitly authorized.
