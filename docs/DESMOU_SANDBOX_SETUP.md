# DesMou · Στήσιμο του sandbox για τη ροή GitHub του Mplas (USER D135/D136, D141–D143, D171)

Οδηγός για τον ιδιοκτήτη. Τα ίδια βήματα υπάρχουν και μέσα στο DesMou: **Ροή GitHub → «Για τον ιδιοκτήτη: στήσιμο του sandbox, βήμα-βήμα»** (στο τέλος της καρτέλας). Εκεί κάθε βήμα έχει κουμπί που ανοίγει την ακριβή σελίδα του GitHub, συμπληρωμένη όπου γίνεται. Όλα γίνονται με κλικ, χωρίς git.

Τίποτα μυστικό δεν μπαίνει στο DesMou ή στο repository: δεν χρειάζεται client secret ούτε private key του App. Το repository του Mplas (`ece-ntua-exam-solutions/Problems-Solutions`) δεν αγγίζεται. «github.com» σημαίνει ότι το βήμα γίνεται στο GitHub. Όλα τα άλλα γίνονται στο DesMou, στην καρτέλα **«Ροή GitHub»**, που ανοίγει από το κουμπί του αριστερού πάνελ κάτω από τα «Έγγραφα». Αν το κουμπί λείπει, τρέχει παλιότερη έκδοση: άνοιξε το DesMou από το branch `lab-desmou-0.9.0-workflow`.

## Κατάσταση 08/12/2026 (D393): το App υπάρχει και το DesMou το έχει έτοιμο
Το βήμα 6 έγινε στις 08/12/2026 από τη συνεδρία ανάπτυξης, με τα κλικ στο Chrome του ιδιοκτήτη και με το ρητό «ναι» του: το GitHub App **«DesMou Sandbox (desmou-sandbox)»** στο organization `desmou-sandbox` (App ID 6119345, **Client ID `Iv23liETx4vwbWzeFHz3`**, όνομα στη διεύθυνση `desmou-sandbox-desmou-sandbox`), Device Flow ναι, webhook όχι, Contents και Pull requests «Read and write», «Any account» (για τη διαδρομή του fork). Εγκαταστάθηκε (installation 190533068) **μόνο** στο `desmou-sandbox/desmou-solutions-sandbox`. Δεν δημιουργήθηκε client secret ούτε private key: η σελίδα έγραψε «You must generate a private key in order to install your GitHub App», αλλά η εγκατάσταση έγινε χωρίς αυτό. Το DesMou έρχεται πια με το sandbox, το Client ID και το όνομα του App **ως προεπιλογές** (`desmou/api/workflow.py`: `SANDBOX_REPO`, `SANDBOX_CLIENT_ID`, `SANDBOX_APP`): όποιος ανοίξει τη Ροή GitHub μπορεί να πατήσει «Σύνδεση με GitHub» χωρίς να γράψει τίποτα· τα βήματα 3 και 7 παρακάτω χρειάζονται μόνο για άλλο sandbox. **Δεν έχει ακόμη δοκιμαστεί στο github.com ότι ο κωδικός συσκευής δουλεύει** (η συνεδρία ανάπτυξης δεν φτάνει σε αυτό το endpoint): η πρώτη σύνδεση του ιδιοκτήτη είναι η απόδειξη. Μένουν δικά του τα βήματα 4–5 (αρχεία ρόλων και rulesets).

