# DesMou · Εκδόσεις και κατάσταση εργασίας · Μέρος 1

## DESMOU-S000 · 26/11/2026 · Οργάνωση
**Docs v0.1; software version: none.** Reviewed CAD/project management examples, PCL decisions sample and portions of both source archives. ZIP SHA-256 and scope in SOURCES. Prior read-only GitHub inspection of mplas tree (tree SHA 9bea57bf6ed1a4a4772afa76c979449bb9ca0575, revalidate T001). Proposed private `ThanosZr/DesMou` lookup returned 404: existence/access unconfirmed. No repo creation, branch, commit, push, CI, software implementation or code tests performed in this turn. No upstream modifications.

Delivered eight DESMOU docs: instructions, requirements, architecture, next steps, decisions, sources, testing, versions. They are initial proposed specifications and user requirements, not completed software. No project attachment update or Git persistence claimed. User can upload documents; Git becomes authoritative after T001.

Next: T001, see DESMOU_NEXT_STEPS. Repository creation/access and explicit branch write authorization are required. The user can use the prepared handoff prompt.

## Entry template
```
DESMOU-Sxxx · date · task(s) · model actually selected if known
Repo / visibility / base branch / exact base SHA / previous certification:
Working branch / parent / remote HEAD before and after:
Software version / docs version:
Scope / changed files / explicit exclusions:
Local execution: commands, environment, pass/fail/skip, logs:
GitHub CI: run ID, URL, SHA, required jobs, status/conclusion:
Privacy/licensing: actual checks, results, blockers:
Benchmarks: dataset, hardware, p50/p95/peak memory; or not applicable:
Verified capabilities vs untested/mocked/deferred:
New decisions / unresolved decisions / optimization candidates:
Next task and required sources:
Exact continuation prompt:
```
Do not record the same CI result as certifying a new commit. Avoid a self-referential SHA: use final chat handoff or a separate clearly identified status record.
## DESMOU-S001 · 26/11/2026 · Αναθεώρηση προδιαγραφών
Docs v0.2, software version: none. Explicit user requirements for Chromium app-mode, Git-free GUI read/write, organised Forum tab, unified editor tools, in-app guides, separate LaTeX repository. Re-read existing eight docs and PCL `engine/appwin.py` from uploaded ZIP. Updated all eight docs with requirements, architecture, decisions, task gates, source and test additions. LaTeX repo not yet provided; Forum embedding not tested. No Python implementation, code tests, Git changes, CI or project attachment update. T001 still next; repository access previously unconfirmed (not rechecked in S001).
## DESMOU-S002 · 26/11/2026 · Source/engine specification
Docs v0.3, software version none. Read PCL source archive selected architecture, launcher, pool/worker contracts, window/CI/benchmark files. Read-only GitHub LaTeX repo inspection at commit `1d9012af5b38a74912de7bbb457df0c6ead85eb9`: compiler, MIT license, workflow, recorded 19/19 historical tests. No new runtime test, performance benchmark, code port, CI or Git changes. Updated eight original docs and added PCL engine map and optimization register. T001 remains next; DesMou repo access not rechecked in S002. No Project File replacement claimed. Proposed scheduler and integration design not implemented; sandbox/permissions/license details pending.
## DESMOU-S003 · 26/11/2026 · Unified Tools & Materials
Docs v0.4; software version none. Re-read v0.3 docs plus corrected source-links file, preserved repository URLs. User broadened scope to all relevant educational tools/materials. Added R26–R28, D035–D038, registry, staged T016–T020 proposals and earlier registry gates. Read-only owner repository listing confirmed additional repository names, not features/rights; no full inventory of inaccessible sources. No app implementation, Git mutation, tests/CI or Project attachment update. T001 remains next; repository access not rechecked in S003.

## DESMOU-T001 · 26/11/2026 · Repository baseline
Software 0.1.0; v0.4 seed plus T001 amendments. Private repo verified; initial main ee01a668e633cbac6faa15280d4edec543a5a2e9; target lab-desmou-0.1.0-baseline. Read-only source review, snapshot metadata, synthetic fixture, 13 reserved namespaces, CLI, tests, CI. Local Linux Python 3.13.5: 8/8 unit tests, compileall and four CLI smoke invocations passed. No imported code or assets; no runtime source tests. Remote SHA/CI not yet certified in this commit; final handoff records actual results. T002 blocked until certification.

