# DesMou — Open Engineering Workspace

Version 0.1.0 · DESMOU-T001 repository baseline (not a usable desktop application yet).

Offline-first engineering workspace for exam solutions, documents, tools and materials.
Το DesMou είναι περιβάλλον ακαδημαϊκής εργασίας με προτεραιότητα στην τοπική χρήση.

## Run / Εκτέλεση

Python 3.11 or newer; no runtime dependencies at this stage.

```sh
python run.py
python run.py --version
python -m unittest discover -s tests -v
python -m compileall -q desmou run.py tests
```

The launcher prints baseline status only. Chromium app-mode, local API, i18n and jobs follow in T002 after certification. No account, network, Git or GitHub CLI is needed to run the baseline.

## Development / Ανάπτυξη

Read [project instructions](docs/DESMOU_PROJECT_INSTRUCTIONS.md), [roadmap](docs/DESMOU_NEXT_STEPS.md) and [T001 evidence](docs/DESMOU_T001_BASELINE.md). Engine namespaces are reserved, not implemented. `tools/` is for developer utilities; student tools live under `desmou/extensions/`. Upstream is read-only. No licence for redistribution has been selected; do not bundle reference code or educational PDFs before review.
