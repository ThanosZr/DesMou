# DesMou 0.53.0 — Sirtaki · Entry & Home

15 December 2026 · implementation evidence and handoff (D496)

## Owner-approved boundary

The owner approved the **final 30-second Sirtaki master** and ended film production. This slice changes its delivery/UI, **not the composition, camera, cut, dialogue or final frame**. On both Entry and Home, the default is the film; the second main choice is a still, with a choice between the earlier full 2048×682 Ibiza panorama and **the actual final Full HD toast frame**. The Home panorama stays complete rather than being cropped to 16:9. The original film master and two uncompressed WAV stems are excluded from Git. The interactive 3D engines/drive remain as existing alternatives, deferred for later work.

## One persistent menu, both views

A top-right restrained rail contains ▶ (film), ▧ (photo), and **←**. The arrow expands the options panel **to the left**, not over the centered content. A click on a main icon also switches mode. The photo options are Panorama / Final Full HD toast; the film controls are global sound on/off, independently enabled music and effects, play/pause, replay from 0, and automatic repeat. On no-repeat the final frame remains clear (not blurred or replaced by a separately painted image or logo). The approved video is the only layer containing the closing title; no extra animated or still logo is put over that last shot. Reduced-motion mode retains a still fallback; no forced autoplay.

Choices are stored via the **existing versioned private `workspace` settings** API, which detects revision conflicts. Not a bare `localStorage` value, URL parameter, public account or remote request. New fields: `workspace.home_photo` (`panorama|toast`), `flight_sound` (master boolean), `flight_effects` (boolean), alongside `flight_music`/`flight_loop` and `scene_engine` (`street|ibiza-poster`). Defaults: video, panorama when still, muted overall, separate music/effects enabled behind the muted master, repeat on. Existing saved `flight_music` and `flight_loop` are never silently overridden. The v1 schema upgrades missing fields with defaults while refusing unknown or invalid values. The initial HTML response reflects saved choices before the asynchronous settings fetch.

## Source of the exact media and deployable renditions

| Asset | Runtime representation | Bytes | SHA-256 |
| --- | --- | ---: | --- |
| Approved master | **outside Git**, `DesMou-Sirtaki-Final.mp4`, 1920×1080/30 s | 71,241,984 | `dce252cb955e8856dc6dbaf1f13caeccc9c19cd1ceb85371634d9ecd52320445` |
| MP4 stream | `sirtaki-final.mp4` H.264, no embedded sound; Git `part01`–`part06` | 12,711,982 | `13d2233ba88645f708daea7a10eeb85f5c0319d2ba36baca8e5134dcde23233a` |
| WebM fallback | `sirtaki-final.webm` VP9, no embedded sound; Git `part01`–`part04` | 7,700,226 | `1b6083cc03f5ea19390bfe5196d27bde2cfd00212c2601790a7f58079de7e6ef` |
| Music AAC | `sirtaki-music.m4a` | 491,080 | `9a2871ae3a1b932c916d933f8dd145d1c6bdf61625e7719b185abf807a940921` |
| Music Ogg | `sirtaki-music.ogg` | 412,064 | `d3cc5f3c1ddb7fc3f708089140572520f8daff3c8fe27dd` |
| Effects AAC | `sirtaki-effects.m4a` | 487,848 | `d4e323ee033397ef05a9c4c029fc76501847e76a1872664abfeaf06276f9ffbe` |
| Effects Ogg | `sirtaki-effects.ogg` | 325,189 | `00681ce338f1c05464147ba7fa160c44910be91206d91550e2a57cb0031363c3` |
| Final photo | `sirtaki-frame-0719.webp`, exact source frame encoded in WebP | 300,392 | `e24872b1d22b8e1754e666bc8151e516aeb0ef716cba94758079b335d4737098` |
| Previous panorama | pre-existing `ibiza-home.webp`, 2048×682 | 146,010 | `6d5ee20e87c35d7d4018728f3d5d497b658020f7af53aa89a877626382f9d57f` |

**Important:** GIFs, synthetic mock images and relabeling the 3D screenshot as a film are not substitutes. The user-approved master is the reference. Runtime renditions re-encode its frames and separate its two provided audio channels. Differences in codec quality are technical compression, not new scenes or altered story.

### Why the MP4/WebM in the repository are split into parts

