# DesMou · Αποφάσεις · Μέρος 1

26/11/2026 · S000. Status: USER = ρητή κατεύθυνση χρήστη, PROPOSED = πρόταση προς έγκριση/δοκιμή, OPEN = εκκρεμές, VERIFIED = ελεγμένο πραγματικό στοιχείο.

| ID | Status | Απόφαση / ζήτημα |
|---|---|---|
| D001 | USER | Όνομα DesMou — Open Engineering Workspace. Δεν κοινοποιείται προσωπική ετυμολογία. |
| D002 | USER | Αρχικά ιδιωτικό ξεχωριστό repo· απλό Chat μέχρι νεότερη εντολή. |
| D003 | USER | Offline-first, Python εκκίνηση, αργότερα εφαρμογή χωρίς εγκατεστημένη Python. |
| D004 | USER | Ελεύθερη ανάγνωση, προσωπικές λύσεις local, επιλεκτική δημοσίευση προτάσεων, Git sync. |
| D005 | USER | Συνεργασία με ομάδα mplas, EL/EN, αξιόπιστο GUI/engine και εκτεταμένοι έλεγχοι, μεταβίβαση συντήρησης. |
| D006 | USER | Διαφάνεια και credits όπως συμφωνηθούν· δεν αποδίδουμε δημιουργία σε άτομο που δεν την έκανε. Δημόσιοι ρόλοι/ταυτότητες μόνο με συναίνεση. |
| D007 | PROPOSED | Ξεχωριστό code repo `ThanosZr/desmou` και read-only source adapter. Μη τροποποίηση upstream κατά την ανάπτυξη. |
| D008 | VERIFIED | Upstream tree έχει πραγματικά mixed Latin/Greek `1o_Εξάμηνο`, `4ο_Εξάμηνο`, `KΑΝ` και `ΕΠΑΝ`, .gitkeep. Tree SHA που ανακτήθηκε στην προηγούμενη συζήτηση: 9bea57bf6ed1a4a4772afa76c979449bb9ca0575 (tree, όχι commit). Revalidate T001. |
| D009 | PROPOSED | Python loopback server + bundled frontend όπως το σχεδιαστικό υπόδειγμα PCL. Spike πριν επιλογή τεχνολογίας. |
| D010 | PROPOSED | SQLite, versioned schema, immutable cache, separate local drafts, job engine. |
| D011 | PROPOSED | GitHub REST read/write χωρίς git/gh, auth flow βάσει επίσημων docs. Αρχικά public read-only. |
| D012 | OPEN | Πώς θα επιτραπούν ανώνυμες υποβολές χωρίς λογαριασμό; relay μετά από έγκριση, privacy/abuse model. |
| D013 | PROPOSED | Workflow δύο reviewers ίδιας revision, no blocking comments, τελικός συντονιστής, trusted online gate. Αρχικός οδηγός μία canonical εγκεκριμένη λύση με εναλλακτικές· προτάσεις εμφανίζονται χωριστά. |
| D014 | OPEN | Άδεια κώδικα και εκπαιδευτικού υλικού, δικαιώματα τρίτων και provenance. PCL PolyForm Noncommercial, Markdown Studio ZIP χωρίς εμφανές LICENSE. Καμία αυτούσια εισαγωγή πριν review. |
| D015 | PROPOSED | Branch ανά task, local+CI gates, append-only logs, Git authoritative μετά bootstrap, handoff. |
| D016 | OPEN | mplas approval για schema/namespace, πραγματικές permissions, public release, moderation και governance. |
| D017 | PROPOSED | Στόχοι απόδοσης/coverage με πραγματικό baseline, όχι αυθαίρετο test count ως μοναδικό metric. |
| D018 | OPEN | Forum/Discord integration (official APIs/permissions), no central hosting για prototype, optional cloud αργότερα. |
| D019 | VERIFIED | Markdown Studio v10.0.1 backend/github_pr.py απαιτεί git+gh· OCR πραγματική inference δεν δοκιμάστηκε σύμφωνα με bundled report. Απαιτείται audit και ανεξάρτητο rerun. |
| D020 | OPEN | `ThanosZr/desmou` connector 404· μπορεί να λείπει ή να μην έχει δοθεί πρόσβαση. Δεν έχει πιστοποιηθεί repo. |

