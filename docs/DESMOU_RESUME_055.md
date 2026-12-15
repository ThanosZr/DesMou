# DesMou 0.55.0 · Resume study after interruption

15 December 2026 · [Roadmap](DESMOU_NEXT_STEPS.md) · [D504–D507](DESMOU_DECISIONS_09.md) · [OPT-082](DESMOU_OPTIMIZATION_02.md)

## Starting point and acceptance

The owner approved 0.54.0 in the previous session. Main and lab-desmou-0.54.0-study both resolved to fd89e5abaf73fd9139b50afc31db9cde39f4ddb3, tree befdedba75fcee51ca3b1ddd9ef77dd3dd82966e. Confirmed for that parent only, [Foundation](https://github.com/ThanosZr/DesMou/actions/runs/49450236350) 4/4, [Browser](https://github.com/ThanosZr/DesMou/actions/runs/49450236416) 11/11, [WASM](https://github.com/ThanosZr/DesMou/actions/runs/49450236296) 3/3 and [Package](https://github.com/ThanosZr/DesMou/actions/runs/49450236263) 3/3. Record the single lab-desmou-0.55.0-resume push and results separately in the handoff. Preserve all labs. A green run and new owner approval are required before promotion.

## Δοκιμή με φοιτητή

Χρησιμοποιήστε δοκιμαστικό προφίλ και συνθετικό θέμα. Ζητήστε συναίνεση πριν από την παρατήρηση. Καταγράψτε μόνο το αποτέλεσμα κάθε βήματος, αν χρειάστηκε βοήθεια και το σημείο δυσκολίας. Αφήστε το περιεχόμενο της προσπάθειας στη συσκευή.

1. Ανοίξτε ένα δημοσιευμένο θέμα με λύση Markdown και εκφώνηση PDF από τον ενημερωμένο πίνακα του μαθήματος. Ζητήστε από τον φοιτητή να δοκιμάσει πρώτα μόνος του χωρίς να δει τη λύση.
2. Στη «Δική μου λύση» ενεργοποιήστε την αυτόματη αποθήκευση. Γράψτε και περιμένετε να εμφανιστεί η επιβεβαίωση. Οι σημειώσεις κάθε βήματος αποθηκεύονται χωριστά με το κουμπί τους ή με Ctrl+S.
3. Με εγκατεστημένο προβολέα ανοίξτε το PDF, μεταβείτε σε άλλη σελίδα, αλλάξτε μεγέθυνση και επιλέξτε «Αποθήκευση σελίδας». Κλείστε εφαρμογή και διακομιστή. Αποσυνδέστε το δίκτυο. Ανοίξτε πάλι το ίδιο θέμα από τον τοπικό πίνακα και επιλέξτε «Συνέχεια της λύσης μου». Ελέγξτε κείμενο, κρυμμένα βήματα, σελίδα και μεγέθυνση. Η αυτόματη αποθήκευση ενεργοποιείται ξανά με επιλογή του χρήστη.
4. Αποκαλύψτε τη λύση. Αποθηκεύστε μια σημείωση, βρείτε την στα Έγγραφα και αλλάξτε την από δεύτερο παράθυρο. Ελέγξτε ότι το παλιό αντίγραφο απορρίπτεται. Διαβάστε ξανά και δημιουργήστε ένα μόνο αντίγραφο με την τελευταία σημείωση. Ελέγξτε ότι το κείμενο της προσπάθειας απουσιάζει από την αναζήτηση και το αντίγραφο.
5. Δοκιμάστε με πληκτρολόγιο και με αφή σε φυσική συσκευή. Ελέγξτε εστίαση, ανάγνωση των ονομάτων των κουμπιών, ορατότητα των ενεργειών και πρόσβαση στο κλείσιμο ακόμη και με ανοικτό πληκτρολόγιο.

## Recovery limits

Autosave is off when a study opens. A 1.2 second pause schedules a nonempty answer for a guarded local write. An edit during a save schedules another write. A conflict stops autosave and requires reading the saved version and explicitly replacing it. The user must save an empty answer manually to clear a draft. Only confirmed saves survive process loss. Notes retain their own manual controls.

Published Markdown is bounded to 32 entries of at most 1 MiB each, plus a digest per entry. A cached board or current listing with exact path, size and Git identity is required. Missing, evicted or damaged bytes require the source. Diagrams that refer to other files, review heads and P10 retain their separate fetch paths. Bookmarks are separate from notes and contain only page and zoom. They are scoped to both the study version and PDF bytes. The statement still needs to be opened explicitly. The public PDF cap remains 10 MiB.

## Reproducible checks

- Run python -m tools.study_resume with Node Playwright, Chrome, Pillow and pypdfium2. Only a generated 768-page, 10,096,245-byte CCITT Group 4 fixture reaches the local test adapter. It precomputes real PDFium images outside the server. Production worker tests run separately. The browser test checks two editors, edits during a save, empty input, an offline server restart, page 768 at 115%, explicit removal and 24 further offline reopens. It measures the active Home label and action row at 320, 390, 430, 768 and 1440 CSS pixels. No real accounts or remote writes.
- Run python -m tools.study_windows for the note conflict and private Documents copy. Run python -m tools.study_e2e with the CI renderer for a bookmark in a second dialog. On Linux, tests.test_pdf_scan also seeks to the first and last pages of the long scan through the sandboxed worker.
- Local Windows checks passed the 40 JavaScript scripts and a focused group of 108 Python tests with 8 platform skips. The first full run before the socket fix had eight WinError 10053 failures and a local CredWriteW permission error. All eight HTTP cases passed after the fix. Five cases passed six successive runs. The new missing-body test requires 403 before body delivery. See the handoff for the final discovery run.
- Run python tools/build_app.py --measure --archive with the pinned build dependencies. Verify the archive digest, extract to a fresh folder with a space in its name, compare files and link targets against the build, then run the extracted executable's offline check with fresh profile paths and a PATH containing only the empty profile folder. The Linux job also hides system Python. Read the extracted checks in the build report. Distribution remains a test build with the [existing package limitations](DESMOU_T014_A_PACKAGE.md), including the missing bundled renderer.

## Independent acceptance still needed

An actual student and a separate operator must perform the walkthrough. Check a fresh machine per target OS with no development tools, browser discovery, offline startup, data restoration, fonts, trust warnings, device input and long use. For R52 follow [administrator setup](DESMOU_SANDBOX_SETUP.md), consented roles and real authorization tests. Two independent reviewers and a separate coordinator must act on the real submission. Only then run [P10](DESMOU_SANDBOX_TEST.md) anonymously after merge. Under D462, keep hosting, DNS/TLS, permissions, approved School data and production network checks separate from product acceptance.
