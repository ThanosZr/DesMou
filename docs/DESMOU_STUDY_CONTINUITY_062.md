# Συνέχεια μελέτης · 0.62.0

[Πλάνο](DESMOU_NEXT_STEPS.md) · [D530–D534](DESMOU_DECISIONS_09.md) · [Μετρήσεις](DESMOU_OPTIMIZATION_02.md)

## Συνέχισε τη δουλειά σου χωρίς την πηγή

1. Στα **Έγγραφα → Μελέτες και σημειώσεις** πάτησε **Τα πρόχειρά μου**. Διάλεξε τη μελέτη, διάβασε το αποθηκευμένο πρόχειρο και πάτησε **Επεξεργασία προχείρου**. Για μια σημείωση, άνοιξε την **Ανάγνωση σημειώσεων** και επίλεξε τη γραμμή που σε ενδιαφέρει.
2. Έλεγξε την **Πηγή και έκδοση**. Αν άνοιξες παλιότερη έκδοση από το ιστορικό του θέματος, η αλλαγή θα μείνει σε εκείνη την έκδοση. Το κείμενο της τρέχουσας μελέτης δεν αλλάζει.
3. Πάτησε αποθήκευση ή Ctrl+S / ⌘S. Το Escape ζητά επιβεβαίωση αν υπάρχουν αλλαγές. Το ξεχωριστό παράθυρο επεξεργασίας δεν κάνει αυτόματη αποθήκευση. Η διαγραφή παραμένει στη μελέτη με την πηγή ανοιχτή.
4. Αν προηγήθηκε αποθήκευση από άλλο παράθυρο, πάτησε **Σύγκριση με το αποθηκευμένο κείμενο**. Το δικό σου κείμενο παραμένει στο πεδίο. Διάλεξε **Χρήση αποθηκευμένου κειμένου** ή επεξεργάσου το δικό σου και πάτησε **Αντικατάσταση αποθηκευμένου κειμένου**. Αν αφαιρέθηκε το πεδίο, κράτησε ιδιωτικό αντίγραφο του κειμένου σου πριν κλείσεις.

Η αναζήτηση και το αντίγραφο σημειώσεων εξακολουθούν να εξαιρούν τα πρόχειρα. Δεν ανακτώνται διαγραμμένα κείμενα ούτε πληκτρολόγηση που δεν αποθηκεύτηκε πριν από διακοπή.

## Όταν χρειάζεσαι ξανά την εκφώνηση

Άνοιξε το PDF. Με **Στην εκφώνηση PDF** μετακινείς την εστίαση από τη λύση στην προβολή. Με **Στο κείμενό μου** επιστρέφεις στην τελευταία ορατή σημείωση ή στο πρόχειρο. Η κρυφή λύση μένει κρυφή. Η **Επιστροφή στην προηγούμενη θέση** επαναφέρει σελίδα και μεγέθυνση χωρίς αλλαγή του σελιδοδείκτη. Οι τελευταίες 16 θέσεις ισχύουν όσο μένει ανοιχτή η μελέτη.

## Έλεγχος νέου χώρου από χειριστή

Χρησιμοποίησε μόνο έμπιστο τοπικό αντίγραφο και το SHA-256 που κράτησες κατά τη δημιουργία του. Το αντίγραφο περιλαμβάνει ιδιωτικό ιστορικό. Φύλαξέ το όπως την αρχική βάση. Τα ξεχωριστά αρχεία εγγράφων, συνημμένα, προσωρινές μνήμες και διαπιστευτήρια δεν μεταφέρονται. Ακολούθησε τις [οδηγίες ανάκτησης](DESMOU_RECOVERY_056.md).

```text
python -m tools.library_recovery verify SNAPSHOT SHA256
python -m tools.library_recovery restore SNAPSHOT SHA256 NEW_WORKSPACE
python -m tools.library_recovery compare SNAPSHOT SHA256 NEW_WORKSPACE
```

Ο προορισμός της επαναφοράς πρέπει να μην υπάρχει. Τρέξε το `compare` αμέσως μετά, πριν ξεκινήσεις την επεξεργασία. Ο κωδικός 0 δηλώνει ταύτιση των τρεχουσών εγγραφών μελέτης και σελιδοδεικτών, μαζί με τις διαγραφές. Ο κωδικός 3 δηλώνει διαφορά, ακόμη και αν τα πλήθη είναι ίδια. Σφάλμα ανάγνωσης ή επαλήθευσης επιστρέφει 1. Δεν εμφανίζεται προσωπικό κείμενο. Η σύγκριση δεν αφορά κάθε πίνακα της βάσης.

Σε δοκιμαστικό χώρο άνοιξε εκ νέου τη βιβλιοθήκη χωρίς πηγή, άλλαξε ένα πρόχειρο και μία σημείωση και επιβεβαίωσε μετά από επανεκκίνηση ότι παρέμειναν. Τότε η διαφορά από το αρχικό αντίγραφο είναι αναμενόμενη. Ο έλεγχος πακέτου εκτελεί ξεχωριστή συνθετική επαναφορά σε προσωρινούς φακέλους.

## Verified parent and remaining checks

The approved main and retained 0.61 lab resolve to `f99c297fef818880d6d063adb95a98f61bccae8e`, tree `9db5e1721f08e765f8c34cbb0b043e38150ecf35`. [Foundation](https://github.com/ThanosZr/DesMou/actions/runs/49721415963) 4/4, [Browser](https://github.com/ThanosZr/DesMou/actions/runs/49721415959) 12/12, [Package](https://github.com/ThanosZr/DesMou/actions/runs/49721416025) 3/3 and [Portable WASM](https://github.com/ThanosZr/DesMou/actions/runs/49721416508) 3/3 passed on attempt 1. Checkout logs matched all jobs. The withdrawn 0.59 lab is outside this history. Verify the new lab separately.

On 16 December the [sandbox](https://github.com/desmou-sandbox/desmou-solutions-sandbox) remained at `1b8ada65380028cd084a5574694715a6f277b85d`, README only, unprotected main, no roles, rulesets or PR. F5 remains UNKNOWN. Follow [steps 4–5](DESMOU_SANDBOX_SETUP.md), check access and denied actions and obtain approval before any real submission. Two independent reviewers and a separate coordinator must approve the same head. [P10](DESMOU_SANDBOX_TEST.md) follows an actual merge. Keep live School infrastructure separate under D462.

Open S007 acceptance includes a consenting student, an independent recovery operator, real mobile input and screen reader, and clean installations with the separate renderer. Use synthetic data. Record task completion and points of difficulty without personal content. See [automated checks](DESMOU_TESTING.md).