Νέες αποφάσεις προστίθενται με ημερομηνία, scope, αιτιολόγηση, source/evidence και status. Μην ξαναγράφεις ιστορικές επιλογές· καταχώρισε superseding ID.
## DESMOU-S001 · 26/11/2026
| ID | Status | Απόφαση / ζήτημα |
|---|---|---|
| D021 | USER | PCL-like Chromium app-mode default, bare minimum dependencies, isolated profile, local Python/HTML/JS. Εξειδικεύει D009. |
| D022 | USER | No Git/gh installation για GUI read και authenticated upload. Εξειδικεύει D011 ως υποχρεωτικό acceptance. |
| D023 | USER | Οργανωμένη εσωτερική καρτέλα Forum και κοινός editor με όλα τα document tools. Εξειδικεύει D018· τεχνική ενσωμάτωση open. |
| D024 | USER | Οδηγίες χρήσης εντός εφαρμογής, EL/EN. |
| D025 | USER | Ξεχωριστό LaTeX tool προς integration, repo θα δοθεί. |
| D026 | OPEN | LaTeX URL/ref/license/API, Forum embedding/auth δυνατότητα. |
| D027 | PROPOSED | Internal tabs και safe external fallback για Forum όταν live embed δεν επιτρέπεται· lightweight launcher πριν standalone packaging. |
## DESMOU-S002 · 26/11/2026
| ID | Status | Decision |
|---|---|---|
| D028 | USER | Επιβεβαιωμένη πηγή LaTeX: ThanosZr/ntua-ece-thesis-template. |
| D029 | VERIFIED | Remote main commit `1d9012af5b38a74912de7bbb457df0c6ead85eb9`, tree `76ea3d9e3d82c745bdd7569e4fc4919ed2a76873`. `compile.py` με πραγματικό subprocess compiler, threading, stop, logs, multi-pass και MIT LICENSE. Historical results 19/19, όχι νέα εκτέλεση. D026 LaTeX URL/ref closed; integration/security and Forum open. |
| D030 | USER | Μελέτη PCL engine/workers και καταγραφή σημείων βελτιστοποίησης για SOL/Opus/Fable. |
| D031 | PROPOSED | Κοινός bounded scheduler, native I/O/process workers, async browser jobs· όχι αντιγραφή physics solver ή busy spin. Βλ. engine map. |
| D032 | PROPOSED | LaTeX adapter στο ίδιο editor, extract pure compiler services, own safe job/temp workspace, explicit dependency detection. |
| D033 | OPEN | Exact scheduler implementation, profiling budgets, TeX sandbox cross-platform feasibility, fonts/assets licences, compiler feature parity and installation UX. |
| D034 | PROPOSED | Ζωντανό optimization register με IDs, benchmark, invariants, suggested reviewer, status· κανένα unmeasured speedup. |
## DESMOU-S003 · 26/11/2026
| ID | Status | Απόφαση |
|---|---|---|
| D035 | USER | Όλα τα συναφή υφιστάμενα εκπαιδευτικά εργαλεία και υλικά να είναι προσβάσιμα μέσα από το DesMou. |
| D036 | PROPOSED | Διακριτές καρτέλες Tools και Materials, κοινό registry, ενσωμάτωση κατάλληλου βάθους ανά εργαλείο· όχι μαζική αντιγραφή repos. |
| D037 | PROPOSED | Lazy loading, optional runtimes, σαφείς καταστάσεις, άδειες και dependency/security review πριν από integration· staged functional adapters. |
| D038 | OPEN | Πλήρης απογραφή, δικαιώματα, repo για μη διαθέσιμα εργαλεία, ακριβής σύνδεση Forum και είδος integration ανά πηγή. |

## DESMOU-T001 · 26/11/2026
| ID | Status | Decision |
|---|---|---|
| D039 | VERIFIED | Private ThanosZr/desmou and push permission confirmed; D020 superseded. Main baseline ee01a668e633cbac6faa15280d4edec543a5a2e9. |
| D040 | VERIFIED | D008 correction: mplas commit 9bea57bf6ed1a4a4772afa76c979449bb9ca0575; tree b54c6cd21ef9eb394a46ce46821d03a51914fc48; 39 course folders, 156 exam-period folders, zero PDFs. |
| D041 | PROPOSED | Stdlib-only skeleton, provisional Python 3.11/3.12 Linux/Windows CI; retain lowercase existing readme.md to avoid case collision. No licence selection or imported source. |

