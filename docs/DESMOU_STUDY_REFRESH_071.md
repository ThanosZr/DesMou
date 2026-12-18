# S007 · Refresh a changed list of studies · 0.71.0

## Starting point

On 18 December 2026 main and the retained 0.70.0 lab resolved to `ac5c1ff3b7ee0b53e0d7174f6f06a2582e5a9ac9`, tree `28f39c36bb123ebf779dbda0a96481c6f50a97cf`, including D571. The owner approved the earlier two-commit fast-forward. Checked the 24 successful checkouts on that SHA without another run. [Foundation 4](https://github.com/ThanosZr/DesMou/actions/runs/50182888366), [Package 3](https://github.com/ThanosZr/DesMou/actions/runs/50182888382), [Portable WASM 3](https://github.com/ThanosZr/DesMou/actions/runs/50182888266) and [Browser 14](https://github.com/ThanosZr/DesMou/actions/runs/50182888283). Only Windows WebView2 needed the second attempt. These results belong to the parent. Verify the four new runs separately.

## Working through a conflict

1. Open a published Markdown problem with matching statement images and multiple local studies. Display progress for one or more rows and open the statement preview.
2. In another window save a change to a listed study. With cross-window notifications the chooser discards the old results immediately on receipt. Otherwise the server rejects an outdated selection or request for progress.
3. Press **Ανανέωση λίστας** or **Refresh list**. The first page replaces the old list. Focus moves to the first match when available. Choose progress or continue explicitly. A changed publication requires reopening the source.
4. Check that no previous counts, images, drafts, solution steps or notes appear automatically. Paging clears counts. Closing the dialog cancels preview work. Stored work stays intact.

## Boundary

A same-origin BroadcastChannel carries the superseded revision only after a successful study save. The active chooser observes its original, current and visible revisions. This is a hint. Server-side checks remain authoritative. A generation counter rejects late results, stale controls cannot act and reset revokes preview URLs.

The exact refresh shape is `{id, fingerprint, slots, refresh: true}`. It alone can look up the latest original guard. Under the workflow lock, verify the original study, repository, path, Markdown SHA, complete published image set and requested slots again. Return first-page metadata with original and current guards. There is no progress query, selection, implicit write or network request in this operation. Requesting the original, current variant or an older match is a separate action. The new client guards both an existing current variant and its absence. Public data changes fail closed. See [0.70](DESMOU_STUDY_PROGRESS_070.md) for private fields and [0.69](DESMOU_STUDY_MATCHES_069.md) for matching rules.

## Local verification and remaining checks

Windows, Python 3.12 and Chrome 159. The final focused Python run collected 198 tests, 191 passed and seven were skipped by their platform or privilege conditions. The wider workflow check hit Windows CredWriteW error 5 locally. Verify that test in both Windows Foundation jobs. Ran 84 Node commands and both relays. Checked two windows at 390 CSS px in Greek and English with two and eight matches, paging, focus, stale actions, repeat refresh and hidden content. Ran the study window and offline recovery exercises. One local PDF preview wait timed out under concurrent load. The unchanged retry recovered page 768 of 768 and page 4 of 5. No test or deadline was relaxed. The [exercise](DESMOU_SOLUTIONS_DEMO_071.md) uses simulated participants only.

On the parent, macOS WebKit had 351.49 ms remaining in the 10 s mixed PDF budget. An optional Windows Chrome profile failed at authenticated readiness with only spawn observed. Check the new failure markers `connection` and `first_get` before drawing conclusions. Even a rejected GET can set them. They identify neither the browser nor an authenticated user. Keep the existing successful profile contract. See [OPT-094](DESMOU_OPTIMIZATION_03.md) for the separate synthetic benchmark.