## DESMOU-T001 addendum · 26/11/2026
Documentation only; software remains 0.1.0. Original baseline `44e905ca8ea5197867bcff2e6cf4e2592c40e79f` CI run 45789834689 completed with four successful jobs. Added course reference requirements for Flow Map and Exam Atlas (D042/D043); no code or data import. New documentation HEAD requires its own CI verification; T002 not started.

## DESMOU-S004 · 26/11/2026 · Personal-first design revision
Design only; no new code or software version. Read user addendum and compared authoritative T001 docs and actual candidate T002 blobs. Live branch lab-desmou-0.2.0-foundation still at 1433fa1533e9f83e67463142c4b6cb3aae9a776b; run 45801332514 success for baseline only; candidate implementation tree 1494abb331b8f29280e3f64c78d48f822d02e3d1 uncommitted. Prior T002 evidence recorded 21 local tests with one baseline test not run, browser readiness blocked; no new local runtime or CI executed for S004. Updated requirements, architecture, active roadmap, decisions, testing, sources, project instructions, registry and optimization in a revised candidate tree; no branch move, main or reference repo write. S004 needs incorporation and actual privacy/full regression/CI gate in T002 final commit. T003 remains blocked until T002 certification; then include catalogue + planner/portable schema design per S004. No public deployment or actual sharing. See D044–D052/R29–R39 and T006 substeps.

## DESMOU-T002 continuation · 26/11/2026
Software candidate 0.2.0, source recovered from tree cd328ff236fb609b855d612b607aa5cfa0137055 without reimplementation. T001 base 1433fa1533e9f83e67463142c4b6cb3aae9a776b, run 45790682308 reconfirmed. Local rerun: 21/21 executed tests, syntax/CLI/JS passed, 29-file Python privacy scan passed; full Git doc/path and pattern review; local actual Chromium readiness failed in sandbox. See T002_FOUNDATION for benchmark and limitations. This commit is an implementation candidate until full CI is checked. No T003 implementation, reference writes or Mobile Lite deployment. Main integration explicitly authorized subsequently, conditional on certification, without force push.

## v0.3.0 candidate — T003

Branch lab-desmou-0.3.0-catalogue, based on certified v0.2.0. Implementation, source revisions, scope, tests and pending certification in [DESMOU_T003_CATALOGUE.md](DESMOU_T003_CATALOGUE.md). Record final HEAD and CI from GitHub handoff; no main merge authorized.

## DESMOU-S005 · 26/11/2026
Documentation-only extension of S004 requested by user: personal exam schedule calendar/reminder export. No feature implementation, runtime tests, deployment, main change or certification. T003 candidate remains pending; continue from latest tree recorded in handoff.

## DESMOU-T003 recovery · 26/11/2026
v0.3.0 candidate, exact original tree 9a88b261122069f6efc44de7db67252be9cc90e0, base 940404953103b5ea6ece82c1b8921c91b54c6f6f (run 45819445562). Local original 34/34, JS 20/20, 58 files privacy scan zero rejects; API status version correction and new loopback test bring Python to 35/35, compileall/JS syntax/CLI smoke pass. S004/S005/S006 retained as roadmap. Source audit and remaining limitations in T003_CATALOGUE; exetastiki.com benchmark requested but inaccessible, no unsupported feature claims. Final CI and full historical reconciliation not yet certified. No main merge, upstream writes, planner GUI, Mobile Lite or public release. Exact final HEAD and CI evidence in handoff, not in this self-referential record.

## DESMOU-S006/S007 · 26/11/2026
S006 configurable workspace and S007 exam-first experience, problem-level progress/topic facets, Forum integration, student usefulness ratings and interactive sky visual documented in existing requirements/roadmap/architecture/testing/optimization. Logged-in external screenshots inspected visually; no screenshots, account identifiers or external code copied. No implementation of these later features, no public release or reference repo writes. T003 final gate remains pending; exact HEAD and CI are reported in handoff.

S007 extension (USER): simultaneous problem/solution views, categorized favorites and recommendations based on selected courses and solution ratings; R46-R48 and D059, planned only. No GUI, storage or ranking runtime implemented in T003.

