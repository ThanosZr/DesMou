# DesMou 0.56.0 · Recover a study without its source

15 December 2026 · [Current plan](DESMOU_NEXT_STEPS.md) · [D508–D510](DESMOU_DECISIONS_09.md) · [OPT-083](DESMOU_OPTIMIZATION_02.md)

## Αν δεν ανοίγει η εκφώνηση ή η λύση

Στα **Έγγραφα → Μελέτες και σημειώσεις → Τα πρόχειρά μου**, βρες το θέμα από τον τίτλο και τη διαδρομή του. Αν το ίδιο θέμα εμφανίζεται δύο φορές, σύγκρινε το αποτύπωμα Git κάτω από τη διαδρομή. Η ημερομηνία αφορά την τελευταία αλλαγή της μελέτης, που μπορεί να ήταν μια σημείωση.

Επίλεξε **Ανάγνωση αποθηκευμένου προχείρου**. Το κείμενο ανοίγει μόνο για ανάγνωση, ακόμη και χωρίς σύνδεση. Με **Απόκρυψη προχείρου** κλείνει το κείμενο. Με Escape επιστρέφεις στις σημειώσεις. Αν κάποιος άλλαξε τη μελέτη σε άλλο παράθυρο, ανανέωσε τη λίστα και επίλεξε ξανά την εγγραφή. Η λίστα εξετάζει 16 μελέτες τη φορά. Πάτησε **Παλαιότερες μελέτες** ακόμη και αν η τρέχουσα ομάδα δεν περιέχει πρόχειρα.

Για να συνεχίσεις την επεξεργασία με τα ίδια βήματα, άνοιξε την ίδια ακριβώς έκδοση της λύσης. Χρειάζεται η ίδια διαδρομή στο ίδιο αποθετήριο και το ίδιο περιεχόμενο. Μια νέα έκδοση ανοίγει με χωριστές σημειώσεις, πρόοδο και πρόχειρο. Η θέση ανάγνωσης συνδέεται και με το συγκεκριμένο PDF. Αν λείπουν η πηγή και το αντίγραφο της cache, παραμένουν διαθέσιμα το αποθηκευμένο πρόχειρο και οι σημειώσεις. Αλλαγές που δεν πρόλαβαν να αποθηκευτούν χάνονται.

## Operator walkthrough with synthetic data

Start with [the consented walkthrough](DESMOU_RESUME_055.md). Use a test workspace and a private folder, outside source control. The commands below run from the source checkout. They operate on an existing, trusted DesMou library. No network service accepts a backup path.

1. Save a draft, note, completed step and PDF bookmark. Leave a second document open with an unsaved edit. Record the source version and expected page locally.
2. Run `python -m tools.library_recovery backup "WORKSPACE"` where WORKSPACE is the folder containing `private/library.sqlite3`. Store the printed SHA-256 separately from the snapshot. Protect the file in `private/backups`. It contains unencrypted private data, including earlier revisions, cleared text and local metadata. Keep a separate protected copy for disk loss.
3. Save a later change in the original workspace. From the trusted copy, run `python -m tools.library_recovery restore "SNAPSHOT.sqlite3" SHA256 "NEW_FOLDER"`. Use an unused folder. A wrong digest, invalid database or existing destination must fail. The digest checks accidental changes. It cannot establish authorship.
4. The destination contains a separate SQLite library. The normal launcher still uses its usual workspace. No automatic switch or merge takes place. For a reproducible browser rehearsal, run `python -m tools.study_resume`. Its third phase starts the server against the newly restored synthetic workspace. It blocks remote reads, opens Documents, checks the exact source identity, explicitly displays the saved answer and hides it. A simulated 404 offers the same option and a delayed response cannot reopen hidden text.
5. The snapshot covers database records only. Back up files in Documents, attachments and other separately stored files independently. The snapshot excludes the public board, PDF and Markdown caches, browser profile and OS credential store. A document entry may have no corresponding file after recovery. Keep the original workspace intact. Independent operator and clean-device sign-off are open.

## Verification

- `python -m unittest tests.test_library tests.test_study -v` checks committed WAL state, digest mismatch, malformed bookmarks, inconsistent or stale heads, failed migration, a competing destination, stale reads, cleared drafts, and source deletion, replacement and exact return. A cached board can describe an older revision until refreshed. The board keeps its own tree and file list together across overlapping reads.
- `python -m tools.study_resume` and `python -m tools.study_windows` use local Chrome, Node Playwright and synthetic data. The scan harness needs Pillow and pypdfium2. The two-window check changes a note before the draft is opened. A 409 requires refreshing. The notes copy excludes the answer.
- `python -m tools.study_e2e` exercises the revised-source path with the isolated renderer on supported CI systems. `python -m tools.study_drafts_bench` compares equivalent metadata pages and confirms the restored records. No real submission, approval or publishing action occurs.

## Lineage and open acceptance

The [0.55 lab](https://github.com/ThanosZr/DesMou/tree/lab-desmou-0.55.0-resume) and main resolved to 890898a8050f56360865a174f7d71e4df846f538. Its tree was 0f80ef7aeac2c30f4144ee6294c937a0a0a8f426. Checkout logs matched all 21 successful jobs for that parent. [Foundation](https://github.com/ThanosZr/DesMou/actions/runs/49603739093) 4/4, [Browser](https://github.com/ThanosZr/DesMou/actions/runs/49603739396) 11/11, [WASM](https://github.com/ThanosZr/DesMou/actions/runs/49603739096) 3/3, [Package](https://github.com/ThanosZr/DesMou/actions/runs/49603739130) 3/3. Record the final 0.56.0 commit and its own runs separately.

D450 applies. Retain all labs. Real phone and screen-reader testing, clean installs with an independent operator, a consented student and the [R52 sandbox](DESMOU_SANDBOX_SETUP.md) still require participants or hardware. Check [P10](DESMOU_SANDBOX_TEST.md) anonymously only after a real merge. Track live School infrastructure separately under D462. Media and driving stay unchanged.
