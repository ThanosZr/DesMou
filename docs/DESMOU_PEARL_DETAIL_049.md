# DesMou 0.49 · Pearl detail and saved study notebook

## Scope and baseline

The owner requested continued interactive 3D work against the existing Spyder Pearl visual reference, together with the pending S007 and R52 roadmap. The base is certified 0.48 main and lab SHA `4132f5d96ec1e82a7c014d656a7060e5d1641919`: Foundation 49178376000, Browser 49178375999, WASM 49178376039 and Package 49178376065, 21 successful jobs at that SHA. Live refs and job checkout SHAs were read before work.

The candidate branch is `lab-desmou-0.49.0-pearl-detail`. The final commit and its actual CI results belong in the handoff after verification. Main promotion has not been authorized for this version. All existing lab refs are retained.

Ibiza Flight remains the default Entry and Home presentation. Miami 3D and the poster remain alternatives. The work below affects the interactive engine and local study tools.

## Interactive scene

The car remains an independent vehicle assembly with an independent articulated human attached through the existing seat, wheel and pedal anchors. It is not a new scan of the reference car. The Ibiza roadster uses a pale blue pearl finish, restrained iridescence, clearcoat and derivative-filtered surface detail. Leather and cloth have separate roughness and texture scales; the driver has beige clothing, matching trim, rigid sunglasses and filtered facial microdetail. Camera choices and the existing driven-wheel/suspension model remain available.

The near village houses have wall openings, recessed glazing, stone reveals, shutters, coping and rain pipes. A café at route station 69 has an explicitly carved terrace, original furniture, cups, ivory parasols and plants. Roadside vegetation is cleared from the entrance. Two, three, four or four articulated seated people are constructed for Low, Medium, High and Ultra respectively. Their seat/foot anchors are fixed while breathing, head movement, blinking and small wrist gestures use different phases. Pose evaluation is bounded to 24 Hz nearby and 12 Hz farther away. Actors beyond 55 m are hidden. No extra animation loop is introduced; pause, hidden-view and reduced-motion behavior use the existing scene loop.

Paint reflections update at 40 m route cells. At most one street target per light preset is retained; the previous target is disposed after materials switch to the new target. Probe resolution is 64 pixels, or 128 at Ultra. This adds work at cell transitions and requires physical-device frame-time review.

All new meshes and surface fields are original procedural code. Existing audited human, car and terrain assets are reused. The reference film is used privately for visual comparison and is not copied into the public source tree. No production dependency was added.

## S007: saved notes across problems and revisions

Open **Documents → Studies and notes** or the same button in the GitHub workflow. Search titles, source paths, repositories, exact source SHAs and saved note text without case/accents. Read the notes of the selected record, then choose **Copy to Documents** to create a private editable Markdown document.

The copy contains the saved notes and their exact source provenance. It does not import the source solution, include unsaved drafts, create a submission or change any review status. Literal text fences preserve code-like or HTML-like notes safely. A revision guard refuses to copy a stale snapshot; the person rereads it first. Retrying editor refresh reuses the already created document within that dialog action.

| Bound | Value |
|---|---:|
| Query length | 160 characters |
| Current records read per storage page | 64 |
| Result rows per response | 25 |
| Snippets per result | 3 |
| Characters per snippet | 240 |

Pagination advances even when a page has no matching records; the next button can therefore follow an empty page. This is a bounded recent-record scan, not a relevance-ranked full-text index or a snapshot of concurrent edits. No migration, startup index, remote fetch or external publication is added. Notes remain local to the person's workspace.

This completes a product slice of S007 T004, T006-A and T007. Unified discovery, representative-student usability and the wider epics remain open.

## R52: actual sandbox status

A fresh read-only check on 14 December 2026 returned **3 PASS, 3 INFO, 6 FAIL and 1 WARN**. The public organization sandbox is reachable. The roles file and CODEOWNERS are missing; the PR template is absent; the default/submission rulesets and required branch enforcement are not ready. No sandbox write was performed.

The live gate still needs a licensed submission, a Solver, two independent Reviewers, a Coordinator, approval of the same revision, a verified merge and the stamped course row visible signed out. Local tests use an explicitly fake GitHub and synthetic fixtures. The notes-to-editor action helps prepare work without claiming scientific approval. School infrastructure readiness remains governed separately by D462.

## Verification

- Eight study unit tests cover cross-revision search, accent handling, bounded/empty pagination, tombstones, literal note export, revision conflict and absence of GitHub writes.
- Browser study acceptance covers a real two-page PDF, 390 px layout, revision conflicts, saved/unsaved separation, safe note display, local search and creation in Documents. Its GitHub is explicitly FAKE.
- All 82 Foundation JavaScript commands and the ocean-drive ES module syntax checks passed locally.
- Full local Python discovery ran 957 tests with 8 skips and 19 TeX subcase failures. The same 11 document and 8 SyncTeX failures reproduce on the unmodified base: this host lacks `xelatex.fmt`/`pdflatex.fmt`. No product change or test waiver was made for that environment. Require the final configured CI runners to pass these cases.
- Human-model acceptance measures skin weights, 70 steering/braking poses, wheel/seat/pedal contacts and generic walk/sit transitions. The café extension checks 120 conversation updates, stationary seat/foot transforms, distant culling and reduced motion. Software WebGL is not physical-GPU qualification.
- The complete Ocean Drive browser gate is locally blocked at the live-background screenshot in this headless-shell runtime. The identical screenshot timeout reproduces on the unmodified 0.48 base. The harness is unchanged; final CI must pass it. The gate checks the default presentation, explicit alternatives, route/camera choices, physics, moving wheels and scene lifecycle. Require no browser or shader errors.

[Raw local evidence](evidence/opt077_pearl.json) records the opening and human/café measurements. The same 1280 × 720 High-quality opening submitted 204 → 228 draws and 1,117,685 → 1,150,858 triangles. Single-launch first-frame observations were 14.04 → 19.04 seconds on SwiftShader. The extra detail therefore has a visible cost; these shared-host observations do not establish hardware performance. Café contact checks passed all 120 updates with zero anchor drift. Capture actual stills or controlled motion with `python -m tools.pearl_review --core ENGINE_PATH --browser CHROMIUM --output OUTPUT --motion`; use the same harness with the base worktree on `PYTHONPATH` for comparison. The review clip animates authored geometry at controlled sample times and is not real-time frame-rate or physics evidence. Run the existing four workflows on the final lab SHA before reporting CI success. A green build does not certify photorealism.

## Remaining visual acceptance and next step

The interactive driver, car silhouette, vegetation and lighting remain visibly below Spyder Pearl. Review the actual renderer stills and moving comparison before claiming visual acceptance. Prioritize a physical-GPU drive through the populated café, first-frame timing, frame-time percentiles at reflection-cell transitions and memory after close/reopen. The denser actors and detailed façades carry real geometry/shader cost. Use that result to choose shared distant human geometry or lighting/shape refinement before adding more detail. R52 setup and real-role acceptance can proceed independently when the owner supplies the participants and repository configuration.