## DESMOU-T004 certification / T005 candidate · 26/11/2026
T004 HEAD 3afaf4016a91e06d5b21c01e9421f09f9fa6a6ad, tree f6721f707c7ebec0f66c9db5a696f74212abd707, foundation CI 45843242820 4/4 reverified. T005 v0.5.0 on lab-desmou-0.5.0-sync; 19/19 targeted local tests, compileall, actual outbound checker, exact tested code blob comparison. Full foundation and live public runtime CI pending final HEAD. Scope, evidence and blockers in DESMOU_T005_SYNC.md. No main or upstream writes, no GUI/Mobile Lite/Forum/Calendar.

## DESMOU-T006-A internal A1 candidate · 26/11/2026
Branch lab-desmou-0.6.0-shell; certified parent 1011401012caa2c6712727caffab462d59cf0011, Foundation CI 45845508322 and live sync CI 45845508313. Partial checkpoint, no version bump or certification claim. See DESMOU_T006_A.md for actual scope, tests, limitations and A2-A4 gates. No main or upstream changes. Exact new HEAD and CI in handoff.


## T006-A3 PDF viewer integration candidate
See DESMOU_T006_A3_VIEWER.md. Actual local targeted tests and privacy evidence; full new HEAD certification and real browser benchmarks pending. Package remains 0.5.0; no main/upstream writes.

## 27/11/2026 — T006 Work integrated candidate (not a release)
Active development on `lab-desmou-0.6.0-shell`, base fa96b8fcd5b7b934fed836af3fdeb0a388588b25. Work Mode, SOL / Extra High, no subagents. See `DESMOU_T006_WORK_CANDIDATE.md`. No version bump: still 0.5.0; exact candidate commit/tree/CI and open gates must be reported by handoff.

## 27/11/2026 — UX/discovery roadmap amendment (documentation only)
Base verified code HEAD d39d78674a421041d1de7ca294a7753585b1bbb5; tree cfa6a96870675f953f01cdfd3c7b3b5b16a44965; Foundation 45935757472 4/4, Browser 45935757556 success, Portable 45935757537 3/3. User expanded the active UX plan and provided both indicative bot ZIPs as Project Files; see DESMOU_UX_SEARCH_GUIDANCE.md. No executable code, dependency, runtime version or public/upstream deployment change; package remains 0.5.0. Documentation HEAD and its CI must be reported separately. Physical R49 gate remains open.
## T006-A iteration 02 candidate · 27/11/2026
Software remains 0.5.0. Base 8ca08c12 exact CI green; R49 owner-acknowledged return and R50 initial public lexical discovery/help candidate. Added local and CI tests; exact final certification and physical acceptance outstanding. Evidence: DESMOU_T006_WORK_ITERATION_02.md. No main/upstream write or next task started.

## T006-A iteration 03 candidate · 27/11/2026
Software remains 0.5.0. Base b7c0a75f exact CI green; grouped R50 public artifact discovery, original interface and explicit Forum guide, native child raster lifecycle test, embedded fidelity probe and repeated startup acceptance. See DESMOU_T006_WORK_ITERATION_03.md. Exact candidate certification pending, physical gates retained. No main/upstream change.

## T006-A iteration 04 candidate · 27/11/2026
Software remains 0.5.0. Base f62357b (Browser CI failed on the live network step). Candidate: CI decoupled from the live API, layout schema v4 (R41/R49 card model), D064 single-realm separate windows (NativeApp behind a flag). Local evidence in DESMOU_T006_WORK_ITERATION_04.md; exact HEAD and CI in handoff. No main/upstream change.

## T006-A iteration 05 candidate · 27/11/2026
Software remains 0.5.0. Base 9f83183 (D069 rewrite of d631c1c, identical tree). Candidate: R49 re-check automation, OPT-030 long session and renderer-retention fixes, move-during-decode fix, cross-platform process-tree sampler and portable stress, complex PDF fidelity (native/WASM), OPT-001 first-start probe. See DESMOU_T006_WORK_ITERATION_05.md; exact HEAD and CI in the evidence commit/handoff.