The connected GitHub upload transport has a limited message size. The two exact runtime bitstreams are sliced into **Git blobs of at most 2.4 MB**, with each part's SHA-256 and length pinned in `tools/privacy_check.py`. `desmou/core/media_parts.py` treats parts as **one immutable seekable local file**, supports HTTP byte ranges across boundaries and returns 404 for incomplete parts. `desmou/api/server.py` serves the familiar same-origin URLs `/ocean-drive/media/sirtaki-final.mp4` and `.webm`, including `Range` and `Content-Range`. This requires neither network/CDN nor a new video parser/decoder or runtime write to a source directory. When a full file is installed externally, the helper can serve it unchanged. No master/temporary `.b64.txt` transfer files enter Git.

## Acceptance / independent checks

- Exact media: `ffprobe` on both encodes, 30 s, video-only, stems stereo and aligned; verify exact SHA-256 of stitched shards against table above. Manually compare the master and the last frame for story accuracy. Do not equate programmatic checks with owner's visual approval.
- Private schema: `python -m unittest tests.test_settings tests.test_media_parts -v`, existing upgrade/conflict cases, invalid photo/audio booleans. JavaScript: `node tests/test_settings_js.js && node tests/test_sirtaki_js.js && node tests/test_ocean_js.js`, syntax checks of the edited modules. Privacy: `python tools/privacy_check.py --tracked` **on the final Git SHA**, with the new binary asset pins; manual source and metadata review supplements it.
- Local HTTP: `Range: bytes=0-31`, a range crossing 2,400,000, a suffix range, and malformed-range 416; verify no path-traversal or outbound media URL.
- Browser (real): Entry and Home at **390×844** and **1440×900**. Check ↔ panel direction, controls and tab order/Escape/keyboard, saved video/photo and both still choices after restart, sound stem enable/disable, AV sync after replay/pause, last frame held when loop is off, loop on returns to 0; reduced motion, route/tab churn and no duplicate player or memory leak. Run at least Chromium and WebKit when available; local smoke is not human approval.
- CI: read all four workflows at the **exact final SHA** (Foundation, Browser, Portable WASM, Package); a previous successful run never certifies this candidate. Do not re-run older concurrent workflows or force green by disabling checks. Record any pre-existing flakes separately from new regressions.

## Still-open roadmap after 0.53

**CI:** 0.52's Browser job was not fully green (live-browser aux window on Linux X11, WebKit cover-page author on Ubuntu, WebKit course popup on macOS). Diagnose exact failures before a narrowly scoped fix; leave test gates intact. **S007:** continue the private, revision-aware search/attempt workflow and measured incremental rendering; do not make study attempts public. **R52:** real approved, licensed Markdown submission and two independent authorized reviews on the sandbox plus branch protections and signed-out UI are still open, not self-certified. **PDF:** profile and address the actual editor/export checks and the WebKit author issue without disabling supported engines; no unreviewed content publication. **School infrastructure (D462):** ready to pilot on an authorized School machine only after a real endpoint exists; never claim a server was deployed. The 3D work remains deferred.

Git order: create dedicated `lab-desmou-0.53.0-sirtaki-home` from certified `lab-desmou-0.52.0-brisa` at `c54ee4292a2fb5ba35acc79af219035238f97c42`; retain 0.52 and other labs; **one final candidate push/CI**; no fast-forward of `main` without a new owner approval. If any gate is not run, mark PARTIAL/BLOCKED, don't silently claim PASS.
## CI correction and PDF follow-through

The first candidate run `49442032058` exposed one integration-test ordering regression: `tests/test_web_globals_js.js` still asserted the pre-Sirtaki script order. The strict set and order now include `/sirtaki.js`; no assertions are removed. A new fully offline `tools/sirtaki_e2e.py` drives a real browser, changing the still, checking the true 1920×1080 frame and verifying server-side persistence across a new browser session, independent audio/loop settings, reduced motion and same-origin assets. The Home player's video/photo transitions preserve the open menu instead of remounting. The existing browser suites remain intact.

The WebKit/PDF follow-up in `web/doctools.js` reads actual cover form controls on the Save gesture before writing a LaTeX `titlepage`. This is a targeted fix candidate for the previous Linux WebKit missing-author issue; its status remains **pending CI**, distinct from the original Sirtaki video approval. The existing cover/PDF acceptance gate is retained and not relaxed. R52 licensed real-content participants and School infrastructure hosting still require external authorization.
