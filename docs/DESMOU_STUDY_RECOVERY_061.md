# Ανάκτηση μελέτης · 0.61.0

[Πλάνο](DESMOU_NEXT_STEPS.md) · [D524–D526](DESMOU_DECISIONS_09.md) · [OPT-087](DESMOU_OPTIMIZATION_02.md)

## Όταν δύο παράθυρα έχουν διαφορετικό κείμενο

1. Αν μια αποθήκευση αποτύχει επειδή άλλαξε η μελέτη αλλού, άφησε τη μελέτη ανοιχτή. Το κείμενο που πληκτρολόγησες μένει στο πεδίο. Η αυτόματη αποθήκευση του προχείρου σταματά σε σύγκρουση του προχείρου.
2. Πάτησε **Ανάγνωση αποθηκευμένου προχείρου** ή **Ανάγνωση αποθηκευμένης σημείωσης**. Σύγκρινε το κείμενο που εμφανίζεται με το δικό σου. Μπορείς να συνεχίσεις να γράφεις. Αν θέλεις να τα συνδυάσεις, επεξεργάσου το δικό σου κείμενο πριν επιλέξεις αποθήκευση.
3. Για να κρατήσεις τη λύση που έχεις μπροστά σου, πάτησε **Αντικατάσταση με το δικό μου κείμενο**. Στη σημείωση πάτησε **Διάβασα τη σημείωση — αποθήκευση του δικού μου κειμένου**. Όσο συγκρίνεις, η συντόμευση αποθήκευσης δεν αντικαθιστά το αποθηκευμένο κείμενο.
4. Για να πάρεις την αποθηκευμένη εκδοχή, πάτησε **Χρήση αποθηκευμένου κειμένου**. Αν είχε διαγραφεί, θα δεις **Χρήση κενού κειμένου**. Επιβεβαίωσε μόνο αν θέλεις να χαθούν οι διαφορές σου στο συγκεκριμένο πεδίο. Η επιλογή δεν γράφει στη βάση. Τα υπόλοιπα πεδία και η εμφάνιση της λύσης μένουν όπως ήταν.
5. Αν το άλλο παράθυρο αποθήκευσε ξανά ή πληκτρολόγησες όσο περίμενες, διάβασε ξανά την αποθηκευμένη εκδοχή. Ενεργοποίησε πάλι την αυτόματη αποθήκευση μόνο αν τη θέλεις.

Το [ιστορικό μελέτης](DESMOU_HISTORY_060.md) αφορά εκδόσεις της πηγής. Η ανάκτηση εδώ αφορά την τρέχουσα αποθήκευση. Κείμενο που δεν πρόλαβε να αποθηκευτεί πριν κλείσει η εφαρμογή δεν ανακτάται με αυτή τη λειτουργία.

## Επιστροφή στην εκφώνηση

Άνοιξε την εκφώνηση PDF. Όταν εμφανιστεί η σελίδα, πάτησε **Αποθήκευση** στην περιοχή του σελιδοδείκτη. Άλλαξε σελίδα και μεγέθυνση. Με τη **Μετάβαση** επιστρέφεις και στα δύο μαζί. Η **Ανανέωση** διαβάζει την αποθηκευμένη θέση χωρίς να μετακινήσει την προβολή. Χρησιμοποίησέ την αν άλλαξες θέση σε άλλο παράθυρο ή αν απέτυχε η ανάγνωση. Αν απέτυχε η ίδια η εικόνα, πάτησε **Επανάληψη προβολής**. Η **Αφαίρεση** διαγράφει τον συγκεκριμένο σελιδοδείκτη.

## Επόμενη δοκιμή με συμμετέχοντες

Με συναίνεση, ζήτησε από φοιτητή να δοκιμάσει πρώτα τη δική του λύση, να αποθηκεύσει σημείωση, να τη βρει στα Έγγραφα και να ανοίξει παλιότερη έκδοση μετά την πρώτη σελίδα του ιστορικού. Χρησιμοποίησε συνθετικό θέμα. Ζήτησε ακύρωση ανάκτησης, έπειτα επιλογή αποθηκευμένου κειμένου σε ένα μόνο πεδίο και επιστροφή στη θέση του PDF. Κατάγραψε αν ολοκληρώθηκαν τα βήματα και πού χρειάστηκε βοήθεια. Μην καταγράψεις κείμενο ή στοιχεία του συμμετέχοντος.