## T006-A iteration 06 candidate · 27/11/2026
Software remains 0.5.0. Base 8c1b781. Candidate: Windows separate-window failures diagnosed (not popup blocking: listen backlog refusals), backlog 64 (D072), main-realm readiness check (D071), portable worker diagnostic mode (D073), 500-cycle long session. See DESMOU_T006_WORK_ITERATION_06.md; exact HEAD and CI in the handoff.

## T006-A iteration 07 candidate · 27/11/2026
Software remains 0.5.0. Base 20201f3. Candidate: OPT-030 memory attribution per process role (D075), proposed WebUI omnibox switch (D076, not applied), exam-scan fidelity classes (D077), Windows/macOS real startup step; CI manual only (USER D079) after the private Actions allowance was exhausted (D078). See DESMOU_T006_WORK_ITERATION_07.md; exact HEAD and the manual CI in the handoff.

## T007 slice 4 candidate · 28/11/2026 (lab-desmou-0.8.0-studio)
Software remains 0.5.0. Base 7ed39bd. Candidate: course map in the left panel and large map (D121), private organization of the exam files with drag and drop and a `git mv` proposal (D122), course folders on the disk (D123), ChatGPT handoff (D124), course ↔ Forum mapping with an (empty) reviewed default table and pasted lines (D126). See DESMOU_T007_SLICE_04.md; exact HEAD in the handoff; CI pending (D079).

## T007 slice 5 candidate · 28/11/2026 (lab-desmou-0.8.0-studio)
Software remains 0.5.0. Base 6468647. Candidate: comments on PDF pages with points, overview and course folder copies (D127). See DESMOU_T007_SLICE_05.md; exact HEAD in the handoff; CI pending (D079).

## T007 slice 6 candidate · 28/11/2026 (lab-desmou-0.8.0-studio)
Software remains 0.5.0. Base 9aef3d2. Candidate: search and Navigator with the person's names and places of exam files, PDF comments in the search (D131); CI on push again (USER D129) and the first run's fixes (D130). See DESMOU_T007_SLICE_06.md; HEAD `6c3539d`, push CI green (Foundation 46154712356, WASM 46154712297, Desktop browser 46154712343). (Entry added in slice 7.)

## T007 slice 7 candidate · 28/11/2026 (lab-desmou-0.8.0-studio)
Software remains 0.5.0. Base 6c3539d. Candidate: comments on images with turning, search and course folders (D133); Forum board search finding (D134). See DESMOU_T007_SLICE_07.md; exact HEAD and push CI in the handoff.

## T007 slice 8 candidate · 29/11/2026 (lab-desmou-0.9.0-workflow)
Software remains 0.5.0. Base 41e5156 (T008/T009 slice 1 and the sandbox guide). Candidate: the missing Markdown Studio commands — find and replace (D145), Markdown → LaTeX (D146), source ↔ preview/PDF with SyncTeX (D147), equation image → LaTeX through ChatGPT with the local engine measured for size only (D149); findings D148. See DESMOU_T007_SLICE_08.md; exact HEAD and push CI in the handoff.

## Checks per piece, part 1 · 29/11/2026 (lab-desmou-0.9.0-workflow)
Software remains 0.5.0. Base 8cb4fc0 (T007 slice 8). Candidate: the detailed checks of D093 for R56, T007 slices 1–8 and T008/T009 slice 1 with their fixes (D151–D158) and the request harness `tools/api_fuzz.py`. See DESMOU_PIECE_CHECKS_01.md; exact HEAD in the handoff (delivered as a bundle: the session had no push access, D150).
## Checks per piece, part 2 · 29/11/2026 (lab-desmou-0.9.0-workflow)
Software remains 0.5.0. Base 0a56f8a (part 1, which the session pushed itself: not a bundle, D159). Candidate: the checks of T006-A iterations 4–10 with their fixes (D160, D161, D163), the gating Forum window download step (D162) and the harness's claims round. See DESMOU_PIECE_CHECKS_02.md; exact HEAD and CI in the handoff.

## 0.42.0 lab candidate · 12/12/2026

Branch `lab-desmou-0.42.0-rolling-wheels` from 0.41.0 at `360381f81efc34e97ba259c6310cb45e77957dfb`. D458 covers 7th Street, D459 and D460 cover C5 and C6. The lab version follows branch numbering. Python package metadata is unchanged. Record the final SHA and run IDs in the handoff after verification.

