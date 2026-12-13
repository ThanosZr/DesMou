# DesMou's infrastructure · for the machine's administrator (track G, USER D320–D322, D327)

What needs a server runs as DesMou's own small service on a machine at the School. A person's DesMou looks for it at
the address in Settings → «Υποδομή» (or `DESMOU_INFRA_URL`); without one it says «Δεν βρέθηκε υποδομή» where a feature
needs it, and everything else works. Today the service publishes one thing: **grade statistics per course**, aggregates
only, never a person's grade. Nothing is deployed from DesMou's development sessions: the machine's administrator
installs and runs it with his own access.

## What it serves (read-only, static JSON)
| Path | What |
|---|---|
| `/.well-known/desmou-infra.json` | `{"format": "desmou-infra-v1", "name", "version", "services": {"grades": {"path": "/grades/v1/", "format": "desmou-gradestats-v1"}}}` |
| `/grades/v1/index.json` | every course with statistics: its exams, size and SHA-256 |
| `/grades/v1/courses/<n>.json` | one course (`<n>` the study guide's course number, e.g. `3173` for 3.3.3173.3) |
Only GET and HEAD; ETags and conditional GET; `Cache-Control: public, max-age=300`; no cookies, no query strings, no log of
people's addresses. Everything else is 404.

## Install and run
First prepare the data using collect. Serving requires an existing complete index. See the [pilot procedure](DESMOU_INFRA_PILOT.md) for staging, approval, restarts and rollback. The process never rewrites data on startup and holds an immutable publication until restart. The following example uses /srv/desmou directly. The pilot template instead uses its current subdirectory.
- Python 3.11 or newer, this repository (or the packaged DesMou's source folder); no other dependency.
- A data folder, e.g. `/srv/desmou` (owned by an unprivileged account), with an optional `infra.json`:
  `{"name": "DesMou · ΣΗΜΜΥ ΕΜΠ", "version": "2026.12"}`.
- Run: `python -m desmou.infra serve --data /srv/desmou --host 127.0.0.1 --port 8470`, behind the machine's HTTPS front
  (nginx, Apache, Caddy) that forwards `/.well-known/desmou-infra.json` and `/grades/` to it. DesMou accepts only https
  addresses (plain http only to the person's own computer, for tests).
- systemd, as an example (`/etc/systemd/system/desmou-infra.service`):
  ```
  [Service]
  User=desmou
  WorkingDirectory=/opt/desmou
  ExecStart=/usr/bin/python3 -m desmou.infra serve --data /srv/desmou --host 127.0.0.1 --port 8470
  Restart=on-failure
  NoNewPrivileges=true
  ProtectSystem=strict
  ReadOnlyPaths=/srv/desmou
  [Install]
  WantedBy=multi-user.target
  ```

## Data in: `collect`
`python -m desmou.infra collect --data /srv/desmou --incoming /srv/desmou-incoming` reads every `.json` (the format
itself) and `.csv` file of the incoming folder, validates **all of them first** (one invalid file stops the run and nothing
is written), merges each exam into its course (the same year, period, month and kind of source replace the old one), writes
atomically and rebuilds the index. An exam with fewer than 10 participants is written without its distribution.

The CSV of the School's feed: one row per grade value of an exam,
```
course,year,period,month,grade,count,source_kind,source_url,source_date,licence
3173,2025,regular,2,0,2,official,https://…,2025-03-10,CC-BY-4.0
3173,2025,regular,2,4.5,3,official,https://…,2025-03-10,CC-BY-4.0
```
`period` is `regular` (κανονική), `resit` (επαναληπτική) or `degree` (επί πτυχίω); `grade` on the 0–10 scale in steps of 0.5;
`source_kind` is `official` (the School's own figures), `teacher` (a teacher's published aggregates) or `contribution`
(a reviewed contribution of aggregates, never one's own grade).

**Schedule** (the machine's own timer; a `desmou-infra-collect.timer` running the command above): daily in the weeks
grades are published (February, July, September–October), weekly otherwise. `check` (`python -m desmou.infra check --data …`)
validates a data folder and rewrites its index.

## Where the data come from (D323)
Only sources that are lawful and independent: the School's own aggregated figures (requested as open data, ν. 4727/2020,
chapter Ι'), aggregates teachers already publish (each listed with its permission; robots.txt respected), and reviewed
contributions of aggregates. Never: signing in to e-sec or HELIOS with anyone's credentials, per-student grade lists, or
another application's data.

## Later services of the same infrastructure (planned, D324, D309)
`notes` (track F: the notes' archive and index), `llm` (DesMou's own language model, proposed to the School), the chat's
relay. Each is listed in the well-known file when it runs; a DesMou that does not find it says so.