## Τι καθορίζει τις επιλογές (D137, D142)
- Ένα fine-grained token **δεν** μπορεί να συνεισφέρει σε repository όπου ο κάτοχός του είναι απλός (εξωτερικός) collaborator. Σε **organization** τα μέλη μπορούν να χρησιμοποιήσουν και token. Το GitHub App (κωδικός συσκευής) δουλεύει και στις δύο περιπτώσεις.
- Σε organization υπάρχουν teams, οπότε το GitHub μπορεί να απαιτεί εγκρίσεις από συγκεκριμένα teams. Το repository του Mplas είναι ήδη σε organization.
- **Οι όροι του GitHub επιτρέπουν έναν δωρεάν λογαριασμό ανά άτομο.** Ένα άτομο μπορεί να έχει επιπλέον έναν machine account, μόνο για αυτοματοποιημένες εργασίες. Άρα οι 4 ρόλοι μιας πλήρους δοκιμής είναι **4 διαφορετικά άτομα** με δικούς τους λογαριασμούς: εσύ και 3 συμφοιτητές. Όχι λογαριασμοί δοκιμής από το ίδιο άτομο.
- Ένα GitHub App με «Only on this account» εγκαθίσταται μόνο στον λογαριασμό που το κατέχει. Για sandbox σε organization, το App φτιάχνεται **στις ρυθμίσεις του organization**, όχι του προσωπικού σου λογαριασμού.
- Η φόρμα του App συμπληρώνεται από το link (όνομα, homepage, webhook, δικαιώματα, ορατότητα). Το **Enable Device Flow** όμως δεν συμπληρώνεται από link και τσεκάρεται με το χέρι.

**Πρόταση:** sandbox σε δωρεάν organization (π.χ. `desmou-sandbox`). Το στήσιμο του ιδιοκτήτη στις 28/11/2026: organization `desmou-sandbox` και public repository `desmou-sandbox/desmou-solutions-sandbox` με README (βήματα 1–2 έτοιμα).

## Βήμα 0 · Ποιος κάνει τι
- Εσύ: maintainer και συντονιστής.
- Συμφοιτητής Α: λύτης.
- Συμφοιτητές Β και Γ: ελεγκτές. Ο συντονιστής δεν μετρά ποτέ και ως ελεγκτής.

Τα βήματα 1–8 τα κάνεις μόνος σου. Από τους άλλους χρειάζεσαι μόνο τα usernames τους στο βήμα 4, και τους ίδιους στα βήματα 9–10.

**Πριν από το βήμα 4** χρειάζεσαι τα usernames των δύο ελεγκτών (Β και Γ) και τη συναίνεσή τους: μπαίνουν στο `.desmou/roles.json`, που είναι δημόσιο. Το δικό σου username δεν μπαίνει στους ελεγκτές. Η φόρμα του βήματος 4 αρνείται ρόλους με τους οποίους κανένα pull request δεν θα μπορούσε να εγκριθεί (D171).

## Βήματα
1. **Organization (github.com).** Κουμπί «Νέο organization (δωρεάν)» ή https://github.com/account/organizations/new?plan=free.
   - Organization name: `desmou-sandbox`. Contact email: το δικό σου. «My personal account» → Next.
   - Στα μέλη: «Skip this step».
   - Έτοιμο όταν βλέπεις τη σελίδα `github.com/desmou-sandbox`.
2. **Repository (github.com).** Κουμπί «Νέο repository» ή https://github.com/new?owner=desmou-sandbox&name=desmou-solutions-sandbox&visibility=public.
   - Owner: το organization. Repository name: `desmou-solutions-sandbox`. **Public**. Add README: On → Create repository.
   - Αν το repository είναι ήδη στις Ρυθμίσεις (βήμα 3), η φόρμα ανοίγει συμπληρωμένη.
   - Μόνο συνθετικό ή αδειοδοτημένο περιεχόμενο: το repository είναι δημόσιο.
3. **Το repository στο DesMou.** Ροή GitHub → κουτί «Ρυθμίσεις (τις δίνει ο ιδιοκτήτης)». Αν είναι κλειστό, πάτα τον τίτλο του.
   - «Sandbox repository (owner/όνομα)»: `desmou-sandbox/desmou-solutions-sandbox` → «Αποθήκευση». Πρέπει να γράψει «Αποθηκεύτηκε.».
   - Το Client ID μπαίνει στο βήμα 7.
