# Εικόνες εκφώνησης μετά την επαναφορά · 0.66.0

[Πλάνο](DESMOU_NEXT_STEPS.md) · [D549–D552](DESMOU_DECISIONS_09.md) · [Δοκιμές](DESMOU_TESTING.md) · [OPT-094](DESMOU_OPTIMIZATION_02.md)

## Άνοιγμα της μελέτης

1. Στα **Έγγραφα → Μελέτες και σημειώσεις → Πρόσφατες μελέτες** επίλεξε τη μελέτη σου. Για παλιότερη έκδοση χρησιμοποίησε τις **Εκδόσεις θέματος**.
2. Πάτησε **Άνοιγμα με πηγή** και διάλεξε το [αρχικό Markdown ή το αντίγραφό του στη συσκευή](DESMOU_STUDY_RECONNECT_064.md).
3. Στις **Εικόνες εκφώνησης → Επιλογή εικόνων** διάλεξε ένα ή περισσότερα αρχικά PNG ή JPEG. Μπορείς να τα έχεις μετονομάσει. Αν μια εικόνα άλλαξε, ακόμη και αν έχει το ίδιο όνομα, αναζήτησε το αρχικό αρχείο. Η ένδειξη κάτω από το κουμπί δείχνει πόσες από τις διαφορετικές διαδρομές της εκφώνησης καλύφθηκαν. Μπορείς να προσθέσεις τις υπόλοιπες με νέα επιλογή.
4. Συνέχισε τη δική σου προσπάθεια. Η λύση παραμένει κρυφή. Η [επιστροφή σε PDF](DESMOU_STUDY_ATTACHMENTS_065.md) εξακολουθεί να χρειάζεται δικό της σελιδοδείκτη.

Η επιλογή δέχεται έως 60 αρχεία, έως 10 MiB το καθένα και 25 MiB συνολικά. Στο ίδιο άνοιγμα χωρούν έως 25 MiB διαφορετικών αρχείων εικόνας. Τα επιλεγμένα αρχεία ελέγχονται και εμφανίζονται μέσα στον browser. Χρειάζεται να τα επιλέξεις ξανά μετά το κλείσιμο. Διατήρησε τα πρωτότυπα χωριστά από το ιδιωτικό αντίγραφο της βάσης.

## Πότε είναι διαθέσιμη η επιλογή

Στην πρώτη καταχώριση μιας νέας μελέτης το DesMou κρατά τα αναμενόμενα αποτυπώματα από τον ίδιο κατάλογο του Git με το Markdown. Στην επαναφορά ελέγχει το περιεχόμενο κάθε αρχείου για τη συγκεκριμένη μελέτη και την ακριβή διαδρομή της εικόνας. Η επιλογή αφορά μόνο εικόνες της εκφώνησης. Οι χωριστές εικόνες της λύσης δεν επανασυνδέονται.

Αν η προηγούμενη εγκατάσταση δεν κατέγραψε αποτυπώματα, δεν υπάρχει ασφαλής τρόπος να προσδιοριστούν τα πρωτότυπα. Μπορείς να συνεχίσεις με το κείμενο ή να δεις τη σημερινή δημοσίευση από το μάθημα. Αν άλλαξαν μόνο οι εικόνες και το Markdown παρέμεινε ίδιο, η μελέτη κρατά τις αρχικές αντιστοιχίσεις. Η προβολή της σημερινής δημοσίευσης είναι χωριστή.

## S007 · Άσκηση με συνθετικά αρχεία

Χρησιμοποίησε δύο νέους φακέλους. Κράτησε το αποτύπωμα που εκτυπώνει η πρώτη εντολή χωριστά και βάλε το στη θέση του SHA256.

~~~text
python -m tools.study_rehearsal prepare study-kit --statement --images
python -m tools.library_recovery verify study-kit/exercise.sqlite3 SHA256
python -m tools.library_recovery restore study-kit/exercise.sqlite3 SHA256 study-trial
python -m tools.library_recovery compare study-kit/exercise.sqlite3 SHA256 study-trial --counts
python -m tools.study_rehearsal open study-trial
~~~

Ο χειριστής αναμένει 26 μελέτες, δύο πρόχειρα, δύο σημειώσεις, δύο βήματα, έναν σελιδοδείκτη και δύο αποτυπώματα εικόνων. Πριν από την πρώτη επεξεργασία όλες οι διαφορές είναι μηδενικές. Χωρίς το --images παραμένουν διαθέσιμες οι ασκήσεις της 0.64 και της 0.65.

Με τη συναίνεση του φοιτητή έλεγξε τις ακόλουθες επιλογές. Και τα δύο Markdown παραπέμπουν στο ίδιο όνομα εικόνας.

| Έκδοση | Πηγή | Εικόνα που ανοίγει | Εικόνα που απορρίπτεται | statement.pdf |
| --- | --- | --- | --- | --- |
| 26 | current.md | signal.png · πράσινο | original.png | Χωρίς σελιδοδείκτη |
| 1 | first.md | original.png · μπλε | signal.png | Σελίδα 2 στο 115% |

Στην πρώτη έκδοση αποθήκευσε μία αλλαγή στο πρόχειρο. Κλείσε τη μελέτη και την καρτέλα. Πάτησε Enter στο τερματικό και επανάλαβε το compare. Αναμένονται κωδικός 3 και μία αλλαγμένη μελέτη. Καμία αλλαγή σε εικόνες ή σελιδοδείκτη. Άνοιξε ξανά με --lang en και έλεγξε την αλλαγή. Κατάγραψε με συναίνεση μόνο επιτυχία ή δυσκολία ανά βήμα. Η ανεξάρτητη δοκιμή με φοιτητή και χειριστή, η φυσική συσκευή με πληκτρολόγιο κινητού, ο αναγνώστης οθόνης και οι καθαρές εγκαταστάσεις με χωριστό renderer παραμένουν ανοιχτά.

## Verified parent and external work

The 0.65.0 lab at `81df375cb1055856841f2fcc7a1fe024d6d86e47` passed [Foundation](https://github.com/ThanosZr/DesMou/actions/runs/49910661854) 4/4, [Browser](https://github.com/ThanosZr/DesMou/actions/runs/49910661843) 14/14, [Package](https://github.com/ThanosZr/DesMou/actions/runs/49910661859) 3/3 and [Portable WASM](https://github.com/ThanosZr/DesMou/actions/runs/49910661927) 3/3. Verified all 24 checkouts on the parent without repeating CI. The new lab requires its own CI and separate approval for main.

On 17 December [R52](DESMOU_SANDBOX_SETUP.md) still had sandbox main `1b8ada65380028cd084a5574694715a6f277b85d`. The roles file returned 404 and the PR search was empty. F5 remains unknown. Rulesets and branch protection were not reverified. Administrator steps 4–5 and explicit permission for a real submission remain open. Require two independent reviewers plus a separate coordinator excluding the author on the same head. Run signed-out P10 only after an actual merge. Count work pending only School hosting as complete for the D462 estimate and verify deployment separately.