## DESMOU-T001 addendum · 26/11/2026
| ID | Status | Decision |
|---|---|---|
| D042 | USER | Flow Map and Exam Atlas are course catalogue reference sources in addition to educational tools. |
| D043 | PROPOSED | T003 reconciles their metadata and official study-guide coverage with mplas artifact paths; stable IDs, provenance, explicit aliases and visible gaps; no inferred completeness or automatic merge. |

## DESMOU-S004 · 26/11/2026 · Design revision
| ID | Status | Decision |
|---|---|---|
| D044 | USER | Useful first release: personal planner, accountless local use, GitHub public material, explicit portable sharing and privacy. |
| D045 | PROPOSED | Three data scopes Private/Portable/Community; separate stores/projections and explicit publication boundary, no central backend. |
| D046 | PROPOSED | B Pages viewer primary plus A self-contained HTML; common schema/assets, actual mobile compatibility checks; no file-local persistence reliance. |
| D047 | PROPOSED | Versioned JSON, opaque stable bundle/entity/revision IDs, scope and ancestry, explicit import preview and conflict handling; initial JSON only, ZIP/encryption/P2P later. |
| D048 | PROPOSED | Extend T003–T006 with planner/storage/sync/portable/mobile, T006-D early MVP gate, T006-E P1; preserve T007–T020 goals and original pilot gate. |
| D049 | PROPOSED | OS share/file reveal/manual attach, no automatic third-party send or assumed Viber API; QR viewer URL only. |
| D050 | PROPOSED | Accountless reviewed package to consenting maintainer vs optional authenticated direct PR; status requires evidence; pseudonym not GitHub anonymity. |
| D051 | OPEN | Dedicated public viewer origin/hosting and deploy permission, actual mobile devices and OS share capabilities, data limits, approved maintainer channel and licence/redaction policy; no public deployment now. |
| D052 | VERIFIED | T002 branch still baseline SHA 1433fa1533e9f83e67463142c4b6cb3aae9a776b; candidate tree 1494abb331b8f29280e3f64c78d48f822d02e3d1 contains uncommitted foundation. No T003 implementation in S004. |

## DESMOU-S005 · 26/11/2026
D053 USER: Calendar event/reminder export must be accessible from personal exam schedule HTML on Android/iPhone.
D054 PROPOSED: offline iCalendar projection (per event/bulk), shared Mobile Lite A/B action, optional explicit provider create link, no mandatory OAuth or provider dependency; actual-device support, alarm preservation and stable sitting lineage open. S004 privacy and staged roadmap remain binding.

## DESMOU-S006/S007 · 26/11/2026
D055 USER: Default exam-first view and configurable docking per S006 R41; optional panels lazy-loaded.
D056 USER: Exam-first simplicity, Forum integration, Git contribution and student evaluation of solutions; supplied logged-in screenshots are comparison evidence only.
D057 PROPOSED: Stable problem-level progress and topic facets; separate scientific approval, community usefulness and AI provenance. No invented availability or unrestricted automated Forum access.
D058 USER: Interactive soft sky-blue NTUA-inspired home visual, layered clouds following pointer movement, geometric accents and smooth effects. PROPOSED: lightweight SVG/CSS/JS, reduced motion and static mode; T006-A/T012, no implementation in T003.

D059 USER: Simultaneous multi-problem views, saved categorized favorites, and recommendations tailored to student-selected courses and solution ratings. PROPOSED: local private study collections and explainable ranking, with community rating aggregates separate from scientific approval. T004 data foundation, T006-A GUI, T007 document lifecycle, T008-T010 ratings, T012 performance. No automatic access to official enrollment or private upload.

D060 IMPLEMENTED CANDIDATE: Public cache is a separate SQLite database, Git SHA and SHA-256 verified, historical source manifests preserved, compare-and-swap head. Selected source files only, no private connection, no upstream writes. D061 IMPLEMENTED CANDIDATE: final manifest transaction is the scheduler cancellation boundary; bounded socket wait and no partial byte-range resume, cache repair/retention follow-up. See DESMOU_T005_SYNC.md. Certification pending exact final CI.


D062 USER (2026-11-27): independent real detached windows for courses and supported features, connected to the main window with visible open-tabs/windows registry. D063 PROPOSED: single session/engine, stable view ownership, authenticated transfer, safe re-dock and recovery; evaluate OS focus and window restoration. No implementation or certification claimed by this documentation entry.