## 0.43.0 lab candidate · 12/12/2026

Branch `lab-desmou-0.43.0-driver-detail` from 0.42.0 at `0c89bd88a1f2da5ed75c3e2ddd75135c741c677b`. D461 updates the interactive 7th Street vehicles and driver. D462 records the read-only readiness check for R52. Package metadata is unchanged. The handoff records the final SHA and CI results.

## 0.44.0 lab candidate · 12/12/2026

Branch `lab-desmou-0.44.0-human-model` from 0.43.0 at `c6bf810116604bd37c902b9326b929a95f58ab85`. D463 delivers the whole articulated driver, reviewed anatomical CC0 head and shared scene assembly/detail levels. D464 delivers the question-first study view, inline statement PDF and private per-step notes tied to the exact source revision. R52 live acceptance and physical GPU qualification stay open. Python package metadata remains 0.5.0, following the established distinction between lab iteration and package release. Final SHA and CI are recorded in the handoff after verification; main requires a new approval.

## 0.45.0 · 12/12/2026 · local candidate

`lab-desmou-0.45.0-driver-dynamics` from `c6bf810116604bd37c902b9326b929a95f58ab85`, incorporating the recovered 0.44 candidate. D465–467, OPT-075. Independent character and sports cars, contact and worker dynamics, P5 markers, lighting, quality selection and three S007 study slices. See [0.45 review and measurements](DESMOU_STREET_045.md). CI, visual approval, R52 and promotion are separate gates.

## 0.46.0 · 12/12/2026 · candidate

lab-desmou-0.46.0-ibiza-coast on c6bf810116604bd37c902b9326b929a95f58ab85. D468–470, OPT-076. [Ibiza](DESMOU_IBIZA_046.md) adds a coastal drive, route selection and timed runs, water reflections, a moving roadside camera and optional engine audio. Incorporates the unshipped model, dynamics and study work of 0.45. Visual acceptance, CI on this candidate and main promotion remain open.


## 0.49.0 · 14/12/2026 · Pearl detail and private study notebook

Branch `lab-desmou-0.49.0-pearl-detail`, parent `4132f5d96ec1e82a7c014d656a7060e5d1641919`. Base CI independently verified 21/21 at that SHA. [Candidate scope and acceptance](DESMOU_PEARL_DETAIL_049.md), decisions D482–D484 in the joined ledger, optimization OPT-077. New renderer finishes and a reusable populated café; bounded cross-revision private note search and guarded copy to Documents. No main promotion authorization for this version. Final lab SHA, remote ref verification and CI run IDs are recorded in the verified handoff, after this commit exists. No claim of closed photorealism, physical-GPU qualification, S007 epics or live R52 acceptance.

## 0.50.0 · 14/12/2026 · Ibiza Terrace

[Film and integration](DESMOU_TERRACE_050.md) on lab-desmou-0.50.0-ibiza-terrace combines both 0.49 candidates. Pearl Drive (D479–481) adds the camera, private attempts and P10. Pearl detail (D482–484) adds finishes, a second café, notebook search and guarded Documents copy. D485–487 cover integration, new media and the shared revision boundary. Package numbering is independent.

## 0.51.0 and 0.51.1 · 14/12/2026 · Ibiza Flight

[Motion and Terrace correction](DESMOU_MOTION_051.md) ended at `ae1cdf1c27589ef77219b21380dd4020b04e1209` with 21 passing jobs. Decisions D489–D493 cover the film, private search, and the renderer measurement.

## 0.52.0 · 14/12/2026 · Brisa

[Brisa and earlier private results](DESMOU_BRISA_052.md), lab `lab-desmou-0.52.0-brisa`. See D494–D495 and OPT-078–079. App package numbering is independent.

## 0.54.0 · 15/12/2026 · Study

[Study, media and review gates](DESMOU_STUDY_054.md), lab `lab-desmou-0.54.0-study` from 0.52.0. D501–D503 and OPT-081. Lab numbering is independent of the package version. Preserve all earlier branches.

## 0.55.0 · 15/12/2026 · Resume

[Resume a study session](DESMOU_RESUME_055.md) on lab-desmou-0.55.0-resume. Parent 0.54.0 is on main. D504–D507 and OPT-082. The lab version remains independent of the package version.

