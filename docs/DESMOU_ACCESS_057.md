# DesMou 0.57.0 · Πρόσβαση στη μελέτη

15 December 2026 · [Current plan](DESMOU_NEXT_STEPS.md) · [D511–D513](DESMOU_DECISIONS_09.md) · [OPT-084](DESMOU_OPTIMIZATION_02.md)

## Εύρεση παλιού προχείρου

Στα **Έγγραφα → Μελέτες και σημειώσεις → Τα πρόχειρά μου**, σύγκρινε τον τίτλο, τη διαδρομή και το αποτύπωμα Git. Η ημερομηνία αφορά την τελευταία αλλαγή της μελέτης. Η επιλογή **Ανάγνωση αποθηκευμένου προχείρου** εμφανίζει τη συγκεκριμένη απάντηση για ανάγνωση. Με Shift+Tab από το κείμενο επιστρέφεις στην **Απόκρυψη προχείρου**. Με Escape κλείνεις τη λίστα.

Με τις **Παλαιότερες μελέτες** η εφαρμογή προσπερνά ομάδες χωρίς απαντήσεις. Για να περιορίζει τον χρόνο αναμονής, ελέγχει έως οκτώ ομάδες των 16 μελετών ανά ενέργεια. Αν υπάρχουν κι άλλες, συνέχισε με το ίδιο κουμπί. Η **Νεότερη ομάδα** επιστρέφει στην προηγούμενη θέση και τα **Πιο πρόσφατα** ξεκινούν ξανά από την αρχή. Με την **Ανανέωση λίστας** επαναλαμβάνεται η ανάγνωση της τρέχουσας ομάδας. Εγγραφές που άλλαξαν σε άλλο παράθυρο μπορεί να έχουν μετακινηθεί στα πιο πρόσφατα.

Το κείμενο παραμένει τοπικό και εκτός αναζήτησης, αντιγράφων σημειώσεων και υποβολών. Για επεξεργασία χρειάζεται η ακριβής έκδοση της αρχικής πηγής. Τα μη αποθηκευμένα δεδομένα δεν περιλαμβάνονται στο αντίγραφο ασφαλείας.

## Δοκιμή αντιγράφου ασφαλείας

Ο χειριστής χρησιμοποιεί μόνο έμπιστο τοπικό αντίγραφο και το SHA-256 που κράτησε χωριστά κατά τη δημιουργία του. Από τον πηγαίο κώδικα εκτελεί την παρακάτω εντολή με την πραγματική διαδρομή και το αποτύπωμα.

```sh
python -m tools.library_recovery verify "SNAPSHOT.sqlite3" SHA256
```

Η εντολή επαναφέρει τη βάση σε προσωρινό φάκελο και εκτελεί τους ίδιους ελέγχους και τη μετατροπή σχήματος με την κανονική επαναφορά. Χρειάζεται ελεύθερο χώρο για τα προσωρινά αντίγραφα σε προστατευμένο δίσκο. Σε επιτυχία επιστρέφει κωδικό 0 και πέντε πλήθη σε JSON. Οι μετρήσεις αφορούν τις τρέχουσες εγγραφές στο αντίγραφο.

| Πεδίο | Τι μετρά |
| --- | --- |
| studies | Μελέτες ανά έκδοση πηγής |
| drafts | Αποθηκευμένες απαντήσεις |
| notes | Σημειώσεις βημάτων |
| completed_steps | Ολοκληρωμένα βήματα |
| bookmarks | Σελιδοδείκτες PDF |

Σύγκρινε τις μετρήσεις με τις αναμενόμενες. Έπειτα ακολούθησε την [επαναφορά σε νέο φάκελο](DESMOU_RECOVERY_056.md) και έλεγξε τις εγγραφές. Η δοκιμή δεν επιλέγει ενεργό προφίλ. Το SQLite περιέχει μη κρυπτογραφημένο ιδιωτικό ιστορικό, ακόμη και παλιές απαντήσεις. Κράτησε χωριστά τα αρχεία εγγράφων και συνημμένων. Η δοκιμή δεν καλύπτει αυτά τα αρχεία, την cache, το προφίλ browser ή διαπιστευτήρια του λειτουργικού. Το αποτύπωμα ελέγχει ακεραιότητα, χωρίς να αποδεικνύει προέλευση.