## R49 — OPUS follow-up: true drag-to-detach desktop docking (USER, 2026-11-27)
User tested the application and reported that the current pop-out does NOT open a separate desktop window: the UI instead shows a new tab with a truncated loopback URL /#popout fragment. This is user-reported actual behavior, not a reproduced diagnosis; the tested commit is not established. Treat R49 as OPEN even if headless popup CI passes. The intended interaction is IDE-style: drag an existing course/PDF/tool tab out of the main window and release outside the main window to create a real independently movable/resizable OS window; drag it back onto a dock/tab group to reattach. Explicit detach/return commands remain keyboard-accessible alternatives, not substitutes. Do not create a URL-labeled workspace tab or a second engine. Main Windows/Open views registry must list the actual detached view by title, activate it and support safe return; preserve view ID, page/zoom, filters and unsaved work. Opus is assigned the redesign/implementation and optimization of this behavior (OPT-030), including Chromium app-mode/native window lifecycle, drag threshold/preview/drop semantics, shared authenticated backend and worker budget, safe ownership transfer and platform-specific focus/geometry. Evaluate a dedicated desktop window host or controlled Chromium child-window launch if browser popup behavior cannot meet the requirement; do not weaken sandbox or introduce external browser navigation. Real headed OS tests: drag outside main, verify distinct OS window identity (not just a Playwright page/tab), move to another display, drag back, cancel drag, reject duplicate ownership, close/restart recovery, negative coordinates/DPI and unplugged monitor, active PDF cancellation and dirty editor preservation. Record exact OS/browser/HEAD and latency/RSS; headless tests alone are insufficient. No R49 completion or release bump implied. Defer this work to Opus per explicit user request; SOL may continue independent tasks on the current isolated branch with this gate retained.


## Active user direction — SOL / Extra High, larger delivery batches (2026-11-27)
USER: from now on use SOL at Extra High thinking effort for all DesMou development, including the previously Opus/Fable-labelled optimization, architecture and GUI work. This supersedes earlier reviewer assignments and the proposed handoff to Opus; the user selects the model/effort in the client. Work Mode is now the approved development environment (user revision, 27/11/2026); no subagents. Treat historical reviewer labels as backlog metadata, not a dependency. In particular R49/OPT-030 true IDE drag-to-detach/re-dock into real OS windows, multi-monitor and full UX redesign are now SOL responsibilities; preserve all physical desktop acceptance and security requirements. Prefer substantial coherent vertical slices and multiple sequential substeps per chat where feasible, not artificial micro-checkpoints. Read current Git docs and actual source first, implement/test/commit/push rather than only propose plans, fix failures and continue within authorized scope and verified gates. Keep separate branch/version and exact-HEAD CI rules, privacy gate and manual review, author attribution, no main/upstream writes, no public deployment/auth/account connection without required approval, no false certification or skipped security gates. If blocked, record exact evidence, retain open acceptance items, deliver useful tested work and provide the next self-contained continuation prompt. Do not wait for a different model to implement a feature. Do not automatically switch model or claim background execution. S004–S007 and the existing roadmap remain authoritative; no waiver of T006-A exit gates or authorization for unrelated work implied.

## User-approved UX/discovery roadmap adaptation (27/11/2026)
Record S007 extension in DESMOU_UX_SEARCH_GUIDANCE.md (R50–R55): user-owned bot ZIPs are inspiration/reference for selective audited adaptation; Git-first shared solution workflow remains central. One coherent scoped discovery service and typed deep links, contextual study/editor/tool help, app-native Navigator and authorized community adapters. Optional semantic/external AI consultation is future expansion, no mandatory provider account or model. Preserve S004–S007 and existing acceptance gates; this amendment is documentation only.