## 0.56.0 · 15/12/2026 · Recovery

[Private study recovery](DESMOU_RECOVERY_056.md) on lab-desmou-0.56.0-recovery from the verified main at 0.55.0. D508–D510 and OPT-083. Lab numbering is independent of the package version.

## 0.57.0 · 15/12/2026 · Study access

[Study access and recovery rehearsal](DESMOU_ACCESS_057.md) on lab-desmou-0.57.0-access, based on the approved 0.56.0 main. D511–D513 and OPT-084. Lab numbering remains separate from the package version.

## 0.58.0 · 15/12/2026 · Playback

[Playback and optional Full HD](DESMOU_PLAYBACK_058.md) on lab-desmou-0.58.0-playback from the retained 0.57 lab. D514–D516 and OPT-085. Media release sirtaki-video-v1 is independent of application promotion.

## 0.60.0 · 16/12/2026 · Study history

[Private study history](DESMOU_HISTORY_060.md) on lab-desmou-0.60.0-study-history from the 0.58.0 main. The retained 0.59.0 lab is outside this lineage. D521–D523 and OPT-086. No package version change or new media release.

## 0.61.0 · 16/12/2026 · Study recovery

[Recover one study field and return to a bookmarked PDF page](DESMOU_STUDY_RECOVERY_061.md) on lab-desmou-0.61.0-study-recovery from the retained 0.60.0 lab. D524–D526 and OPT-087. No package version change or media publication.

### 0.61.0 · Corrective work · D527–D529

Guard Escape in study editors, release closed course and annotation views, move the PDF Find shortcut with its panel, protect the active tab from an old Forum refresh and distinguish returns from [soak measurements](DESMOU_OPTIMIZATION_02.md). No change to package version or media.

## 0.62.0 · 16/12/2026 · Study continuity

[Continue private work after recovery](DESMOU_STUDY_CONTINUITY_062.md) on `lab-desmou-0.62.0-study-continuity` from the approved 0.61.0 main. D530–D534 and OPT-089. Retain the established 0.5.0 package version and existing media.

## 0.63.0 · 16/12/2026 · Recent studies and recovery

[Local timeline, problem revisions, draft transfer and PDF navigation](DESMOU_STUDY_RESTORE_063.md) on `lab-desmou-0.63.0-study-restore` from the 0.62 lab. D535–D540, OPT-090 and OPT-091. Extend package recovery checks, sandbox readback, read receipt handling and Linux memory observations. Retain the package identifier 0.5.0.

## 0.64.0 · 16/12/2026 · Reopen a restored study

[Use a matching original or verified cached source](DESMOU_STUDY_RECONNECT_064.md) on `lab-desmou-0.64.0-study-reconnect` from the approved 0.63.0 main. D541–D544 and OPT-092. Includes the independent recovery exercise, package check and paired browser measurement. Package identifier remains 0.5.0.

## 0.65.0 · 16/12/2026 · Reconnect a bookmarked statement

[Local statement and recovery exercise](DESMOU_STUDY_ATTACHMENTS_065.md) on `lab-desmou-0.65.0-study-attachments` from the 0.64 lab. D545–D548, OPT-093. Includes a bookmark check in the packaged recovery test, reversed window sessions and an independent tab control. Package identifier remains 0.5.0.

## 0.66.0 · 17/12/2026 · Statement images after restore

[Local image selection and recovery exercise](DESMOU_STUDY_IMAGES_066.md) on `lab-desmou-0.66.0-study-images` from the 0.65.0 lab. D549–D552, OPT-094. The private library can retain bounded Git identities for new studies. Include figure records in trusted snapshot checks, the recovery comparison and the package exercise. No SQL migration. Package identifier remains 0.5.0.

## 0.67.0 · 17/12/2026 · Independent studies for changed images

[Choice, recovery and exercise](DESMOU_STUDY_VARIANTS_067.md) on `lab-desmou-0.67.0-study-variants`. Main advanced to certified 0.66.0 with owner approval. D553–D556, OPT-094. The original source identity remains valid. An explicit choice creates or resumes a separate study of the same Markdown with a different published image set. Package identifier 0.5.0. No SQL migration.

## 0.68.0 · 17/12/2026 · Statement image choices

