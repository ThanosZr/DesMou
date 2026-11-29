# desmou-submit — submission relay for DesMou users without a GitHub account

A Cloudflare Worker that receives a solution package from DesMou and opens a **pull request for review** in one sandbox repository, as a GitHub App. It never merges. The App's private key exists only in Cloudflare secrets, never in DesMou or on a student's computer.

Status: standalone component, not deployed and not yet connected to DesMou (requirement R58, decisions D088/D089 in `docs/`). It lives in the DesMou repository under `relay/desmou-submit/`; nothing in DesMou imports or calls it. DesMou will call it only through an explicit "Submit" action with a preview, consent and a privacy notice, in a later authorized task.

## What it checks before anything reaches GitHub
- `POST /submit`, `Content-Type: application/json`, body size bounded (`MAX_BYTES`, default 1 MiB of file content).
- Exactly the fields of `desmou-submission-v1` (below); the declared license must be one of `LICENSE_IDS`.
- Free-text fields: letters, digits and basic punctuation only, checked and forwarded in NFC (decomposed Greek is accepted). Not allowed: `@` (mentions), `#` (issue links), `[ ]`, `< >` and `|`.
- Files: 1 to `MAX_FILES` (default 10); paths up to 4 levels of `[a-z0-9._-]`, no `..`, no hidden or absolute paths, no part Git for Windows cannot check out (a device name such as `con`, `aux`, `nul`, `com1`, `lpt1` with any extension, or a part ending in a dot), unique case-insensitively; extensions `.md .tex .txt .png .jpg .jpeg .pdf`; content base64.
- At most 5 submissions per 60 s per client address (Workers rate-limiting binding).
- Rejections cost no GitHub call. Upstream failures return a generic `502 {"error":"upstream","reference"}`; nothing about the content, the address or the repository is logged or echoed.

## What it does on GitHub
1. Signs an RS256 JWT for the App (issued 60 s in the past, valid 9 minutes).
2. Requests an installation token **limited to the sandbox repository** (contents and pull requests, write).
3. Creates one commit with `submissions/<YYYY-MM>/<reference>/submission.json` (metadata, no identity) and the files, on a new branch `submissions/<reference>`.
4. Opens a PR against `BASE_BRANCH` that says it needs review and, if `REVIEWERS` is set, asks those GitHub accounts to review it (best effort: a refused request leaves the PR as it is). People decide; the relay never merges.

Response `201 {"status":"received","reference":"<12 hex>"}`: a PR exists, nothing is accepted yet.

## Request
```json
{
  "schema": "desmou-submission-v1",
  "license": "CC-BY-SA-4.0",
  "client": "DesMou 0.5.0",
  "course": "Signals and Systems",
  "exam": "2025 February",
  "problem": "3",
  "title": "Solution of problem 3",
  "files": [{"path": "solution.md", "content": "<base64>"}]
}
```

## Set up and deploy
1. **Sandbox repository** for submissions, e.g. `desmou-submissions-sandbox` (never the DesMou repository or the upstream solutions repository).
2. **GitHub App**: Settings → Developer settings → GitHub Apps → New. Webhook off. Repository permissions: Contents read and write, Pull requests read and write, nothing else. Installable only on your account. Note the App ID.
3. **Private key**: Generate a private key (PKCS#1 `.pem`), then convert it for WebCrypto:
   `openssl pkcs8 -topk8 -nocrypt -in app.pem -out app-pkcs8.pem`. Keep both files out of any repository or chat.
4. **Install the App** only on the sandbox repository; note the installation ID (in the installation's URL).
5. In this folder: `npm install`, then set `REPO_OWNER` (and if needed the other `vars`) in `wrangler.json`. Only these public settings go there; the three values below are secrets and never go into any file.
6. **Secrets**:
   ```sh
   npx wrangler login
   npx wrangler secret put GITHUB_APP_ID
   npx wrangler secret put GITHUB_INSTALLATION_ID
   npx wrangler secret put GITHUB_APP_PRIVATE_KEY   # paste app-pkcs8.pem
   ```
7. **Deploy**: `npx wrangler deploy` prints the `*.workers.dev` URL. Test with synthetic files only, for example the request above with `curl -X POST -H 'Content-Type: application/json' --data @request.json https://<url>/submit`, and check the PR in the sandbox.

Before any student uses it: a moderation routine (who reviews, how fast, what is removed), the privacy and license text shown in DesMou, and a rule for deleting PRs on request.

## Tests (no Cloudflare account, no network)
- `npm test`: validation cases, a real RS256 signature checked with the public key, the exact GitHub call sequence against a fake API (token limited to the sandbox, one commit, a branch, a PR, no merge), rejections before any GitHub call, generic upstream errors, and the rate limiter.
- `npx wrangler deploy --dry-run` checks the configuration and the bundle.
- `npx wrangler dev` runs it locally in the Workers runtime (without secrets a valid package returns 502, as intended).

## Settings (`wrangler.json`)
- `REPO_OWNER`, `REPO_NAME`, `BASE_BRANCH`: the sandbox repository and the branch the PRs target.
- `LICENSE_IDS`: comma-separated licenses a package may declare (default in `wrangler.json`: `CC-BY-SA-4.0,CC-BY-4.0,CC0-1.0`, the choices of DesMou's settings; remove the ones the sandbox does not accept). An older `LICENSE_ID` with one value is still read when `LICENSE_IDS` is absent. The PR and `submission.json` record the license the contributor chose.
- `REVIEWERS`: comma-separated GitHub logins asked to review each PR (empty: none; moderation stays the repository's own rules).
- `MAX_BYTES`, `MAX_FILES`: limits of one package.
- `ratelimits`: at most 5 submissions per 60 s per client address (per Cloudflare location).

## Limits to know
- The relay cannot tell a student from anyone else. Abuse protection is the rate limit, the size and type checks, and human review of every PR. Add Cloudflare Turnstile or a DesMou-side proof only if abuse appears.
- One PR per submission. Updating a submission means a new submission that references the earlier `reference`.
- Rotate the App key in GitHub, then update the secret, if it may have leaked.
