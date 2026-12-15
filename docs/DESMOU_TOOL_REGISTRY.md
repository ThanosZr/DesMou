# DesMou · Tool & Materials Registry · v0.4

## Scope
User requirement S003: all existing educational tools and relevant course resources accessible from DesMou. Living inventory, not a claim of integration. Each entry requires source/ref audit, license, dependency/permissions, EL/EN guide, adapter and acceptance tests. Registry entries may be discovered, audited, link-only, adapter planned, integrated or verified; no false status. No unrelated research/private content. Keep source URLs separate from download/execute authorization.

| ID | Tool/source | Source | Initial classification / status | Target integration |
|---|---|---|---|---|
| E01 | Markdown Studio 10.0.1 | Uploaded ZIP; see SOURCES | Audited for T007 slice 1 (D103): no licence file, own server, AGPL dependency; no code ported; features used as reference | Native document editor (T007): Markdown solution editor with offline math preview **implemented** (slice 1); builders/cover/OCR/PR later |
| E02 | LaTeX compiler / thesis template | https://github.com/ThanosZr/ntua-ece-thesis-template | Pinned `1d9012a`, MIT; compile adapter ported (D101); template installed on request (D102) | **Integrated, local (T007 slice 1)**: thesis project from the template, LaTeX detection + install guides, compile on click (needs an installed TeX: state shown as found/not found), PDF in the sandboxed viewer. Not run on Windows/macOS. |
| E03 | Flow Map | https://github.com/ThanosZr/semmy-flow-map | Prior source lead; recheck ref | Course/flow adapter (T016) |
| E04 | Exam Atlas | https://github.com/ThanosZr/ece-ntua-exam-atlas | Prior source lead; recheck ref | Exam schedule adapter (T016) |
| E05 | SHMMY Drive Hub | https://github.com/ThanosZr/shmmy-drive-hub | Repo listed; access/content/licensing audit | Materials references / selective authorized download (T017) |
| E06 | Power Control Lab | https://github.com/ThanosZr/power-control-lab | ZIP partially inspected; PolyForm Noncommercial licence | Optional separate runtime/launcher, no solver port into core (T018) |
| E07 | Star–Delta Trainer | https://github.com/ThanosZr/yd-starter-lab | Repo listed; audit features and rights | Optional local web module/launcher (T018) |
| E08 | Typst thesis template | https://github.com/ThanosZr/thesis-template-typst | Repo listed; content not inspected | Candidate template/compile adapter (T019) |
| E09 | Tesseract v3 | https://github.com/ThanosZr/tesseract-v3 | Repo listed; purpose unverified | Evaluate relevance before integration (T019) |
| E10 | Various Tools | https://github.com/ThanosZr/various-tools | Repo listed; audit subtools, purpose, rights | Eligible educational utilities only (T019) |
| E11 | Industrial electronics virtual lab | Historical repo name `industrial-electronics-virtual-lab`; URL/access unverified | Not present in current visible owner listing | Verify source, then evaluate module (T018/T019) |
| M01 | Exam problems/solutions | https://github.com/ece-ntua-exam-solutions/Problems-Solutions | Canonical candidate; upstream read-only for development | Core catalogue/sync |
| M02 | Secondary solutions source | https://github.com/ThanosZr/Problems-Solutions | Reference, not canonical by default | Source comparison only unless approved |
| M03 | Forum ΣΗΜΜΥ | Official URL to confirm | Source/embedding/access unverified | Organized Forum tab (T011) |
| M04 | Discord community / bot reference designs | `discord-search-simple.zip`, `discord-search-advanced-v2.zip` (Project Files; hashes in SOURCES) | Static inspection only; indicative prototypes, deployment unverified | Selective audited adaptation into DesMou discovery/Navigator and authorized community adapter (T011 or later) |
| M05 | Course notes, books, lab material | User-approved sources and Drive/Forum references | Rights and provenance required | Materials catalogue, selective download |

## Next steps
T001 audit catalogue, include discovered tools rather than inventing entries. Add additional tools as found, including relevant prior standalone utilities not visible in the owner listing. Do not add non-educational repositories indiscriminately. T003/T006 common registry and browsing; staged adapters T007/T011/T016–T020. Link-only is honest interim access, not the final integration target where a safe functional adapter is possible. No automatic downloads of runtimes or copying private files. User-facing Tools separate from root developer `tools/`.

## T001 source verification
E03–E10 repository presence and README/root inspection confirmed; exact refs and findings in DESMOU_T001_BASELINE.md. E09 is a 4D geometry visualizer, not OCR. E10 main is a catalogue with ReaderCapture version branches. E11 lookup 404, not proof of nonexistence. No adapter or rights audit completed; all remain planned.

## T001 addendum — E03/E04 dual role
E03 Flow Map and E04 Exam Atlas are required course metadata references in T003 (see DESMOU_SOURCES.md for pinned refs and paths). T016 still delivers their full educational tool adapters; neither is integrated yet. Display catalogue courses without exam artifacts and distinguish metadata coverage from material availability.

## S004 — Core planner and portable workspace
E03/E04 supply course/exam metadata and published schedule revisions to core T003–T006 planner; full tool integrations remain T016. Personal selection/notes/progress are not part of those sources or public registry. Add core internal features (not external repos): Personal Planner, Portable Data/Share, Mobile Lite A/B. States PLANNED; source internal shared contract, no external app installation or actual mobile deployment. Viewer URL must remain unset until approved/verified; no link to personal files. Community index and contribution package are distinct from portable files. Tools/Materials remain staged per existing roadmap.

## S007 extension — Discovery and guidance (T006/T007/T011 staged)
M04 illustrative sources are now the two user-provided Discord search ZIPs (static inspection, no deployment or code import; see DESMOU_SOURCES.md). Adapt their lexical/optional semantic ideas to app-native Navigator and approved community adapters at T011. Add internal capabilities named Unified Search, Guided Study, Docs/Tools Help and Navigator (PLANNED, staged through T006–T011; not installed or verified). Optional external AI consultation remains a later user-initiated external integration/fallback, not a core dependency. All routes link actual available resources; no unauthorized source access or invented tool availability. See DESMOU_UX_SEARCH_GUIDANCE.md.

## S007 · MegaKAR · 0.59.0

Internal access to [studies and notes](DESMOU_MEGAKAR_059.md), available locally from Home, Documents and Navigator. Course exams and shared solutions retain their existing catalogue, GitHub and cache requirements. The entry does not publish private material. Independent review and live R52 verification remain separate.
