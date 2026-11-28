# DesMou T006-A · iteration 11 — R56 Forum window and downloads Inbox (28/11/2026)

Branch `lab-desmou-0.6.0-shell`, package 0.5.0, base `0e057f5` (tree `1a4ecf1c…`, verified live: main `0f77d8c` unchanged). USER choice D094; design D095; finding D096. Working mode D093: build, check that it works, deliver; detailed checks and CI later, per piece and per branch. CI PENDING (D079, allowance resets 1/12).

## 1. What was built

**Settings (private, v1, D090 style).** `forum.window`: `browser` (default, the iteration 10 behaviour: Forum links open in the system browser) or `app` (the DesMou Forum window); `forum.keep_signin`: `false` (default: a temporary Forum profile, removed when the window closes) or `true` (kept in `<root>/private/forum-profile`). A value saved by iteration 10 lacks both keys: `desmou.core.settings.upgrade` fills their defaults when it is read, so it stays `saved` instead of becoming `unsupported`.

**Forum window** (`desmou/api/forum_window.py`). With `window = app` and a known Chromium (the one DesMou started with; none with `--browser`), `/api/open-external` opens the link in an isolated app window: its own profile and process, started with the Forum address only, without the DesMou window's offline switches (it browses the real web: system proxy, Safe Browsing for downloads). Later links are handed to the same instance. Before it starts, DesMou writes only the download preferences of that profile: downloads go to the Inbox without a prompt, a PDF is saved instead of shown in the window, no downloaded type opens automatically. The window closes when DesMou stops. "Forget the Forum sign-in" deletes the kept profile (refused while it is in use).

**Inbox** (`desmou/api/inbox.py`, folder `<root>/private/inbox`). Listing: that folder only, not recursive, regular files only, never through a link, no hidden files or partial downloads (`.crdownload`, `.part`, …), at most 200 entries newest first; a file changed in the last 2 s is shown as "still being written". Per file: SHA-256 (at most 256 MiB hashed per listing, cached by name/size/mtime/inode), size, a type sniffed from the first bytes (PDF, image, document, archive, text, program, other) with warnings for programs/scripts ("DesMou never runs it") and for a PDF name/content mismatch, and the download host where the platform records it (host only). Files over 64 MiB are listed but not hashed, previewed or attached. Actions, all explicit: **Preview** (PDF only, the same sandboxed renderer and 32 MiB limit as public PDFs, by SHA-256), **Attach to a course** (course, optional year/period from the catalogue, optional problem label; a content-addressed private copy in `<root>/private/files/<sha256>`, mode 0600, and a private Library record of kind `attachment`; the same file attached to the same target again is not duplicated), **Discard** (two clicks; deletes the Inbox file), **Show folder** (the folder itself in the system file manager), **import** by the file chooser or by dropping files on the drop zone or anywhere in DesMou (a dropped file never navigates the app window away). A client names a file only by its exact listed name and its SHA-256, checked against the folder's actual entries.

**Course page.** "Your files": the course's attachments with year/period/problem, Preview (PDF) and Remove (two clicks; the private copy goes when no other attachment uses it).

**GUI.** Inbox view (kind `inbox`, singleton, PCL card tools like every view), toolbar button with the number of Inbox files, Forum view card and wording per mode, settings controls, Navigator ("άνοιξε τα εισερχόμενα", "open my downloads inbox"), EL/EN. Document views accept a private file reference `{file: <sha256>, name}` (layout v4 validation, NativeApp scope unchanged); such a view has no public download button.

**Polling (bounded).** One listing after startup (for the count); every 3 s while the Forum window is open; every 10 s while an Inbox view is shown; otherwise none. One Inbox request at a time on the backend (429 otherwise).

## 2. Threat model (R56 required it before implementation)

