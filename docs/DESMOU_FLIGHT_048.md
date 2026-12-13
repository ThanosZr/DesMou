# DesMou 0.48 · Ibiza Flight

The existing automatic workspace choice (`street`) follows the current default. In Settings, choose the 30-second Ibiza film, Miami Ocean Drive 3D (`miami-3d`) or the original full panorama (`ibiza-poster`). Explicit Classic and legacy alternatives remain available. Driving still opens on the Ibiza route. The optional Miami engine uses its existing local installation.

## Playback

The film runs for 720 frames at 24 fps. The application serves a local 1280 × 720 encode in MP4 or WebM, with ambience on the video and a separate AAC or Opus instrumental score. No remote media service is required. Music starts off, repeat starts on, and each preference is kept in the workspace. Browser audio policy can require another click. Effects start muted per player. With repeat disabled, the last frame holds until Replay. Reduced motion uses the local image. Pausing, hiding the page, opening a drive or leaving the view stops playback. A short hidden transition can keep the player for the next redraw.

The standalone 1920 × 1080 edit includes the entire mix. The opening uses projected coastal artwork, articulated flight surfaces and moving water. The second rig renders a road, two cars, roadside vegetation and a hillside settlement. The end retains the sea behind the logo. This is a rendered, fictional landscape. Keep the earlier Spyder Pearl film as a visual benchmark for the real-time driver, car, coast, houses and café. Visual acceptance requires matching footage and the owner's judgement.

## Verification fixes

At bf16632fad92953e2363d94e63f13842332e4a5e the macOS WebKit profile test did not see the LAN dialog. Forcing a poll redraw between pointer down and click reproduced a lost click locally. Defer the redraw of the pressed profile panel until release, then read the latest state. The browser test forces the same redraw during the click. The flight controls also have explicit hover colours to preserve contrast when a switch is off.

The live public-source probe lost the original Unavailable exception when the second read fell back to the first cached snapshot. Require live data on both reads, preserving the transport reason for reporting. A failed live read remains unavailable, with the original CLI status 3 and the existing informational annotation in browser CI. Integrity errors and unexpected offline returns remain fatal. The desktop continues to recover offline.

## Checks and boundaries

- Compare per-wheel distances and steering in both directions. Verify stationary steering and reversal in the Node checks. The browser test checks tyre contact, four rigs and driver poses.
- Exercise startup, Home, sound toggles, reduced motion, seeking, replay, the full panorama and Miami. Check media ranges, hashes and settings. The media source notes are in web/ocean-drive/credits.html.
- In Study, select a heading and use Up, Down, Home or End. Search notes without accents or include the solution steps after revealing the answer. Save with Ctrl+S or Command+S. The browser may prompt before unloading unsaved work. The separate close confirmation and per-step conflict review still apply. No crash recovery or cross-collection search is claimed.
- Check Foundation, portable WASM, package and Browser including PDF on the lab commit. Look up live run results by push SHA. Keep all lab branches.
- R52 requires the configured sandbox, a licensed submission and real independent participants for review, merge and signed-out verification. The local synthetic test covers the app portions. A real student study session is still needed. School service readiness follows D462. Live rollout and remote validation depend on access to that service.