Ανεξάρτητος χειριστής να ακολουθήσει την [επαλήθευση](DESMOU_ACCESS_057.md) και την [επαναφορά σε νέο χώρο](DESMOU_RECOVERY_056.md). Χρειάζονται επίσης κινητό με πληκτρολόγιο οθόνης, ακρόαση και αναγνώστης οθόνης, καθώς και καθαρές εγκαταστάσεις με χωριστό renderer.

## Reproduction and limits

- `python -m unittest tests.test_study tests.test_native_windows tests.test_sandbox_readback tests.test_library tests.test_pdf_scan tests.test_pdf_complex -v` covers field selection and rejection, removed text and heads, child sessions, independent review capacity, recovery and PDF fixtures. Platform-specific raster tests have their own prerequisites.
- `python -m tools.study_windows` uses Chrome with Node Playwright and a synthetic repository. It tests cancellation, a delayed response while typing, another save, a guarded retry, isolation between fields, notes-only copying, 51 source versions and a numbered transfer function. `tools.doctools_e2e` also checks the KaTeX annotation in browser CI. The earlier Firefox insertion failure remains unexplained.
- `python -m tools.study_resume` uses a test adapter limited to precomputed PDFium and Pillow images of generated inputs. It compares decoded dimensions and the SHA-256 of the PNG response after an offline restart at 115% on page 768 of a scan and rotated page 4 of a five-page PDF. It exercises failed bookmark reads, stale writes, failed preview, retry, repeated mounts and a private database restore without the source. `tools.study_e2e` exercises the isolated renderer separately in browser CI.
- R52 read-only observation on 16 December 2026 at `1b8ada65380028cd084a5574694715a6f277b85d` in [the sandbox](https://github.com/desmou-sandbox/desmou-solutions-sandbox) found only README.md, unprotected main, no rulesets and no pull requests. The administrator still needs [steps 4–5](DESMOU_SANDBOX_SETUP.md). Check [F5](DESMOU_SANDBOX_TEST.md), sign-in and denied actions before any approved licensed submission. Require two independent reviewers and a separate coordinator on the same head. Only a real merge enables the signed-out P10 check. Track School hosting, DNS/TLS, permissions, approved data and a second device separately under D462.

## Verified parent

`lab-desmou-0.60.0-study-history` at `e56b8ba45c7789fa59d3f9adec8894c882d1353a`, tree `a3212827b38ca602a2aef964616770c91abb4f75`, passed [Foundation](https://github.com/ThanosZr/DesMou/actions/runs/49674824506) 4/4, [Package](https://github.com/ThanosZr/DesMou/actions/runs/49674824316) 3/3, [Portable WASM](https://github.com/ThanosZr/DesMou/actions/runs/49674824612) 3/3 and [Browser](https://github.com/ThanosZr/DesMou/actions/runs/49674825166) 12/12 on attempt 2. Checkout SHA matched all 22 jobs. Main remained at `59355b23e4d4366a9a84c3b9a07d4e3e543b2883`. Keep the 0.59 branch separate. Record the new lab SHA and checks in the handoff. Main requires separate owner approval.

## Διορθώσεις D527–D529

Με την εστίαση στο πρόχειρο ή σε σημείωση, το Escape χρησιμοποιεί τον ίδιο έλεγχο με το **Κλείσιμο**. Η ακύρωση της επιβεβαίωσης διατηρεί και τα δύο πεδία. Το Ctrl+F ακολουθεί την προβολή PDF στη μετακίνησή της σε άλλο παράθυρο. Η επιστροφή από το Forum στα θέματα παραμένει σταθερή όταν ανανεωθούν οι ρυθμίσεις.

Στο αρχικό `1c499d032685e75ef5060c9315109a1776eefbab` πέρασαν 20 από τα 22 jobs. Το [WebKit](https://github.com/ThanosZr/DesMou/actions/runs/49683366895/job/153047929616) και η [δοκιμή παραθύρων](https://github.com/ThanosZr/DesMou/actions/runs/49683366895/job/153047929852) χρειάζονται επαλήθευση σε νέο SHA. Δες [έλεγχο αλλαγών](DESMOU_TESTING.md) και [μετρήσεις](DESMOU_OPTIMIZATION_02.md). Η τοπική δοκιμή με Chrome δεν πιστοποιεί WebKit, πραγματικό κινητό ή αναγνώστη οθόνης.