## T006-A iteration 04 · 27/11/2026
| ID | Status | Decision |
|---|---|---|
| D064 | IMPLEMENTED CANDIDATE | Separate OS windows are same-origin auxiliary documents (`/aux.html`, no credential) opened by `window.open` from a user gesture; the main realm moves view DOM into them (`adoptNode`). One realm/engine/process tree, unsaved work preserved by construction, no child claim protocol or polling. Linux spike and headed Xvfb E2E: distinct X11 window, no location bar, no extra process. Separate-Chromium NativeApp kept behind `DESMOU_NATIVE_WINDOWS=1`; `#popout` child realm removed; no `--window-position/--window-size` on the main process. Physical/Windows/macOS gates OPEN. PCL used as pattern only (PolyForm Noncommercial); no code copied. |
| D065 | USER | SOL and Opus alternate per chat under identical rules (supersedes SOL-only and defer-to-Opus wording). |
| D066 | IMPLEMENTED CANDIDATE | Layout schema v4 extends v2/v3 (areas left/right/bottom as groups 0–2, extra float/window groups, per-view anchor, bottom size, group-id maximize); client and Python migrate v2/v3; saved separate windows restore as explicit reopen frames. |
| D067 | IMPLEMENTED CANDIDATE | Browser UI acceptance uses a seeded synthetic snapshot and a controlled offline transport; the live accountless read is a separate informational step that prints a redacted reason and never counts as a pass when unavailable. |
| D068 | PROPOSED | R56 Forum window + downloads Inbox (T011/T007). |

Correction 27/11/2026 (iteration 04 follow-up): the D064 window shell is `web/viewhost.html` + `web/viewhost.js` (first committed as aux.html/aux.js in 0ba21c5, now 6c459709754389dbe81f311f2649e4595abadfaa after the D069 rewrite). `AUX` is a reserved device name on Windows: the Windows Foundation and Portable jobs of that commit (runs 45957464212, 45957464092) failed at checkout. `tests/test_portable_paths.py` now rejects reserved, invalid and case-colliding paths.

| D069 | USER | 27/11/2026: at the owner's request the AI-assistant authorship was removed from the branch history. The two iteration 04 commits were re-created under the owner's Git identity, without co-author/session trailers and unsigned like the other branch commits, and `lab-desmou-0.6.0-shell` was force-pushed with a lease (main untouched): 0ba21c569372f4f12d7e515416ebea07184e7e24 → 6c459709754389dbe81f311f2649e4595abadfaa, d631c1cc9dbe0b6d4317c299ab63c27d9dee7410 → 9f831830c169fa3334c2380a1661d0d629e7d54a, trees identical. CI run IDs recorded for the old SHAs remain valid for those trees only as history; certification uses the new SHAs. Later commits use the owner identity. |
| D070 | IMPLEMENTED CANDIDATE | PDF viewer lifecycle across separate windows: detach the `<img>` on unmount, release the cancellation response body, race `decode()` with unmount, retry a decode rejected by a cross-window move. Extra Chromium renderer after window cycles is the browser's spare renderer (attributed by experiment), not a DesMou process; no production switch added. |

## T006-A iteration 06 · 27/11/2026
| ID | Status | Decision |
|---|---|---|
| D071 | IMPLEMENTED CANDIDATE | While a separate window opens, the main realm checks the same-origin aux document itself (every 200 ms, at most 10 s) and attaches a `/viewhost.html` document that is `complete` with `#aux-root` when its ready ping did not arrive; the ping stays the fast path. Each rescue is recorded. Failure causes are kept apart in memory (no URLs): `blocked` (window.open gave no window, "Window unavailable; view retained in dock") and `load_timeout` (created, not loaded, "Window did not load; view returned to its default position"). Bounded opening check only; no persistent polling or child protocol (D064 unchanged). |
| D072 | IMPLEMENTED CANDIDATE | Loopback server listen backlog 64 (socketserver default 5). Each reply closes its connection, so concurrent browser requests are bursts of connections; Windows refuses connections beyond the backlog (network error in the browser, no server trace), Linux retries the SYN after about 1 s. Measured: 6/32 vs 32/32 burst connections with backlog 5 vs 64. The 8 request slots still bound concurrent work; loopback only. A browser disconnect (WSAECONNABORTED etc.) is not a render failure. |
| D073 | IMPLEMENTED CANDIDATE | Portable PDF worker diagnostic mode (`DESMOU_PDF_DIAGNOSTICS=1` in the parent-built environment): one redacted stderr record (stage, allowlisted exception class, wasmtime trap code, errno/winerror, slug for fixed trusted-host messages only), at most 512 bytes, strictly validated by the parent. `RenderFailure`/`RenderTimeout` carry categories; the server counts at most 32 redacted keys and never sends them. No sandbox, import, limit, deadline or HTTP contract change; `render(portable=True)` is a developer override that can only select the WASM worker. |
| D074 | FINDING | Correction of iteration 05: the Windows CI "Window unavailable" failures at 2e0131f/8c1b781 were read as popup blocking; with recorded causes (765e342, 40f57d6) no separate window was blocked and no window was hidden by occlusion. The 8c1b781 log is consistent with load timeouts (the placement poll succeeded, so window.open had returned a window). |