| Asset / boundary | Threat | Control |
|---|---|---|
| DesMou session and private API | The Forum (external origin) or the Forum window reaches the local API | Separate process and profile; the API needs the session header and DesMou's exact Origin (unchanged); the Forum window is never given the ticket or session; responses carry no CORS headers. |
| Forum sign-in | DesMou reads or leaks Forum credentials | DesMou never reads the profile (only writes its download preferences before start), injects no script, automates no sign-in; temporary profile by default; kept profile only by opt-in, deletable. Cookies are protected as in any Chromium profile of the account (OS keyring where available); DesMou adds no encryption claim. |
| Forum terms (robots.txt disallows automated fetching) | Scraping or automated access | DesMou makes no request to the Forum; the Forum window is the person's own interactive browsing, equivalent to the system browser of iteration 10. Reading, indexing or posting stays out (T011 adapter needs permission). |
| Downloaded files | Automatic execution or parsing | Never opened or run by DesMou; `extensions_to_open` cleared; PDFs only through the sandboxed renderer (Linux seccomp worker / WASM) with the existing limits; other types only listed, copied or deleted; program warnings. |
| Inbox folder | Path traversal, links, devices, alternate streams, huge or endless files | Exact entry names of a fresh scan only; no `/`, `\`, hidden or control characters; links and non-regular files ignored; size caps; hashing budget; partial files ignored. |
| File names | Markup or spoofing in the UI | Shown with `textContent` only; imports cleaned (last path part, NFC, no control/bidi characters, Windows reserved names prefixed, 120 characters). |
| Private copies | Leak into portable/community scopes | Stored under `private/`, mode 0600, records of kind `attachment` in the private Library; never part of portable or community payloads. |
| Source hint | A download address carries a session id | Only the host is kept. |
| Residual | The app window can follow links to other sites; any process of the account can write the Inbox (as with Downloads); the Forum window keeps Chromium's own network services | Accepted and stated; the source host is shown when known. |

## 3. Checks run (local, Linux, Python 3.13, Chrome for Testing 153)

- `python -m unittest discover -s tests`: 230 tests OK, 2 skipped. New `tests/test_inbox.py` (22): names, sniffing, listing rules (partial, hidden, links, directories, invalid names, settling, too large, budget, limit), xattr host only, exact-entry find/discard, atomic unique import, attach/duplicate/detach and store clean-up, invalid requests copy nothing, attachment record validation, preview bytes by hash, Forum window command (no weakening or offline switches), download preferences (fresh, kept, broken), temporary and kept profiles, settings upgrade of a stored iteration 10 value, layout refs, HTTP routes (session/Origin, import rules, attach, real PDF raster of a private file, discard, remove, reveal, forget) and Forum links by mode.
- JS: syntax of every script; `test_settings_js` 89, `test_navigator_js` 40 (2 new), `test_pdf_js`, `test_web_globals_js` 1468 (script order with `inbox.js`), `test_workspace_js` 61, `test_discovery_js`, `test_portable_js` 20.
- `tools.inbox_e2e` (headless, synthetic, offline): passed; PDF preview from the Inbox 291–307 ms to a painted page; listing of 200 files p50 7.5–8.9 ms, p95 9–14 ms after the first.
- `tools.inbox_e2e --part forum-window` (headed under Xvfb as a non-root account, real Chrome for Testing 153, a local test page instead of the Forum): the download reached the Inbox without a prompt in 0.8–1.8 s, no partial file left, listed as PDF, the temporary profile removed after the window closed. Source host: none (D096).
- `tools.settings_e2e`, `tools.navigator_e2e`, `tools.browser_e2e`: passed. Course list refresh (R57, real list with DOM, headless): 2000 courses p95 7.2–9.2 ms, 200 courses p95 0.9–2.1 ms.
- Not run (D093): Windows/macOS, the Forum window against the real Forum, a kept-profile sign-in, headed aux windows, CI.

## 4. Limitations and open items

- Source host: Linux Chrome for Testing 153 records no `user.xdg.origin.url` (D096), so the host is empty there; Windows reads Zone.Identifier `HostUrl` (not run); macOS has no reader yet.
- The Forum window needs the Chromium DesMou started with; with `--browser` links open in the system browser.
- A file dropped into the Inbox by the file manager while nothing polls appears at the next listing (Refresh, opening the view, or the Forum window).
- R56 items not done: per-file "attach to an exam or problem record" beyond the course + year/period + label; the Forum permission review for anything beyond interactive browsing (T011).
- The project-level reference `DESMOU_T006_WORK_ITERATION_10.md` in R57 pointed to a file that was never committed; iteration 10 is recorded in D090–D093 and the project handoff, and R57 now points to `tools.settings_e2e` and this document §3.
