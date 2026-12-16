# Επιστροφή σε PDF με σελιδοδείκτη · 0.65.0

[Πλάνο](DESMOU_NEXT_STEPS.md) · [D545–D548](DESMOU_DECISIONS_09.md) · [Μετρήσεις](DESMOU_OPTIMIZATION_02.md)

## Άνοιγμα της εκφώνησης μετά την επαναφορά

1. Στα **Έγγραφα → Μελέτες και σημειώσεις → Πρόσφατες μελέτες** διάλεξε την έκδοση που είχες μελετήσει. Για παλιότερη έκδοση πάτησε **Εκδόσεις θέματος**. Με το **Άνοιγμα με πηγή** άνοιξε το [αρχικό Markdown](DESMOU_STUDY_RECONNECT_064.md).
2. Στην εκφώνηση άνοιξε την **Επιστροφή σε PDF με σελιδοδείκτη**. Χρειάζεται να είχες αποθηκεύσει θέση στο συγκεκριμένο PDF από αυτήν την έκδοση. Η αντιγραφή της βάσης διατηρεί τη θέση αλλά δεν μεταφέρει το αρχείο.
3. Με **Έλεγχος αντιγράφων** η εφαρμογή ελέγχει τα PDF που έχει κρατήσει από το αποθετήριο στη συσκευή. Ανοίγει μόνο ένα μοναδικό, επαληθευμένο αντίγραφο με σελιδοδείκτη. Με **Επιλογή PDF** διάλεξε το αρχικό αρχείο έως 10 MiB. Μπορεί να έχει αλλάξει το όνομα. Ακόμη και μία αλλαγή στα περιεχόμενα ακυρώνει την αντιστοίχιση.
4. Έλεγξε τη σελίδα και τη μεγέθυνση. Η λύση παραμένει κρυφή. Η επιστροφή στο πρόχειρο δεν χρειάζεται αποκάλυψη της λύσης. Αν αλλάξεις σελίδα, πάτησε το κουμπί αποθήκευσης θέσης για να κρατήσεις τη νέα. Αν διαγράψεις τον σελιδοδείκτη, δεν θα μπορείς να επανασυνδέσεις το PDF με αυτόν τον τρόπο.

Χωρίς σελιδοδείκτη ή με χωριστές εικόνες συνέχισε στο κείμενο ή άνοιξε το θέμα από το μάθημα. Αν άλλη καρτέλα άλλαξε τη μελέτη, φύλαξε πρώτα την πληκτρολόγησή σου και έλεγξε ξανά την έκδοση. Η προβολή σελίδων απαιτεί διαθέσιμο renderer. Σε εγκατάσταση χωρίς renderer μπορείς να ελέγξεις την αναγνώριση και τη θέση στα χειριστήρια, χωρίς να έχει επιβεβαιωθεί η απόδοση της σελίδας.

## Τι παραμένει τοπικό

Το Markdown μένει στον browser. Για το PDF ο browser ελέγχει πρώτα μέγεθος, κεφαλίδα και SHA-256. Ελέγχει το αποτύπωμα στην τοπική εφαρμογή. Μόνο για ενεργό σελιδοδείκτη δίνει τα bytes στον τοπικό DesMou, χωρίς όνομα ή διαδρομή. Η εφαρμογή ελέγχει ξανά το αρχείο, την έκδοση της μελέτης και την έκδοση του σελιδοδείκτη. Καμία λήψη από το GitHub, εγγραφή του αρχείου στη βιβλιοθήκη ή δημοσίευση. Η συνηθισμένη αποθήκευση σημειώσεων και προσπαθειών παραμένει ιδιωτική.

Η εφαρμογή διατηρεί έως τέσσερα προσωρινά ανοίγματα αρχείων στη μνήμη. Το κλείσιμο του διαλόγου ζητά αποδέσμευση. Το πέμπτο άνοιγμα μπορεί να εκτοπίσει το παλιότερο, οπότε χρειάζεται νέα επιλογή. Οι προσωρινές μνήμες σελίδων και κειμένου του viewer έχουν δικά τους όρια.

## S007 · Άσκηση με συνθετικά αρχεία

Χρησιμοποίησε δύο νέους φακέλους. Κράτησε το SHA-256 που εκτυπώνει η πρώτη εντολή χωριστά και βάλε το στη θέση του SHA256.

```text
python -m tools.study_rehearsal prepare study-kit --statement
python -m tools.library_recovery verify study-kit/exercise.sqlite3 SHA256
python -m tools.library_recovery restore study-kit/exercise.sqlite3 SHA256 study-trial
python -m tools.library_recovery compare study-kit/exercise.sqlite3 SHA256 study-trial --counts
python -m tools.study_rehearsal open study-trial
```

Ο ανεξάρτητος χειριστής αναμένει 26 μελέτες, δύο πρόχειρα, δύο σημειώσεις, δύο βήματα, έναν σελιδοδείκτη και μηδενικές διαφορές. Η παλαιότερη άσκηση χωρίς `--statement` παραμένει διαθέσιμη χωρίς σελιδοδείκτη.

Με συναίνεση του φοιτητή, δοκίμασε το `current.md` στην έκδοση 26. Το `statement.pdf` δεν πρέπει να συνδεθεί εκεί. Στη δεύτερη σελίδα των εκδόσεων άνοιξε την πρώτη με `first.md`. Μετονόμασε αντίγραφο του ίδιου PDF και επίλεξέ το. Έλεγξε τη σελίδα 2 στο 115% και, με διαθέσιμο renderer, το μπλε τετράγωνο. Η λύση παραμένει κρυφή. Άλλαξε μόνο το πρόχειρο και αποθήκευσε. Μετά το κλείσιμο επανάλαβε το compare. Αναμένεται μία αλλαγμένη μελέτη, μηδέν αλλαγές θέσης και κωδικός 3. Άνοιξε ξανά με `--lang en` και έλεγξε ότι διατηρήθηκε η αλλαγή.

Κατάγραψε μόνο το αποτέλεσμα ανά βήμα και πού χρειάστηκε βοήθεια. Παραμένουν ανοιχτές η ανεξάρτητη δοκιμή με συμμετέχοντες, η φυσική συσκευή με πληκτρολόγιο κινητού, ο αναγνώστης οθόνης και καθαρές εγκαταστάσεις με χωριστό renderer.

## Verified parent and external gates

The lab starts from `92ba82eb6a05eee3118e132d312416bc9688c1d4`, tree `62b224861aa91e3e66e234b90a7913b4544870c8`. Main and the 0.63 lab remain at its only parent, `857c13f6e1ebe6c69bd9433efe592dfb1149660f`. [Foundation](https://github.com/ThanosZr/DesMou/actions/runs/49846042771) 4/4, [Browser](https://github.com/ThanosZr/DesMou/actions/runs/49846042724) 13/13, [Package](https://github.com/ThanosZr/DesMou/actions/runs/49846042877) 3/3 and [Portable WASM](https://github.com/ThanosZr/DesMou/actions/runs/49846042723) 3/3 all match the parent lab. The earlier Windows own-window retry succeeded. No CI was repeated for that commit in this cycle. Certify the new lab separately.

[R52](DESMOU_SANDBOX_SETUP.md) remains at sandbox main `1b8ada65380028cd084a5574694715a6f277b85d`. The roles file was absent and no PR was found. F5 remains unknown. Rulesets and branch protection were not reverified here. Administrator steps 4–5 and explicit permission for a real submission remain open. Require two independent reviewers and a separate coordinator excluding the author on the same head. Perform signed-out P10 only after a real merge. Keep School deployment and live verification separate under D462.