## Reproduction

- Run python -m unittest tests.test_study tests.test_library tests.test_e2e_wait -v and node tests/test_study_js.js. Check tied timestamps, foreign paths and repositories, tombstones, exactly 24 versus 25 versions, stale reads, cleared drafts, wrong digests, counts and delayed browser polls.
- Run python -m tools.study_resume with Node Playwright, Chrome, Pillow and pypdfium2. The offline exercise uses a generated scan and a test renderer for its exact bytes. Recover page 768 at 115%, rehearse and restore the snapshot, then add 160 synthetic studies to the restored test workspace. A recovered Documents tab originally exceeded its strip by 68 px at 320 px and clipped 18 px of its label. Check 320, 390, 430, 768 and 1440 px, and the 320 × 345 px reading area. Verify an eight-request stop, a simulated 503 and retry, keyboard navigation, refresh, return to a sparse group and focus after a delayed reply.
- Run python -m tools.study_windows for the two-window conflict and copy. Browser CI also runs python -m tools.study_e2e with the isolated renderer on supported platforms. The private region receives focus following keyboard disclosure and stays outside automatic live announcements.
- Run python -m tools.study_drafts_bench for the [history measurements](DESMOU_OPTIMIZATION_02.md). No persistent index or new runtime dependency was introduced.

## Why the scene checks changed

The owner approved 0.56.0 for main at 11591bd612e3d531ec57980af6ca08701ba686f9, tree 8dec02af732f8187232c448ab27e3adea9801b27. Its [Foundation](https://github.com/ThanosZr/DesMou/actions/runs/49614822389), [Package](https://github.com/ThanosZr/DesMou/actions/runs/49614822357) and [WASM](https://github.com/ThanosZr/DesMou/actions/runs/49614822423) jobs passed. [Browser](https://github.com/ThanosZr/DesMou/actions/runs/49614822430) finished at 10/11 on attempt 2. Checkout logs matched the parent. No rerun was requested in this cycle.

Attempt 1 reached the harness after 26 minutes 27 seconds and hit the job deadline. Attempt 2 expired in a combined 90-second wait for an enabled route and a progress maximum of 125. The old maximum survives a successful mount until the first onPosition callback. Local Chrome with SwiftShader confirmed this gap. It did not reproduce the original timeout. The old log cannot identify which Miami transition failed or establish its cause.

| Local transition | Enabled, ms | First HUD update, ms | Maximum |
| --- | ---: | ---: | ---: |
| 1 · Miami | 3,881 | 8,651 | 125 |
| 2 · Ibiza | 7,342 | 11,523 | 638.797 |
| 3 · Miami | 4,171 | 7,855 | 125 |

Times start at each selection change. The local probe used the real dialog and route observer via Node Playwright. The complete CI tool uses Python Playwright. The selector has 90 seconds to enable. The first position has 45 seconds from that event. A failed mount, retained canvas, duplicate canvas, wrong route or wrong reported maximum fails separately. No camera or route assertion was removed. The scene tiers and interactive tests have independent runners and 30-minute limits. The human test runs even if the drive fails. Verify both jobs and the other workflows on the new commit.

## Open acceptance

Continue the [consented student walkthrough](DESMOU_RESUME_055.md), independent operator trial, physical phone with keyboard, screen reader and clean-machine installations. The R52 sandbox still had only README.md, unprotected main and no listed rulesets or pull requests. [Steps 4–5](DESMOU_SANDBOX_SETUP.md) need the authorized administrator. Exercise actual login and refusal cases before approved submission and independent review. P10 follows a real merge. D462 keeps live School hosting checks separate.
