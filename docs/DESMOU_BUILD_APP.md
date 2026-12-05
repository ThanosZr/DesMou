# DesMou · Εκτελέσιμο: build και εκτέλεση / Executable: build and run (T014-A)

Ελληνικά πρώτα, English below. Τεχνικό αρχείο: `DESMOU_T014_A_PACKAGE.md`. Αποφάσεις: D194–D199 στο `DESMOU_DECISIONS_03.md`.

## Ελληνικά

### Τι είναι
Ένα εκτελέσιμο του DesMou για Windows, macOS ή Linux, φτιαγμένο με PyInstaller. Δεν χρειάζεται εγκατεστημένη Python ούτε Git για να τρέξει. Με έναν Chromium browser στον υπολογιστή (Google Chrome, Microsoft Edge, Chromium ή Brave) το DesMou ανοίγει σε αυτόν ως παράθυρο εφαρμογής, με νέο προσωρινό profile σε κάθε εκκίνηση. Χωρίς Chromium ανοίγει σε καρτέλα του προεπιλεγμένου browser (Firefox, Safari κ.ά.) και το λέει (USER D256). Το δικό του παράθυρο του DesMou (pywebview) δεν είναι ακόμη μέσα στο εκτελέσιμο· υπάρχει από τον πηγαίο κώδικα με `requirements-window.txt` και `--window`.

Είναι **δοκιμαστικό build, όχι έκδοση**: δεν είναι υπογεγραμμένο, δεν έχει ακόμη renderer PDF (μένει εκτός μέχρι τον έλεγχο της άδειάς του) και το ίδιο το DesMou διανέμεται με την άδεια MIT (`LICENSE.txt` δίπλα στο εκτελέσιμο, USER D215).

### Έτοιμο build από το CI
Σε κάθε push σε `lab-desmou-*` το workflow «DesMou package build» φτιάχνει ένα build για κάθε σύστημα και το κρατά 14 ημέρες ως artifact: GitHub → Actions → «DesMou package build» → το run → Artifacts → `desmou-package-windows-latest`, `desmou-package-macos-latest` ή `desmou-package-ubuntu-22.04`. Μέσα υπάρχει το `DesMou-<έκδοση>-<σύστημα>-<αρχιτεκτονική>.zip` (ή `.tar.gz` για Linux), το `.sha256` του και το `build-report.json`. Για να το κατεβάσεις χρειάζεσαι λογαριασμό GitHub.

### Φτιάξε το μόνος σου
Κάθε σύστημα φτιάχνει μόνο για τον εαυτό του (το PyInstaller δεν κάνει cross-build): σε Windows για Windows, σε Mac για την αρχιτεκτονική του Mac, σε Linux για Linux.

1. Python 3.11, 3.12 ή 3.13 (Windows/macOS: από python.org· Linux: η Python της διανομής με το `venv`, π.χ. `sudo apt install python3-venv`).
2. Πάρε τον κώδικα: `git clone https://github.com/ThanosZr/M-DesMou.git` και `cd desmou` (ή κατέβασε το ZIP του branch από το GitHub και άνοιξέ το).
3. Ένα ξεχωριστό περιβάλλον για το εργαλείο build:
   - Windows: `py -3.12 -m venv .venv` και `.venv\Scripts\activate`
   - macOS/Linux: `python3 -m venv .venv` και `source .venv/bin/activate`
4. Το καρφιτσωμένο εργαλείο build (ο pip ελέγχει το SHA-256 κάθε αρχείου):
   `python -m pip install --only-binary=:all: --require-hashes -r tools/requirements-build.txt`
5. Build: `python tools/build_app.py --archive`
   Το αποτέλεσμα είναι στο `dist/DesMou/` (μέσα το `DesMou.exe`, το `DesMou` ή το `DesMou.app`, μαζί με `README.txt`, `THIRD_PARTY_NOTICES.txt`, `licenses/` και `BUILD-INFO.json`) και το archive στο `dist/`.
