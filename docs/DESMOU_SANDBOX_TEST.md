# DesMou · Real test of the Mplas workflow on the sandbox (T009/T010 gate; USER D135, D141, D164)

Branch `lab-desmou-0.9.0-workflow`, base `aa10f51` (tree `73eaf1f`), package 0.5.0. **Evidence class so far: MOCK only.** This document holds the instrument and, once the owner has done steps 4–8 of `DESMOU_SANDBOX_SETUP.md`, the REAL (read-only) results from GitHub's own records of the sandbox. A row becomes REAL only from a read of github.com, never from the fake GitHub or from what DesMou's page showed.

## 1. State read live (29/11/2026, about 12:00, D164)
- `desmou-sandbox/desmou-solutions-sandbox` (anonymous `git ls-remote`): only `refs/heads/main` at `5cc9978` (the README of step 2), no other branch, no `refs/pull/*`. Steps 1–2 were done on 28/11. Steps 4–8 are not done yet: the files of step 4 would be a new commit on `main`, and step 8 would add `submissions/…` and `refs/pull/1/head`. Step 3 only changes the owner's own DesMou.
- Nothing was written to the sandbox, and the session connected as no account.
- Read again on 29/11/2026 at about 13:35 (D170, anonymous `git ls-remote`): the same, only `main` at `5cc9978` and no `refs/pull/*`. The owner's guide in DesMou now says what steps 4–5 need and what to send after step 8 (D171). Nothing was written to the sandbox.

## 2. What the gate needs and how each item is checked
| # | Gate item (D135, `DESMOU_T008_SLICE_01.md` §5, `DESMOU_SANDBOX_SETUP.md`) | Checked by | Status |
|---|---|---|---|
| G1 | The kit's files on `main`: a valid `.desmou/roles.json`, `.github/CODEOWNERS` as the kit makes it from the roles, the PR template, no `rulesets/` folder | read-back F1–F4 | waiting (step 4) |
| G2 | Both rulesets imported, **active**, rules and conditions as in the kit; bypass lists (main: none; submission branches: the admin role) | read-back S1, S2; bypass lists by the owner in Settings → Rules (S1b/S2b are UNKNOWN to an anonymous reader) | waiting (step 5) |
| G3 | What GitHub enforces on `main` (pull request only, `required_reviews + 1` approvals, a code owner, stale approvals dismissed, last push approved by another person, threads resolved) and that creating a branch is restricted except `submissions/…` | read-back B1, B2 | waiting (step 5) |
| G4 | Sign-in with the App's device code, with the client ID only (no secret, no private key) | the owner in DesMou (step 7: «Συνδεδεμένος ως @…») | waiting (steps 6–7) |
| G5 | The first pull request made by DesMou: branch `submissions/<12 hex>` in the sandbox itself, into `main`, no rule or role file changed | read-back P1–P4 | waiting (step 8) |
| G6 | GitHub blocks the merge while approvals are missing | read-back P8 (`mergeable_state` `blocked`); the refusal text of the owner's «Δημοσίευση» before the approvals (a write, done by the owner) | waiting (step 8) |
| G7 | Approvals counted wherever they are given (github.com, GitHub Mobile); the author's own never counts; an approval goes stale after a new push | read-back P6–P8 after steps 9–10 | later |
| G8 | The key issued at the coordinator's approval and verified against github.com; the Forum PDF matched by its blob id | read-back P9, K1 (`--key`) | later |
| G9 | A member signs in with a fine-grained token on the organization's repository (D137) | a fellow student, optional | later |