[Opening the original statement](DESMOU_STUDY_STATEMENT_068.md) on `lab-desmou-0.68.0-statement-images`, based on approved main 0.67.0. D557–D560, OPT-094. Filter the choice using actual statement placeholders and defer solution images until reveal. Preserve full image identities, private records and the package identifier 0.5.0. Added local redraw controls and more specific smoke-start diagnostics.

## 0.69.0 · 17/12/2026 · Matching statement images

[Earlier work with the same statement](DESMOU_STUDY_MATCHES_069.md) on `lab-desmou-0.69.0-study-matches` from certified main 0.68.0. D561–D564, OPT-094. Explicit local selection, unchanged full-set identities and independent private work. Isolate the intended raster process and canonicalize the parent of startup samples. Keep package identifier 0.5.0 and schema version 2.

### 0.69.0 · D565 · 17/12/2026

[Windows embedded startup correction](DESMOU_STUDY_MATCHES_069.md#webview2-correction) on the same lab. The initial 0.69.0 commit reached 23/24. One corrective push authorized. Verify the four workflows on the new commit. No schema, version, workflow or main change.

### 0.69.0 · D566 · 17/12/2026

[Concurrent PDF diagnostics](DESMOU_STUDY_MATCHES_069.md#mixed-pdf-timings) after the D565 parent finished 23/24. Measure the synthetic worker and render interval, reject serial execution and keep Chromium process sampling specific to Chromium. One additional lab push authorized. No runtime, schema, version, workflow or main change.

## 0.70.0 · 18/12/2026 · Optional progress for matching studies

[My progress](DESMOU_STUDY_PROGRESS_070.md) on `lab-desmou-0.70.0-study-progress`, from approved main 0.69.0. D567–D570. Display only the requested completion count. Retain the package identifier 0.5.0, schema 2, original study identities and all CI workflows. Separate launch, PDF and image timings and add the OPT-094 routing control.

## 0.71.0 · 18/12/2026 · Refresh study matches

D572–D575 on `lab-desmou-0.71.0-study-refresh` from certified main 0.70.0, including D571. [Explicit refresh](DESMOU_STUDY_REFRESH_071.md), [temporary solutions exercise](DESMOU_SOLUTIONS_DEMO_071.md), startup markers and OPT-094 HTTP status controls. Keep package identifier 0.5.0, schema 2 and workflows. Separate main approval required.

## 0.72.0 · 18/12/2026 · Signed-out solutions reader

**18/12/2026 · 0.72.0 · D576–D579.** [Signed-out solutions reader](DESMOU_SOLUTIONS_072.md) on `lab-desmou-0.72.0-solutions` from certified 0.71.0 main at `d65ee4f0`. Keep the full school application and one shared material format. Retain all labs, isolated 0.59, D450, D462, the media freeze and separate approval for main. [Offline figures and diagnostics](DESMOU_OPTIMIZATION_03.md). Package identifier 0.5.0 and schema 2 retained.

## 0.73.0 · 18 December 2026 · Selected offline solutions

**18/12/2026 · 0.73.0 · D581–D584.** [Selected offline solutions](DESMOU_OFFLINE_073.md) on `lab-desmou-0.73.0-offline-solutions` from approved 0.72.0 main at `d034640f`. Keep D450, D462, previous branches, isolated 0.59, the media freeze and separate approval for main. Package identifier 0.5.0, private schema 2 and workflow matrix retained.

## 0.74.0 · Saved solutions across courses

**0.74.0 · D586–D589.** [Saved solutions across courses and repositories](DESMOU_LIBRARY_074.md) on `lab-desmou-0.74.0-offline-library` from approved 0.73.0 main at `4fa4de4c`. Keep D450, D462, previous branches, isolated 0.59, the independent animation work and the media freeze. Separate approval required for main. Package identifier 0.5.0 and private schema 2 retained. Adds a table to the separate reading store on write. No change to workflows, deadlines or production PDF rendering.

## 0.75.0 · Browser access

**0.75.0 · D590–D593.** [Browser access, device sign-in and demo separation](DESMOU_BROWSER_075.md) on `lab-desmou-0.75.0-browser` from certified 0.74.0 main at `80d552c2`. Preserve D450, D462, existing branches and media. Main needs separate approval. Private schema, package identifier, CI limits and authorization scopes unchanged.