6. Προαιρετικά: `python tools/build_app.py --measure` μετρά την εκκίνηση του πακέτου και του κώδικα στον ίδιο υπολογιστή (ανοίγει και κλείνει μερικές φορές ένα παράθυρο). Σε Linux χωρίς οθόνη: `xvfb-run -a python tools/build_app.py --measure`.

Το build σταματά με μήνυμα αν: λείπει το σωστό PyInstaller· βρεθεί native βιβλιοθήκη χωρίς καταγεγραμμένη άδεια ή βιβλιοθήκη GPL (readline, gdbm)· μπει στο πακέτο κάτι που δεν πρέπει (renderer PDF, ιδιωτικά δεδομένα, tests, fixtures)· ή αποτύχει ο έλεγχος του πακέτου (`--package-check`).

### Εκτέλεση
- **Windows:** άνοιξε το ZIP (δεξί κλικ → «Εξαγωγή όλων»), μετά διπλό κλικ στο `DesMou\DesMou.exe`. Το SmartScreen μπορεί να πει «Τα Windows προστάτευσαν τον υπολογιστή σας»: «Περισσότερες πληροφορίες» → «Εκτέλεση οπωσδήποτε». Μόνο για αντίγραφο που έφτιαξες εσύ ή κατέβασες από το Actions του repository.
- **macOS:** άνοιξε το ZIP (διπλό κλικ), μετά διπλό κλικ στο `DesMou/DesMou.app`. Την πρώτη φορά το macOS λέει ότι δεν μπορεί να επαληθεύσει το «DesMou»: Ρυθμίσεις συστήματος → Απόρρητο και ασφάλεια → «Open Anyway» (macOS 15 και νεότερα)· σε macOS 14 και παλαιότερα, Control-κλικ στο `DesMou.app` → Άνοιγμα. Η υπογραφή είναι μόνο ad hoc, χωρίς notarization. Το build του CI είναι για Apple silicon (arm64)· για Mac με Intel φτιάξ' το σε εκείνο τον Mac.
- **Linux:** `tar xzf DesMou-*-linux-x64.tar.gz` και `./DesMou/DesMou`. Το build του CI θέλει glibc 2.35 ή νεότερη (Ubuntu 22.04, Debian 12, Fedora 36 και μετά).

Τα δεδομένα σου μένουν στον φάκελο δεδομένων του λογαριασμού σου (Windows `%LOCALAPPDATA%\DesMou`, macOS `~/Library/Application Support/DesMou`, Linux `~/.local/share/DesMou`), όχι στον φάκελο του προγράμματος, και είναι τα ίδια με του DesMou από τον κώδικα. Αν σβήσεις τον φάκελο του προγράμματος, τα δεδομένα μένουν.

### Τι δεν κάνει ακόμη
- Προβολή PDF: ο PDF viewer λέει ότι το πακέτο δεν έχει renderer· το PDF κατεβαίνει κανονικά. Για προβολή, τρέξε `python run.py` από τον κώδικα.
- Υπογραφή (Authenticode, Apple Developer ID, notarization): θέλει λογαριασμούς του ιδιοκτήτη· δεν έχει γίνει.
- Δεν έχει γίνει δοκιμή σε «καθαρό» υπολογιστή με φυσικό χρήστη. Ό,τι έχει δοκιμαστεί είναι στο `DESMOU_T014_A_PACKAGE.md`.

## English

### What it is
A DesMou executable for Windows, macOS or Linux, built with PyInstaller. It needs no installed Python and no Git. With a Chromium browser on the computer (Google Chrome, Microsoft Edge, Chromium or Brave), DesMou opens in it as an app window, with a new temporary profile at every start. Without one, it opens in a tab of the default browser (Firefox, Safari, …) and says so (USER D256). DesMou's own window (pywebview) is not inside the executable yet; it is available from a source checkout with `requirements-window.txt` and `--window`.