## 3. The instrument: `tools/sandbox_readback.py` (D166)
- Commands: `python -m tools.sandbox_readback --repo desmou-sandbox/desmou-solutions-sandbox` (set-up only) and `python -m tools.sandbox_readback --pull https://github.com/desmou-sandbox/desmou-solutions-sandbox/pull/<n> [--key "<the key line>"] [--out report.json] [--raw calls.jsonl] [--json]`.
- About fifteen GET requests, no token, through `desmou.workflow.github.Http` (GitHub's hosts only, bounded answers, no redirect). A wrapper refuses any method other than GET and any token, so the tool cannot write. GitHub allows 60 anonymous requests an hour per address.
- What it reads: the repository (public, owner type, default branch); the four files of the kit and the absence of `rulesets/`; the rulesets list and each ruleset's detail, compared with `desmou.workflow.sandbox.ruleset_main` / `ruleset_branches` (extra parameters GitHub adds are ignored); the rules in force on `main`, on `desmou-readback-probe` and on `submissions/000000000000` (the branches need not exist); the pull request, its reviews and files, DesMou's own state from those records (`model.evaluate`), GitHub's `mergeable_state` set against the approvals of the head, and the key DesMou would issue (`key.issue`) or the check of a given key (`key.verify`).
- Results: PASS / FAIL against the expected set-up, WARN, INFO, UNKNOWN (not shown to an anonymous reader). Exit 0 with no FAIL, 1 with a FAIL, 2 if the repository or pull request could not be read. The text output says "MOCK (fake GitHub)" or "github.com, read-only".
- It cannot show that GitHub *refuses* something (a merge, a direct push): that needs a write, by the owner, or by the session with the owner's approval.
- Privacy: the report and especially `--raw` contain the logins of the four people in the test (public on GitHub, but theirs). They stay out of the repository unless the four agree; this document records the results by role (owner, solver Α, reviewers Β and Γ).
- Reach: from the development session, GitHub's API is reachable only for repositories attached to the session. Attaching the sandbox would also give the session write access, so it needs the owner's yes, and the session still only reads (any write needs a separate approval). The alternative: the owner runs the tool from DesMou's folder and sends the `--out` report.

## 4. MOCK results (`tools.fake_github`, not evidence about github.com)
`tests/test_sandbox_readback.py`, 8 tests, all passed (unit suite 369 OK / 4 skipped):
- Step 8 as the guide describes it (the owner is maintainer, coordinator and author): 15 PASS, 8 INFO, 2 UNKNOWN (the bypass lists), exit 0, every call a GET; DesMou's state `SUBMITTED`, GitHub's merge state `blocked` with 0 of 3 approvals, no key.
- Step 10: two reviewers and the coordinator approve the solver's pull request: `READY_FOR_PUBLICATION`, merge state `clean`, a key; the key verifies before and after the merge; a key with one character changed fails.
- Rules not enforced: the main ruleset imported as `disabled` and a GitHub that would merge with no approval: S1, S2, B1, B2 and P8 FAIL (exit 1).
- A changed rule parameter (`required_approving_review_count` 1): S1 and B1 FAIL with the difference named; a parameter GitHub adds is ignored.
- A wrong CODEOWNERS (F2 FAIL), an uploaded `rulesets/` folder (F4 WARN), a missing roles file (F1 FAIL, F2 UNKNOWN, P4 FAIL).
- A pull request not made by DesMou (branch `feature`, a change to `.github/`): P1 and P4 FAIL; a pull request that does not exist: exit 2.
- Read-only and addresses: POST/PUT/PATCH/DELETE and a token refused before any request; only `https://github.com/<owner>/<repo>/pull/<n>` (with `/files`, `/commits`, `/checks`) accepted.
- `python -m tools.workflow_e2e` (MOCK) still passes with the extended fake.

What the fake cannot settle (to be read on the real sandbox): whether GitHub's "Import a ruleset" accepts the kit's JSON as written; whether GitHub shows the rulesets and the rules of a branch to an anonymous reader (GitHub's documentation says read access is enough, not yet seen); the exact `mergeable_state` GitHub reports for each case; whether `actor_id 5` (RepositoryRole) is the admin role after the import (the kit says to check it).

## 5. REAL results
None yet: the owner's steps 4–8 come first (USER D141, D164).

## 6. R52 · P10 after a Markdown merge

On 14 December 2026 the read-only inspection of `desmou-sandbox/desmou-solutions-sandbox` returned a main tree containing only README.md and an empty ruleset list. The [setup](DESMOU_SANDBOX_SETUP.md) still needs roles, CODEOWNERS, the pull request template and both rulesets. No write was made.

After a real licensed submission and merge, run `python -m tools.sandbox_readback --pull <pull-url>` with the actual GitHub pull request URL. For a merged submission containing a solution main.md, P10 reads the complete default-branch tree without a token and reconstructs the course board using that pull request alone. It requires two independent reviewers, a coordinator stamp and matching paths and blob IDs for every submitted Markdown solution. The board also checks the representations and figures it displays. Check the actual signed-out course page separately. Missing P10 on an open pull request or PDF-only change provides no evidence of a Markdown merge.

The synthetic test covers an open submission, an approved merge, an incomplete listing, an unresolved solution and a subsequent change to the published bytes. Real participant identities, rights and an in-app signed-out review remain unverified.

## 7. R52 · F5 before the first submission

Run `python -m tools.sandbox_readback --repo desmou-sandbox/desmou-solutions-sandbox` after step 4. F5 considers each listed solver as the author. It excludes the author from both groups and checks that one coordinator can be reserved while keeping the required number of distinct reviewers. With an open solver list it checks only a hypothetical author outside the panel. Login comparisons ignore case. F5 reports FAIL if no assignment works, WARN if only some authors have a panel and UNKNOWN without valid roles. A PASS only describes the roles file. Verify real identities, access, rules, denied actions and approvals independently. Keep P10 for the actual merged submission.

## 8. R52 · P5a and P7a

P5a compares the pull request before and after collecting evidence. A changed head, base SHA, author, branch, repository or lifecycle state invalidates that read. Start again on the stable submission. These separate GETs are not atomic.

P7a checks the actual author's panel on the reported head. INFO means approvals are incomplete, WARN means the actual author leaves no independent panel, PASS means the required distinct reviewers and a separate coordinator approved that head without a team block. A merge without the panel fails. A clean merge state with sufficient raw approvals but without the independent panel also fails P8. None of these checks can establish the real identity behind an account. Retain the denied-action tests and signed-out P10 after an authorized merge.