| D075 | FINDING | OPT-030 attribution by process role (iteration 07). (1) The +2 browser processes after cycle 200 in the CI 4x8 × 500 run at 20201f3 are `utility:on_device_model` and its sandbox `broker`: Chromium's on-device model service, started about 3–4 minutes into the session (absent from the 107 s 1x1 run), not a DesMou process; their PSS was in the total slope but in no role slope. (2) `--top-chrome-webui` marks Chromium's own WebUI renderer, which hosts the WebUI omnibox popup of every browser window, separate DesMou windows included. The sampler had counted it as `renderer` together with the page renderer, so the iteration 06 renderer figures mixed two processes. The sampler now reports `renderer:top_chrome`. (3) Locally (Chrome for Testing 153, 4x8, two runs to 300 and 500 cycles), the page renderer growth (+20–24 MB per 100 cycles, about 50–60 KB per window opened and closed) and the browser process growth (+7–19 MB) are inside the instrumented heaps (blink_gc capacity and malloc; live Blink objects +3.7 MB); no DesMou retention in the DOM, listeners or JS heap. (4) The local superlinear growth is intermittent (1 of 2 runs); its one role-separated observation (RSS 885 MB vs page renderer 321 MB) is in the top-chrome renderer. (5) Course views only vs PDF views only (4x8 × 300): page renderer +18.5 vs +29.5 MB per 100 cycles, so most of it is the per-window document cycle, not the PDF images. |
| D076 | PROPOSED | Production switch `--disable-features=WebUIOmniboxPopup,WebUIOmniboxAimPopup,WebUIOmniboxFullPopup` (DesMou app windows have no omnibox). Local single runs, 4x8 × 300: one process and about 40–100 MB fewer, detach-all p50 1568 → 1187 ms, steady slope unchanged. Not applied: needs the same-runner CI before/after on the current Chrome (`memory-attribution.yml`), Windows/macOS and a repeated local timing. |
| D077 | FINDING | Exam-scan fidelity classes (`tools/pdf_scan_fixture.py`): CCITT G4 at A4 300 dpi, JBIG2 generic MMR and arithmetic, Type 1 from a PFB, CID-keyed CFF CJK (Identity-H/V) render correctly and pixel-identically in the sandboxed native and the WASM renderer (local). A NON-embedded CJK font draws no glyphs in either sandbox (no CJK font inside; pdfium has no built-in CJK substitute); the page renders without error and the text layer is intact. No font access will be added to the sandboxes; a "fonts not embedded" notice is proposed for T007. |
| D078 | FINDING | GitHub Actions cost: DesMou is private, so its runs draw on GitHub Free's included $12 per month; public repositories are free. November use was $14.40 (independent count $14.39 over 142 runs: macOS $8.37, Windows $3.70, Linux $2.32); with no payment method GitHub stopped jobs instead of charging (billable $0). The runs for 7063650 did not start. One full push cost about $1. Earlier handoffs had not stated this cost. |
| D079 | USER | 27/11/2026: CI runs only manually. Every workflow has only `workflow_dispatch`; a push starts no job. Certification of an iteration = one manual run of Foundation, Portable WASM and Desktop browser on the exact final HEAD (about $1); `memory-attribution.yml` (about $0.5) only when OPT-030 needs it. Record run IDs and the run's head SHA. No push trigger, payment method or paid usage without a new user decision. |

