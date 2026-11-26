# T003 source reconciliation and live replay — 26 November 2026

## Scope and evidence

Read-only recheck of the three pinned source commits/tree/blob IDs in DESMOU_T003_CATALOGUE. Historical official guide 2024-25 printed pp. 45-62 and current official guide 2025-26 pp. 47-64. The current guide/Flow Map comparison in DESMOU_T003_CATALOGUE is retained; this review adds the previously open historical elective comparison. This is an audit of course table entries, not a reconstruction of all historical curricula, official exam announcements, credits or course offerings in 2026-27. No upstream PDF, full source table, personal data or upstream code copied into this repo.

- Historical guide: https://www.ece.ntua.gr/api/files/display?filename=odhgosspoudwn2425-2.pdf&itemId=8362f832-c63e-11f0-96dc-000c296d8b20&type=documents
- Current guide: https://www.ece.ntua.gr/api/files/display?filename=odhgos2526.pdf&itemId=89774465-2dc2-11f1-bbfc-000c296d8b20&type=documents
- Flow Map: https://github.com/ThanosZr/semmy-flow-map/blob/5b4e3de233a2b0c30397832efd525bf411c1ca9d/src/data/catalog.ts

## Historical elective table comparison

Compared all 14 historical category tables to the pinned Flow Map, by row count, short/full code, title (allowing typography/line wrapping), category and not-taught marker. Used extracted table text and rendered page checks for the discrepancies. This is a manual source comparison, not an automated PDF extraction or proof of identical typography. Category counts: 174 rows in historical chapter 9 plus three later-core rows also represented by Flow Map. All 177 short codes represented in the historical tables reviewed. Current guide includes the same three later-core rows. Counts below are historical table rows, not a count of courses actually delivered.

| Category | 2024-25 printed page | Rows | Review |
|---|---:|---:|---|
| Υ | 49 | 15 | match |
| Λ | 50 | 16 | code discrepancy 3287 (below) |
| Η | 51 | 14 | match |
| Δ | 52 | 14 | match |
| Τ | 53 | 16 | offering-marker change 3356 (below) |
| Σ | 54 | 14 | match |
| Ζ | 55 | 16 | match |
| Ε | 56 | 15 | match |
| Ο | 57 | 12 | match |
| Ι | 58 | 10 | match |
| Φ | 59 | 10 | match |
| Μ | 60 | 12 | match |
| Non-flow | 61 | 7 | match; 3408 belongs to semester 2 |
| Humanities | 62 | 3 | match |
| Later core | 48 | 3 | match |

Exceptions and interpretation:
- 3287: 2024-25 p. 50 table prints 3.4.3287.7 under semester 6, but the same page's flow requirements give 3.4.3287.6. 2025-26 p. 52 uses 3.4.3287.6. Preserve this historical inconsistency as evidence; do not introduce a validated semester-7 course observation from an internally contradictory row. Current Flow Map code agrees with current guide.
- 3356: 2024-25 p. 53 has no not-taught marker; 2025-26 p. 55 and pinned Flow Map mark it not taught. Marker absence is not evidence that teaching actually occurred. Year-dependent status must not be treated as a permanent property. Historical observation remains documented; current Flow Map status remains scoped to its source.
- 3340/3342 historical core reuse already quarantined by the existing T003 code and tests; printed p. 47 in 2024-25 rechecked visually. No automatic identity equivalence.
- Some source titles differ in hyphen/dash, roman numeral alphabet, capitalization or preposition. These are not a new blanket alias rule. Preserve raw observations; review ambiguous matches individually.

## Actual replay and regression

The original T003 foundation run 45840639038 passed four environments at 41992f8ad633329e42cb95d8884794ba86429f82. A separate developer-only workflow now executes the actual Python adapters and reconciliation against the pinned public sources. It verifies source bytes, counts, unique exam observations and identity availability without printing raw data. Git is used only in CI for a partial, temporary, read-only tree fetch (no checkout); the application still has no Git dependency. The first live replay (45841568099) reached real source parsing and failed the identity invariant. The second (45841820325) was stopped by public REST rate limiting before the fix could be verified. The new transport addresses that blocker; final certification still requires actual green replay and foundation CI at the final HEAD.

Catalogue.__init__ now quarantines uncoded source keys with inconsistent row-level identity candidates as stable unresolved placeholders, retains all source observations and conflict records, and removes their observations from confirmed groups. A new regression covers inconsistent semesters and deterministic input ordering. Local targeted regression passed; all changed files scanned by the actual privacy checker, with matching tested/published Git blob hashes. Local network replay unavailable due to DNS restrictions; remote replay is required. No T004 code, main merge or upstream mutation in this correction.

Optimization review: profile the added source-key quarantine pass in Catalogue.__init__ with 200/2k/20k observations and many ambiguous keys; measure p95 time and peak memory, compare grouping/index alternatives without losing provenance or changing deterministic IDs. Suggested Opus/Fable review, no measured speedup.

Replay 45841990097 succeeded at 5d3cb66ec999eb642f8ddc171064b3cb1a172afc: 1,815 exam observations, 177 Flow Map rows, 39 material courses, 156 period folders, 118 exact normalized title matches, 300 catalogue identities including 80 unresolved placeholders, eight source-key conflicts and two ambiguous code reuses. Privacy scan: 61 tracked files, zero rejections. Unresolved placeholders are not verified course equivalences; their presence is expected and private storage must not silently promote them. No official exam schedule or source availability beyond the pinned snapshots is asserted. This record is superseding source-audit evidence; final certification requires the final documentation-inclusive commit's two CI runs.