4. **Αρχεία του sandbox (DesMou → github.com).** Ροή GitHub → «Για τον ιδιοκτήτη», βήμα 4.
   - Συμπλήρωσε: Maintainer (εσύ) το **δικό σου username**, όχι το organization. Συντονιστές: το username σου. Ελεγκτές: τα usernames των Β και Γ, χωρισμένα με κόμμα, όχι το δικό σου (ο συντονιστής δεν μετρά ποτέ και ως ελεγκτής). Λύτες: κενό.
   - Πάτα **Έλεγχος ρόλων**. Το DesMou υπολογίζει τοπικά αν μένουν δύο διαφορετικοί ελεγκτές και χωριστός συντονιστής αφού εξαιρεθεί κάθε λύτης. Αν γράφει 1 / 2, μόνο ένας από τους δύο λύτες έχει διαθέσιμη ομάδα. Με κενή λίστα δοκιμάζεται υποθετικός λύτης εκτός της ομάδας. Ο έλεγχος δεν δημιουργεί αρχεία και δεν επαληθεύει δικαιώματα στο GitHub.
   - Πάτα «Δημιουργία αρχείων». Γράφει «Δημιουργήθηκαν στο …» και ανοίγει ο φάκελος. Στα Windows ο φάκελος είναι `%LOCALAPPDATA%\DesMou\sandbox-kit`. Αν δεν ανοίξει: Win+R → αυτή η διαδρομή → Enter.
   - Μετά «Ανέβασμα αρχείων» (https://github.com/desmou-sandbox/desmou-solutions-sandbox/upload/main) → σύρε μαζί τα `README.md`, `.desmou` και `.github`. **Όχι** το `rulesets`. Το νέο `README.md` αντικαθιστά το παλιό.
   - «Commit directly to the main branch» → Commit changes.
   - Αν οι φάκελοι με τελεία δεν ανεβαίνουν: Add file → Create new file → όνομα `.desmou/roles.json` → επικόλληση του περιεχομένου. Το ίδιο για τα `.github/CODEOWNERS` και `.github/pull_request_template.md`.
   - Έτοιμο όταν στη σελίδα του repo φαίνονται τα `.github`, `.desmou` και `README.md`.
   - **Πριν από το βήμα 5:** μετά τους κανόνες ούτε εσύ δεν γράφεις απευθείας στο main.
5. **Κανόνες (github.com).** Κουμπί «Rulesets του sandbox» ή https://github.com/desmou-sandbox/desmou-solutions-sandbox/settings/rules.
   - New ruleset ▾ → **Import a ruleset** → `sandbox-kit/rulesets/desmou-default-branch.json`.
   - Έλεγξε: Enforcement status **Active**, Bypass list **κενό** (οι κανόνες ισχύουν και για τον admin) → Create.
   - Ξανά με το `desmou-submission-branches.json`. Εκεί το Bypass list έχει «Repository admin» → Create.
   - Έτοιμο όταν η λίστα δείχνει «DesMou: default branch» και «DesMou: submission branches», και τα δύο Active.
   - Σημείωσε για τη συνεδρία ανάπτυξης αν το Import δέχτηκε και τα δύο αρχεία (αν έβγαλε σφάλμα, το κείμενό του αυτούσιο) και τι δείχνει το Bypass list του δεύτερου. Αυτά δεν τα βλέπει όποιος διαβάζει χωρίς σύνδεση (S1b/S2b στο `DESMOU_SANDBOX_TEST.md`).
   - Για αλλαγή αργότερα (π.χ. ρόλοι): ruleset → Disabled → αλλαγή → ξανά Active.
   - Σε organization, προαιρετικά: στο ruleset του κύριου κλάδου πρόσθεσε απαίτηση εγκρίσεων από teams (2 από το team ελεγκτών, 1 από το team συντονιστών).
6. **GitHub App, στο organization (github.com).** Κουμπί «Νέο GitHub App (στο organization)». Ανοίγει τη `https://github.com/organizations/desmou-sandbox/settings/apps/new?…` συμπληρωμένη με:
   - όνομα `DesMou Sandbox (desmou-sandbox)`, homepage `https://github.com/ThanosZr/DesMou`,
   - webhook off, Contents και Pull requests: Read and write, Only on this account.

   Εσύ:
   - Τσέκαρε το **Enable Device Flow** (απαραίτητο· δεν συμπληρώνεται από link).
   - Άφησε τσεκαρισμένο το «Expire user authorization tokens» και ατσέκαρτο το «Request user authorization (OAuth) during installation». Callback URL κενό.
   - Έλεγξε: Webhook «Active» ατσέκαρτο, Repository permissions Contents και Pull requests «Read and write», «Only on this account» → **Create GitHub App**. Αν το όνομα είναι πιασμένο, πρόσθεσε το username σου.
   - Σημείωσε το **Client ID** (ξεκινά με `Iv`· δεν είναι το App ID).
   - **Μην** πατήσεις «Generate a new client secret» ή «Generate a private key»· αγνόησε μήνυμα για private key. Αν η εγκατάσταση αρνηθεί χωρίς private key, σταμάτα και πες το στη συνεδρία ανάπτυξης.
   - Install App → Install (δίπλα στο organization) → Only select repositories → `desmou-solutions-sandbox` → Install.

   Το κουμπί «Τα Apps του organization» ξαναβρίσκει το App αργότερα. Για sandbox σε προσωπικό λογαριασμό υπάρχει το «App για sandbox σε προσωπικό λογαριασμό».
7. **Client ID και σύνδεση (DesMou).** Ρυθμίσεις → «Client ID του GitHub App» → «Αποθήκευση».
   - Κουτί «Σύνδεση» → «Σύνδεση με GitHub (κωδικός συσκευής)» → «Αντιγραφή» → επικόλληση στη σελίδα https://github.com/login/device που ανοίγει → έλεγχος εφαρμογής και δικαιωμάτων πριν από έγκριση. Αν δεν ανοίξει, πάτησε «Άνοιγμα ξανά». Δες τις [οδηγίες σύνδεσης](DESMOU_BROWSER_075.md).
   - Έτοιμο όταν γράφει «Συνδεδεμένος ως @…» και πού φυλάσσεται η σύνδεση (στα Windows: Διαχείριση διαπιστευτηρίων).
   - Η σύνδεση λήγει σε 8 ώρες και το DesMou την ανανεώνει μόνο του για περίπου 6 μήνες.
8. **Πρώτο πραγματικό pull request (DesMou, μόνο εσύ).**
   - Έγγραφα → «Νέο έγγραφο» με συνθετικό κείμενο → «Εκτύπωση / PDF» → Αποθήκευση ως PDF.
   - Μετά «⇪ Υποβολή» → «Φάκελος θέματος στο repository» → «Επιλογή PDF» → «Προεπισκόπηση όσων θα σταλούν».
   - «Κατάλαβα ότι…» → «Προετοιμασία (outbox)» → «Οι υποβολές μου» → «Αποστολή ως pull request» → «Άνοιγμα στο GitHub».
   - Αναμένεται: branch `submissions/…`, merge μπλοκαρισμένο (θέλει 3 εγκρίσεις· ο συντάκτης δεν μετρά).
   - **Μην το κλείσεις**: δώσε το link στη συνεδρία ανάπτυξης για έλεγχο.
9. **Τα άλλα άτομα (github.com).** Κουμπί «Άτομα του organization» → Invite member (ρόλος Member).
   - Όταν αποδεχτούν: «Συνεργάτες του sandbox» → Add people → ρόλος **Write**.
   - Τα usernames πρέπει να είναι αυτά του `roles.json` (βήμα 4).
   - Αν κάποιος χρησιμοποιήσει token και φαίνεται pending: Settings του organization → Personal access tokens → έγκριση.
10. **Πλήρης δοκιμή.**
    - Λύτης: DesMou 0.9.0 (ZIP του branch, Python 3.11+, Chrome ή Edge, `python run.py --lang el`), ίδιο repository και Client ID, σύνδεση, «⇪ Υποβολή».
    - Ελεγκτές: δεν χρειάζονται DesMou. Στο pull request (link ή QR) → Files changed → Review changes → Approve, στο github.com ή στο GitHub Mobile. Η έγκριση μετρά όπου κι αν έγινε, γιατί το DesMou διαβάζει την κατάσταση από το GitHub.
    - Συντονιστής: «Για έλεγχο» → «Έγκριση αυτής της έκδοσης» (μπαίνει το κλειδί στην έγκριση) → «Δημοσίευση (merge)» → «Ετοιμασία της ανάρτησης». Σε δοκιμή όχι ανάρτηση στο Forum.
    - Οποιοσδήποτε: «Έλεγχος κλειδιού».

11. **Υποβολή χωρίς ρόλο, μέσω fork (D389· δεν έχει δοκιμαστεί ακόμη στο github.com).** Όποιος δεν έχει ρόλο στο sandbox δεν γράφει στο repository του: στέλνει τη λύση από δικό του αντίγραφο (fork) και το pull request ανοίγει στο sandbox από εκεί.
    - **Εσύ, μία φορά, στο github.com:** Ο λογαριασμός που κατέχει το App (εδώ το organization `desmou-sandbox`) → Settings → Developer settings → GitHub Apps → το App → **Advanced** → **Make public** → «Yes, make this GitHub App public». (Αν φτιάχνεις το App τώρα, στη φόρμα του βήματος 6 διάλεξε «Any account» αντί για «Only on this account».) Τα δικαιώματα δεν αλλάζουν. Ένα ιδιωτικό App εγκαθίσταται μόνο στον λογαριασμό του κατόχου του, οπότε χωρίς αυτό ο συμφοιτητής δεν μπορεί να το εγκαταστήσει στο fork του.
    - Σημείωσε το **όνομα του App** όπως φαίνεται στο `github.com/apps/<όνομα>` (μικρά γράμματα και παύλες)· οι συμφοιτητές το γράφουν στις Ρυθμίσεις → «Όνομα του GitHub App».
    - **Ο συμφοιτητής χωρίς ρόλο (DesMou):** Ροή GitHub → Ρυθμίσεις: sandbox repository, Client ID και όνομα του App → «Αποθήκευση» → «Σύνδεση με GitHub (κωδικός συσκευής)» (όχι token: η διαδρομή fork θέλει τη σύνδεση του App). Μετά ⇪ Υποβολή → Προεπισκόπηση → «Κατάλαβα…» → Προετοιμασία → στις «Οι υποβολές μου» εμφανίζεται το κουτί «Αποστολή μέσω του δικού σου fork» με τρία βήματα:
      1. «Άνοιγμα της σελίδας Fork στο GitHub» → Create fork (το ✓ μπαίνει μόνο του σε λίγα δευτερόλεπτα).
      2. «Άνοιγμα της σελίδας εγκατάστασης του App» → διάλεξε τον λογαριασμό σου → **Only select repositories** → το fork σου → Install → «Έλεγχος ξανά».
      3. «Αποστολή ως pull request».
    - Έτοιμο όταν γράφει «pull request #… · από το fork …» και το pull request ανοίγει στο sandbox με head `<username>:submissions/…`. Έλεγχος: `python -m tools.sandbox_readback --pull <link>` (το P2 δέχεται head σε fork του sandbox).
    - **Δεν το έχουμε αποδείξει στο github.com:** το σημερινό αποτέλεσμα είναι από ένα mock. Πες στη συνεδρία ανάπτυξης αν το GitHub αρνήθηκε κάτι (το ακριβές κείμενο) και σε ποιο βήμα.

## Τι χρειάζεται η συνεδρία ανάπτυξης μετά
Το όνομα του repository, το Client ID (δημόσιο· **ποτέ** client secret, private key ή token στη συνομιλία), τα usernames με τους ρόλους, το link του pull request του βήματος 8, όσα σημείωσες στο βήμα 5, και αν επιτρέπεται να διαβάζει το sandbox. Τα ίδια γράφει και το DesMou κάτω από τα βήματα («Τι στέλνεις στη συνεδρία ανάπτυξης»). Η συνεδρία δεν συνδέεται ως κανένας από τους λογαριασμούς. Διαβάζει μόνο τα δημόσια στοιχεία των pull requests για να επιβεβαιώσει ότι οι κανόνες ισχύουν, και γράφει στο sandbox μόνο με ρητή έγκριση. Η τεκμηρίωση αλλάζει από MOCK σε REAL μόνο μετά από αυτόν τον έλεγχο (T009/T010 gate).

Ο έλεγχος γίνεται με `python -m tools.sandbox_readback --pull <link του pull request> --out αναφορά.json` (D166, `DESMOU_SANDBOX_TEST.md`). Κάνει μόνο αναγνώσεις, χωρίς token, και συγκρίνει αρχεία, κανόνες και εγκρίσεις με όσα περιμένει το DesMou. Μπορείς να το τρέξεις και εσύ από τον φάκελο του DesMou και να στείλεις την αναφορά. Η αναφορά περιέχει τα usernames των τεσσάρων ατόμων, γι' αυτό δεν μπαίνει στο repository χωρίς τη συναίνεσή τους.

## R52 · Πρώτη αδειοδοτημένη λύση Markdown (D455, D462)

Στις 12/12/2026 το δημόσιο sandbox είχε μόνο README. Ο έλεγχος με `python -m tools.sandbox_readback --repo desmou-sandbox/desmou-solutions-sandbox` έδειξε ότι λείπουν τα αρχεία του βήματος 4 και οι κανόνες του βήματος 5. Το App είναι προρυθμισμένο στο DesMou. Η επιτυχία της σύνδεσης με πραγματικό λογαριασμό μένει να επαληθευτεί.

1. Μετά τα βήματα 4 και 5 επανάλαβε τον έλεγχο. Επιβεβαίωσε τους τέσσερις συμμετέχοντες, την πρόσβασή τους, τη σύνδεση του App και το δικαίωμα δημοσίευσης του κειμένου και των εικόνων. Κράτησε το αρχικό αποθετήριο θεμάτων μόνο για ανάγνωση.
2. Για τη δοκιμή Markdown στο βήμα 8 ο λύτης επιλέγει το μάθημα, την εξεταστική και το πρόβλημα, εισάγει το αρχείο UTF-8 και ελέγχει το πρόχειρο. Το PDF είναι προαιρετικό. Στην προεπισκόπηση ελέγχει προορισμό, αρχεία και μεταδεδομένα πριν συναινέσει στην υποβολή.
3. Δύο διαφορετικοί ελεγκτές εξετάζουν την ίδια τελική έκδοση. Επιβεβαίωσε ότι πριν συμπληρωθούν οι εγκρίσεις η συγχώνευση παραμένει κλειδωμένη. Ο συντονιστής εγκρίνει και συγχωνεύει. Επανέλεγξε το PR με `python -m tools.sandbox_readback --pull URL`.
4. Χωρίς σύνδεση άνοιξε **Μάθημα → Λύσεις → Ενημέρωση από το GitHub** με επιλεγμένο το sandbox. Έλεγξε το σωστό θέμα, τη σφραγίδα, το κλειδί επιβεβαίωσης, τις εξισώσεις και τις εικόνες. Κατέγραψε το PR και το SHA που ελέγχθηκε. Μην αναρτήσεις δοκιμή στο Forum.

## 16/12/2026 · Έλεγχος του συγκεκριμένου συντάκτη

Το δημόσιο sandbox στο `1b8ada65380028cd084a5574694715a6f277b85d` είχε μόνο README.md, απροστάτευτη main, κανένα ruleset και κανένα PR. Το F5 παραμένει UNKNOWN. Μετά τα βήματα 4–5 έλεγξε ότι ο πραγματικός συντάκτης αφήνει δύο διαφορετικούς αξιολογητές και χωριστό συντονιστή. Η προεπισκόπηση ανοικτής λίστας υποθέτει συντάκτη εκτός των ρόλων. Μετά από εγκεκριμένη πραγματική υποβολή, έλεγξε [P5a και P7a](DESMOU_SANDBOX_TEST.md) στο ίδιο SHA.