## T006-A iteration 08 · 28/11/2026
| ID | Status | Decision |
|---|---|---|
| D080 | IMPLEMENTED CANDIDATE | Security finding and fix (backend scoped-capability review). The launcher passed the long-lived session secret on Chromium's command line (`--app=http://127.0.0.1:PORT/#<secret>:<lang>`), and on Linux every local account can read `/proc/<pid>/cmdline`. Reproduced locally at cdd76e4: a second, unprivileged account read the secret and got 200 from the private `/api/planner` (403 with a wrong value), so on a shared Linux machine (for example a university lab) another user could read or change the planner and layout or stop DesMou. Fix (b3180fe): only a one-time 256-bit launch ticket goes on the command line (`#boot:<ticket>:<lang>`, valid 30 s). The page exchanges it once at `POST /api/session-claim`, which also stands for `/api/ready`, so startup keeps one round trip. On Linux a claim (main window and NativeApp windows) is accepted only from a loopback socket owned by the same account (`desmou/api/peer.py`, `/proc/net/tcp` and `tcp6`); a failed lookup refuses. A replay of a consumed launch ticket stops the service (fail closed); a replay of a NativeApp window ticket revokes that window. Not covered: on Windows and macOS the owner of a TCP peer is not checked, and whether another standard account can read the browser command line there is unverified (`tools/launch_ticket_probe.py` checks it from a second account). The page still reads a plain `#<session>:<lang>` fragment for test harnesses that navigate over DevTools; no command line carries it. |
| D081 | PROPOSED | Serve the static sub-resources (CSS, JS, `/viewhost.html`; not `/`) as `private, max-age=86400, immutable` instead of `no-store`. They hold no credential or private data, and each launch has a fresh profile and a random port. Local single run, 4x8 × 300 course views (iteration 08): the memory slope is unchanged (renderer blink_gc +12.7 vs +13.2 MB per 100 cycles), so re-parsing stylesheets is not the per-window growth, but each separate window then needs no request: aux open → ready p50 148 → 118 ms, detach-all p50 1075 → 1003 ms (repeat in the iteration 08 report). Fewer connections per window open also lower the pressure behind D072. Not applied: needs the same-runner CI before/after on Windows/macOS, like D076. |
| D082 | FINDING | OPT-030 decomposition of the per-window page renderer growth (iteration 08, local, Chrome for Testing 153, 300 cycles × 4 windows each arm). Empty separate windows opened and closed the product's way (`tools/aux_lifecycle_probe.py`): blink_gc about 8.3 KB and live Blink objects 1.3 KB per window. Product cycle with one view per window (4x4): about 28 / 6.9 KB per window; with two (4x8): 33 / 8.1 KB. So about 20 / 5.6 KB per window come with DesMou's attach and the first view rendered in the new document, and about 4.5 / 1.2 KB with each further view. The growth is bounded by the reported heap sizes of Chromium's allocators (D083), and the same with the spare renderer disabled (one renderer process: blink_gc +13.0 vs +13.2/13.4 MB per 100 cycles, empty windows +3.2 vs +3.3), so it is the DesMou page renderer's. `renderer:top_chrome` fluctuated by tens of MB in the empty-window runs (76/88/118 and 70/101/92 MB). A mitigation must act per window; none is proposed without a before/after. |
| D083 | CORRECTION | Independent review of iteration 07 (parallel read-only chat, 28/11/2026, project doc `claude/DESMOU_ITERATION_08_INDEPENDENT_REVIEW_2026-11-28.md`), wording of D075, D082 and OPT-030. (1) R-05: a remainder ≤ 0 (private footprint or anonymous PSS minus the summed reported heap sizes) shows only that private memory did not grow faster than the reported allocator sizes, which ignore ownership edges and can overlap; read "inside the instrumented heaps" as "bounded by the instrumented heaps' reported sizes". (2) R-06: the role `renderer` holds 2 processes in every local sample, so the "page renderer" figures of iteration 07 are the role's sum; with the test-only `no_spare` arm (one renderer) the slopes are the same (iteration 08 report §3), so the second process carries none of the measured growth. (3) R-10: the cause of D075(1)'s two extra processes (a timer 3–4 minutes in, or a count of windows) stays a hypothesis until the idle probe runs. (4) R-09, N-04: the PDF view cost in iteration 07 Finding 3b is about 6.9 KB per move (13.8 KB per round trip), not 3.5 KB; the course-only remainder was +0.1 MB, not ≤ 0. |
| D084 | CLARIFICATION | Scope of D079 (review R-02): the manual-only triggers are in `lab-desmou-0.6.0-shell` (and branches made from cdd76e4 or later). `main` (0f77d8c) and the earlier lab branches still have `push` triggers (`ci.yml` on `lab-desmou-*`, catalogue replay, public sync), so a push to them, or a new branch made from them, starts jobs. No push to those branches without the user's decision; `main` changes only at a user-approved merge. |
