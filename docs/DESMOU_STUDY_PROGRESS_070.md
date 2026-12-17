# Η πρόοδός μου σε παλιότερη μελέτη · 0.70.0

[Πλάνο](DESMOU_NEXT_STEPS.md) · [D567–D570](DESMOU_DECISIONS_09.md) · [Επιλογή μελέτης](DESMOU_STUDY_MATCHES_069.md)

## Πώς ξεχωρίζεις δύο μελέτες

Αν δύο εκδόσεις έχουν ίδιο κείμενο και τις ίδιες εικόνες εκφώνησης, μπορεί να διαφέρουν στα υπόλοιπα αρχεία. Για παράδειγμα, στη μία μελέτη έχεις ολοκληρώσει δύο βήματα, ενώ στην άλλη δεν έχεις σημειώσει κανένα.

1. Άνοιξε το θέμα από το μάθημα. Αν εμφανιστούν **Μελέτες με τις ίδιες εικόνες εκφώνησης**, βρες την ημερομηνία και τον σύντομο κωδικό της έκδοσης.
2. Πάτησε **Η πρόοδός μου** στη μελέτη που σε ενδιαφέρει. Βλέπεις πόσα βήματα έχεις σημειώσει ως ολοκληρωμένα στη συγκεκριμένη έκδοση. Το μηδέν σημαίνει ότι δεν έχεις σημειώσει βήμα. Μπορεί να υπάρχει αποθηκευμένη δουλειά.
3. Μπορείς να δεις και δεύτερη μέτρηση στην ίδια σελίδα. Πάτησε **Απόκρυψη προόδου** για να κρύψεις έναν αριθμό. Με την αλλαγή σελίδας ή το κλείσιμο του παραθύρου κρύβονται όλοι.
4. Πάτησε **Συνέχεια** στη μελέτη που θέλεις. Η λύση παραμένει κρυφή. Η επιλογή νέας μελέτης με τις τωρινές εικόνες εξακολουθεί να είναι χωριστή.

Μπορείς να χρησιμοποιήσεις Tab, Enter και διάστημα. Το κουμπί αναφέρει και τον κωδικό της έκδοσης στον αναγνώστη οθόνης. Η μέτρηση αφορά την τελευταία αποθήκευση που ελέγχθηκε. Αν στη συνέχεια αλλάξει η μελέτη ή ο κατάλογος και ο επόμενος έλεγχος βρει ασυμφωνία, οι αριθμοί κρύβονται. Κλείσε το παράθυρο και άνοιξε ξανά το θέμα.

## Ιδιωτικότητα

Η διαλογή εξακολουθεί να γίνεται κατά χρόνο αποθήκευσης, έως έξι μελέτες ανά σελίδα. Η λίστα δεν περιέχει πρόοδο. Κάθε πάτημα για εμφάνιση ζητά από την εφαρμογή της συσκευής μόνο τη μέτρηση για την επιλεγμένη αναθεώρηση. Το πρόχειρο, οι σημειώσεις, οι σελιδοδείκτες, οι θέσεις των βημάτων και το περιεχόμενο της λύσης μένουν έξω από την απάντηση. Η επιλογή δεν στέλνει αίτημα στο GitHub και δεν αλλάζει τη μελέτη.

## S007 · Επαναφορά

Ακολούθησε την [άσκηση με τις 27 μελέτες](DESMOU_STUDY_VARIANTS_067.md) σε νέο χώρο. Ο παλιός φάκελος αρκεί για την επαναφορά. Για τη λίστα των αντιστοιχίσεων χρειάζεται επιπλέον πλήρης δημοσίευση. Η δοκιμή `test_progress_after_s007_restore_edit_and_offline_restart` τη δημιουργεί με προσομοίωση GitHub, το ίδιο κείμενο της μελέτης 26, το αρχικό μπλε διάγραμμα και ένα επιπλέον αρχείο. Ελέγχει μηδενική πρόοδο και αμετάβλητο αντίγραφο. Μετά από ένα αποθηκευμένο βήμα και επανεκκίνηση, απορρίπτει τις παλιές αιτήσεις προβολής και συνέχειας. Η νέα μέτρηση είναι ένα, χωρίς νέα επικοινωνία. Η σύγκριση δείχνει αλλαγή μόνο στη συγκεκριμένη μελέτη.

## Verified parent