It is **a test build, not a release**: unsigned, without a PDF renderer yet (left out until its licence check), and DesMou itself is under the MIT licence (`LICENSE.txt` beside the executable, USER D215).

### A ready build from CI
On every push to `lab-desmou-*` the "DesMou package build" workflow builds once per system and keeps the result for 14 days as an artifact: GitHub → Actions → "DesMou package build" → the run → Artifacts → `desmou-package-windows-latest`, `desmou-package-macos-latest` or `desmou-package-ubuntu-22.04`. It holds `DesMou-<version>-<system>-<arch>.zip` (`.tar.gz` for Linux), its `.sha256` and `build-report.json`. Downloading needs a GitHub account.

### Build it yourself
Each system builds for itself only (PyInstaller does not cross-build): Windows for Windows, a Mac for that Mac's architecture, Linux for Linux.

1. Python 3.11, 3.12 or 3.13 (Windows/macOS: from python.org; Linux: the distribution's Python with `venv`, e.g. `sudo apt install python3-venv`).
2. Get the source: `git clone https://github.com/ThanosZr/M-DesMou.git` and `cd desmou` (or download the branch's ZIP from GitHub and unpack it).
3. A separate environment for the build tool:
   - Windows: `py -3.12 -m venv .venv` and `.venv\Scripts\activate`
   - macOS/Linux: `python3 -m venv .venv` and `source .venv/bin/activate`
4. The pinned build tool (pip checks the SHA-256 of every file):
   `python -m pip install --only-binary=:all: --require-hashes -r tools/requirements-build.txt`
5. Build: `python tools/build_app.py --archive`
   The result is `dist/DesMou/` (`DesMou.exe`, `DesMou` or `DesMou.app`, with `README.txt`, `THIRD_PARTY_NOTICES.txt`, `licenses/` and `BUILD-INFO.json`), and the archive in `dist/`.
6. Optional: `python tools/build_app.py --measure` measures the start-up of the package and of the source on the same computer (it opens and closes a window a few times). On Linux without a display: `xvfb-run -a python tools/build_app.py --measure`.

The build stops with a message when: the pinned PyInstaller is missing; a native library has no recorded licence, or is a GPL library (readline, gdbm); something that must not be in a package is in it (PDF renderer, private data, tests, fixtures); or the package check (`--package-check`) fails.

### Run it
- **Windows:** unpack the ZIP (right-click → "Extract All"), then double-click `DesMou\DesMou.exe`. SmartScreen may say "Windows protected your PC": "More info" → "Run anyway". Only for a copy you built or downloaded from the repository's Actions.
- **macOS:** unpack the ZIP (double-click), then double-click `DesMou/DesMou.app`. The first time macOS says it cannot verify "DesMou": System Settings → Privacy & Security → "Open Anyway" (macOS 15 and later); on macOS 14 and earlier, Control-click `DesMou.app` → Open. The app is signed ad hoc only and not notarized. The CI build is for Apple silicon (arm64); for an Intel Mac, build it on that Mac.
- **Linux:** `tar xzf DesMou-*-linux-x64.tar.gz` and `./DesMou/DesMou`. The CI build needs glibc 2.35 or newer (Ubuntu 22.04, Debian 12, Fedora 36 and later).

Your data stays in your account's application-data folder (Windows `%LOCALAPPDATA%\DesMou`, macOS `~/Library/Application Support/DesMou`, Linux `~/.local/share/DesMou`), not in the program's folder, and is the same as for DesMou run from the source. Deleting the program's folder leaves the data.

### Not yet
- PDF preview: the PDF viewer says the package has no renderer; the PDF still downloads. For previews, run `python run.py` from the source.
- Signing (Authenticode, Apple Developer ID, notarization): needs the owner's accounts; not done.
- No test on a "clean" computer with a physical user yet. What was tested is in `DESMOU_T014_A_PACKAGE.md`.
