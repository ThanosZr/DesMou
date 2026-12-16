# Συνέχεια με την αρχική πηγή · 0.64.0

[Πλάνο](DESMOU_NEXT_STEPS.md) · [D541–D544](DESMOU_DECISIONS_09.md) · [OPT-092](DESMOU_OPTIMIZATION_02.md)

## Άνοιγμα χωρίς σύνδεση

1. Στα **Έγγραφα → Μελέτες και σημειώσεις → Πρόσφατες μελέτες** έλεγξε μάθημα και διαδρομή. Στις **Εκδόσεις θέματος** μπορείς να διαλέξεις και παλιότερη έκδοση.
2. Πάτησε **Άνοιγμα με πηγή**. Το **Τοπικό αντίγραφο** λειτουργεί όταν η αντίστοιχη λύση βρίσκεται ακόμη στον τοπικό κατάλογο του επιλεγμένου αποθετηρίου και το DesMou έχει κρατήσει αντίγραφο. Η επαναφορά της βάσης από μόνη της δεν μεταφέρει αυτά τα αρχεία.
3. Αν έχεις το πρωτότυπο, πάτησε **Επιλογή αρχείου .md**. Χρειάζεται το ίδιο περιεχόμενο σε UTF-8 έως 1 MiB. Μπορεί να αλλάξει το όνομα του αρχείου. Ακόμη και μια αλλαγή στα κενά ή στις αλλαγές γραμμής δίνει διαφορετική έκδοση. Το αρχείο μένει στον browser για αυτή την προβολή.
4. Έλεγξε την εκφώνηση και συνέχισε τη δική σου προσπάθεια. Η λύση παραμένει κρυφή μέχρι να τη ζητήσεις. Με Ctrl+S ή ⌘S αποθηκεύεις στο ίδιο πεδίο της συγκεκριμένης έκδοσης. Το αρχείο που διάλεξες μένει ανέπαφο. Για χωριστές εικόνες ή PDF χρησιμοποίησε τη συνηθισμένη προβολή του θέματος από το μάθημα.

Αν η εγγραφή έχει αλλάξει σε άλλο παράθυρο, ανανέωσε τη λίστα και ξαναδιάλεξε την έκδοση. Αν δεν υπάρχει το αρχικό αρχείο, μπορείς πάντα να [διαβάσεις τα αποθηκευμένα πεδία](DESMOU_STUDY_RESTORE_063.md) χωριστά. Απόφυγε την ανάμειξη εκδόσεων. Ο έλεγχος του αρχείου δεν πιστοποιεί την ορθότητα της λύσης.

## S007 · Άσκηση με ανεξάρτητο χειριστή και φοιτητή

Χρησιμοποίησε συνθετικά δεδομένα και συναίνεση των συμμετεχόντων. Διάλεξε δύο ονόματα φακέλων που δεν υπάρχουν. Από τον φάκελο του Git εκτέλεσε

```text
python -m tools.study_rehearsal prepare study-kit
```

Κράτησε χωριστά το SHA-256 που εμφανίζεται. Ο χειριστής χρησιμοποιεί το αποτύπωμα στη θέση του SHA256 σε όλες τις εντολές. Το πρώτο βήμα πρέπει να δώσει 26 μελέτες, δύο πρόχειρα, δύο σημειώσεις, δύο ολοκληρωμένα βήματα και κανέναν σελιδοδείκτη.

```text
python -m tools.library_recovery verify study-kit/exercise.sqlite3 SHA256
python -m tools.library_recovery restore study-kit/exercise.sqlite3 SHA256 study-trial
python -m tools.library_recovery compare study-kit/exercise.sqlite3 SHA256 study-trial --counts
python -m tools.study_rehearsal open study-trial
```

Πριν από την πρώτη αλλαγή όλα τα πλήθη διαφορών πρέπει να είναι μηδέν. Η εντολή open περιμένει τις 26 ταυτότητες της άσκησης. Ανοίγει την εφαρμογή με προσωρινά διαπιστευτήρια μνήμης και απενεργοποιημένη τη μεταφορά του GitHub workflow. Μείνε στη μελέτη, χωρίς είσοδο σε λογαριασμό ή χρήση προσωπικού υλικού. Για αγγλικό περιβάλλον πρόσθεσε `--lang en` στην open.

Ζήτησε από τον φοιτητή να βρει την πρώτη έκδοση στη δεύτερη σελίδα των **Εκδόσεων θέματος**. Το `current.md` αντιστοιχεί στην έκδοση 26 και πρέπει να απορριφθεί στην πρώτη. Με το `first.md` να ανοίξει την πρώτη, να συνεχίσει την προσπάθεια πριν δει τη λύση και να αποθηκεύσει μία αλλαγή. Κλείσε την καρτέλα και πάτησε Enter στο τερματικό. Επανάλαβε το compare και περίμενε μόνο μία αλλαγμένη μελέτη, με κωδικό εξόδου 3. Άνοιξε ξανά τον ίδιο χώρο και έλεγξε ότι η αλλαγή παρέμεινε και ότι η έκδοση 26 δεν άλλαξε. Το αρχικό αντίγραφο εξακολουθεί να περνά το verify.

Κατάγραψε επιτυχία ή δυσκολία ανά βήμα και πού χρειάστηκε βοήθεια. Μην καταγράψεις πρόσωπα, κείμενα, αρχεία ή στοιχεία σύνδεσης. Η άσκηση δεν υποκαθιστά τη δοκιμή με φυσικό πληκτρολόγιο κινητού, αναγνώστη οθόνης, χωριστό PDF renderer ή ανεξάρτητους συμμετέχοντες.

## Evidence and outstanding gates

Verified main and 0.63 lab `857c13f6e1ebe6c69bd9433efe592dfb1149660f`, tree `6ae9997c7bb0b9805ad1de06a28ad691bbe83253`, parent `8580cda211544740e53b8ca142884da341657168`. The approved promotion from 0.61 includes 0.62. [Foundation](https://github.com/ThanosZr/DesMou/actions/runs/49737458040) 4/4, [Browser](https://github.com/ThanosZr/DesMou/actions/runs/49737457934) 12/12, [Package](https://github.com/ThanosZr/DesMou/actions/runs/49737458081) 3/3 and [Portable WASM](https://github.com/ThanosZr/DesMou/actions/runs/49737457956) 3/3 matched all 22 checkouts without rerunning. The new lab requires its own CI and a separate owner decision for main.

Local Windows work used Python 3.12.14, Node 24 and Chrome with generated data. The [test plan](DESMOU_TESTING.md) separates the local PDF adapter from the installed renderer. In a separate synthetic walkthrough, changing the first of 26 versions and restarting with a different locale gave exactly one changed study. A 30-cycle local 4×8 check for each of courses, documents and mixed views used the same three return methods and a synthetic raster adapter. No page errors or foreign requests were seen. Linux PSS is a separate measurement.

[R52](DESMOU_SANDBOX_SETUP.md) still requires administrator steps 4–5. On 16 December the sandbox main remained at `1b8ada65380028cd084a5574694715a6f277b85d`. No roles file or PR was found. F5 remains unknown. Obtain approval for a real submission. Require two independent reviewers plus a separate coordinator excluding the author on the same SHA, then a signed-out P10 only after merge. Keep School hosting verification separate under D462.