All four push workflows ran on [38af0fc2](https://github.com/ThanosZr/DesMou/commit/38af0fc2c5cccf030b541bd4f13dcc7333d70408). [Foundation](https://github.com/ThanosZr/DesMou/actions/runs/50164156162) 4/4, [Package](https://github.com/ThanosZr/DesMou/actions/runs/50164156022) 3/3, [Portable WASM](https://github.com/ThanosZr/DesMou/actions/runs/50164156075) 3/3 and [Browser](https://github.com/ThanosZr/DesMou/actions/runs/50164156128) 14/14 after two selective retries. Windows WebView2 passed on attempt three. The second macOS WebKit run had only 925.524 ms remaining at worker exit. Neither intermittent failure is known to be resolved.

## Diagnostic checks

- D352 and D566 retain 80 steps, 12 uncached frames, positive overlap and the 10 s deadline. The measured context inherits the scheduler's wait and delegates to the original event and checkpoint without replacing either in the shared job. Read `event_waits` and `cancellation_checks` alongside `waits` and the separate progress calls. All include time before the thread resumes. A failed job still fails the test.
- The smoke startup profile measures the matched ticket at the authorization check, after peer verification. A positive margin means time remained. An unobserved check cannot establish whether the browser tried to connect. The 30 s ticket, single use, 20 s readiness budget, full workspace handshake and CSP are unchanged. Keep WebView2, Chromium app launches and installed Chrome sessions separate.
- The [earlier macOS WebKit assertion](https://github.com/ThanosZr/DesMou/actions/runs/50146139482/job/154631165555) waited for 500 × 200. The test now records visible tab, expected image size and nonempty mock output from the editor click without adding another wait. These are first DOM observations. The same size and LaTeX assertions decide success. Group promotion still requires the selected group and the promoted member's admin flag.

## Open checks

The [sandbox](https://github.com/desmou-sandbox/desmou-solutions-sandbox) still had only README.md at `1b8ada65380028cd084a5574694715a6f277b85d` on 18 December. No listed PRs or rulesets, protected=false and detailed protection HTTP 403. F5 remains UNKNOWN. [Steps 4–5](DESMOU_SANDBOX_SETUP.md), an authorized real submission, two independent reviewers and a separate coordinator excluding the author on the same SHA, then [signed-out P10](DESMOU_SANDBOX_TEST.md) after merge remain open. D462 counts School-only dependencies as complete for readiness pending live deployment and verification.

The consenting student and separate operator exercise, a physical phone, a screen reader and clean installations with separate renderer remain open.

## Local evidence before the push

Windows, Python 3.12.14, Chrome 159.0.8154.59. The final targeted suite ran 128 tests, 125 passed and three needed Linux. An earlier, broader selection ran 474, with 436 passed, 37 skipped for platform, privileges or dependencies and one environment error. Windows refused the test entry in Credential Manager (`CredWriteW`, error 5). Check that unchanged test in both Windows Foundation jobs. Compilation, 84 Node commands, 16 relay tests, source package check, two-window exercise and offline PDF resume at 768/768 and 4/5 passed. The local package probe lacks the renderer asset. Synthetic pre-rendered pages stand in for local rendering.

In Chrome at 390 px, Greek and English, the two- and eight-match exercises covered zero and one completion, keyboard, focus, older and newer pages, hidden fields, a conflict and image isolation. The original S007 database restored cleanly. After one edit and restart only one study differed. The mixed PDF check completed 80 steps with 72 during the 12-frame interval. Waits inside the event totaled 1688.532 ms and cancellation checks 0.973 ms. The local launcher with headless Chrome standing in for the embedded control checked tickets with 28250 and 28187 ms left. A mock editor exercise observed the tab, 500 × 200 image and output at 5.2, 16.2 and 100.9 ms. Use CI for WebView2, WebKit and the real renderer.

## Startup and workspace correction

The [D570 commit](https://github.com/ThanosZr/DesMou/commit/b659efbe69f70048c202db933d63a5bef420c365) passed the 390 px study checks in Chromium, Firefox and WebKit. Both Windows Foundation jobs passed the credential store check. The two WebView2 starts reached usable at 11542.26 and 1475.06 ms, with 18828 and 28765 ms left when checking the ticket. The macOS WebKit mixed job completed 80 steps and 12 frames with 232.329 ms left. It spent 9763.828 ms in the event waits and 1.291 ms in cancellation checks. Keep that narrow margin under observation.

- [Linux first-start probe](https://github.com/ThanosZr/DesMou/actions/runs/50178159675/job/154743702943). D569 added two ticket timings. The consumer still required exactly 15 fields. This also invalidated the optional Windows and macOS startup batches inside the [successful WASM workflow](https://github.com/ThanosZr/DesMou/actions/runs/50178159722). D571 checks each of the 17 names and the validity of the measurements. The regression test sends actual smoke output from the launcher with a simulated browser and server through the benchmark reader. Read optional batch results independently at the next SHA.
- [Ubuntu WebKit](https://github.com/ThanosZr/DesMou/actions/runs/50178159675/job/154743704224). After Alt+2, the expected chat disappeared and the course was visible again. Holding the Courses save response in local Chrome reproduced Courses → Community → Courses → Community. D571 applies the queued choice to the display while keeping the acknowledged settings unchanged. A third choice before the pending timer fires now replaces the pending space. The same delayed response yielded only Courses → Community, including three fresh authenticated page checks. The original WebKit assertions are unchanged.

The corrective selection ran 181 Python tests on Windows, with 174 passes and seven platform or privilege skips. Compilation, 84 Node commands, both relay suites and source package check passed. A separate local batch of 20 starts exercised the real server, launcher and benchmark with headless Chrome substituted for the native app host. All 17 fields were present, with at least 27531 ms left at the ticket check. Use native CI for app timing and certification.
