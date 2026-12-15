'use strict';
// T007 slice 3 (USER D111(a), D114): the Markdown Studio tools inside the document editor.
// Markdown Studio 10.0.1 is a functional reference only (D103: no licence, no code used).
// Three panels of an editor view, opened from its toolbar:
//  - Equation: ready blocks found by search (Greek, accent-free or greeklish), symbols and
//    structures, a live KaTeX preview, and the formula at the cursor (or the selection)
//    edited in place;
//  - Table: cells with per-column alignment and a header row; Markdown, LaTeX tabular,
//    array, bmatrix or pmatrix; a spreadsheet range (TSV/CSV) pasted into any cell; the
//    table at the cursor edited in place;
//  - Cover: a cover page kept in the document's private record (plain by default, or the
//    solutions-team layout); in Markdown the first sheet of the preview and of the printed
//    PDF, in LaTeX a titlepage block between marker comments of the main .tex file.
// Every change to the source goes through the editor's textarea (one undo step; autosave
// and the SHA-256 guard apply). DOM built with createElement/textContent only.
const dtWords={en:{eq:'∑ Equation',table:'▦ Table',cover:'▭ Cover',close:'Close',
    eqTitle:'Equation builder',eqSearch:'Find a block',eqSearchPh:'e.g. integral, κλάσμα, systima, fourier',noMatch:'No block matches.',more:'+{n} more',
    eqCode:'LaTeX',eqPreview:'Preview',symbols:'Symbols and structures',g_greek:'Greek',g_ops:'Operators and relations',g_struct:'Structures',
    mode:'Insert as',m_display:'display (own line)',m_inline:'inline',m_numbered:'numbered equation',m_plain:'LaTeX only',m_keep:'as it was ({n})',
    insert:'Insert at cursor',replace:'Replace in the document',copy:'Copy',copied:'Copied.',copyFailed:'Select the code and copy it.',
    editing:'Editing the formula at the cursor: {n}',editingSel:'The selection will be replaced.',moved:'The text changed meanwhile; inserted at the cursor instead.',
    inserted:'Inserted. Change it here and press “Replace” to update it.',
    previewErr:'Check the LaTeX: the preview shows an error.',noKatex:'The preview needs the offline math files (Documents → Offline files).',
    katexNote:'The preview uses KaTeX; LaTeX itself may accept more commands.',shortcut:'Ctrl+Enter in the code inserts it.',tooLong:'At most {n} characters.',
    imgH:'📷 From an image (ChatGPT)',img1:'1. Take a picture of the equation: a screenshot of its region (Windows: Win+Shift+S, macOS: Cmd+Shift+4) or the image file.',
    img2:'2. Copy the instructions, open ChatGPT, paste them there with the picture.',img3:'3. Paste ChatGPT’s answer in the LaTeX box above: the preview shows whether it reads right.',
    imgCopy:'Copy the instructions',imgChat:'↗ Open ChatGPT',imgPrivacy:'DesMou sends nothing: the picture and the text go to ChatGPT only if you put them there, under its terms. Check the result against the image.',
    imgCleaned:'The ``` / $ delimiters of the answer were removed.',fromImage:'Read from a picture: check it in the preview, the model can make mistakes.',imgReading:'Reading the picture…',imgToBox:'The image → LaTeX model is not installed: “Image → equation” opened with your picture.',imgBusy:'Another formula is being read; try again in a moment.',imgReadFailed:'The picture could not be read.',imgDrop:'Paste (Ctrl+V) or drop a picture of an equation here to read it.',imgFailed:'ChatGPT could not be opened.',
    imgPrompt:'The image shows a mathematical equation (or a few). Write ONLY its LaTeX code, as it would go inside $$ … $$: no $ or \\[ \\], no explanation. Use commands KaTeX accepts (amsmath: \\frac, \\sqrt, \\int, \\sum, aligned, cases, pmatrix). Several lines: one aligned block. Write \\text{?} where something cannot be read.',
    tbTitle:'Table builder',rows:'Rows',cols:'Columns',header:'First row is the header',format:'Format',
    f_markdown:'Markdown table',f_tabular:'LaTeX tabular (text)',f_array:'LaTeX array (math)',f_bmatrix:'matrix [ ]',f_pmatrix:'matrix ( )',
    lines:'Lines',l_header:'under the header',l_grid:'grid',l_none:'none',align:'Alignment of column {n}',a_l:'⇤ left',a_c:'↔ centre',a_r:'⇥ right',
    caption:'Caption (LaTeX table float, optional)',paste:'Paste from a spreadsheet',
    pasteHint:'Copy cells in Excel, LibreOffice or Google Sheets and paste them into any cell; or paste them here (separated by tabs, commas or semicolons).',
    fill:'Fill the table',tooBig:'At most {r} rows and {c} columns; the rest was left out.',cell:'Row {r}, column {c}',code:'Code',
    tableEditing:'Editing the table at the cursor.',simplified:'Part of this table’s LaTeX (column types, merged cells or commands) is not kept by the builder.',
    mathCells:'Cells are LaTeX math.',textCells:'Cells are text; $…$ inside a cell stays math.',previewContent:'Preview of the content',
    cvTitle:'Cover page',style:'Style',s_plain:'Plain',s_team:'Solutions team',brand:'Team line',titleF:'Title',subtitle:'Exam / subtitle',author:'Author',solver:'Solver',
    reviewerA:'Reviewer A',reviewerB:'Reviewer B',date:'Date',tagline:'Tagline',accent:'Accent colour',
    cvSave:'Save the cover',cvApply:'Save and write it into {n}',cvRemove:'Remove the cover',cvSaved:'Cover saved.',cvRemoved:'Cover removed.',
    cvApplied:'The cover is in {n}, between the “desmou:cover” comments.',cvNoDoc:'No \\begin{document} in {n}.',cvMainOnly:'Open {n} in the editor to place the cover there.',
    cvMdNote:'The first page of the preview and of “Print / PDF”.',cvTexNote:'A titlepage at the start of the document; DesMou rewrites only the lines between its marker comments.',
    cvPrivate:'What you type here stays in the private record of this document, on this computer.',cvUnsaved:'Not saved yet',cvConflict:'The document changed elsewhere; press save again.',
    navNone:'Open a document in the editor first (Documents).',brandDefault:'NTUA ECE EXAM SOLUTIONS TEAM',taglineDefault:'Solutions written by students for students',nobody:'—'},
el:{eq:'∑ Εξίσωση',table:'▦ Πίνακας',cover:'▭ Εξώφυλλο',close:'Κλείσιμο',
    eqTitle:'Βοηθός εξισώσεων',eqSearch:'Βρες έτοιμο block',eqSearchPh:'π.χ. ολοκλήρωμα, κλάσμα, systima, fourier',noMatch:'Κανένα block δεν ταιριάζει.',more:'+{n} ακόμη',
    eqCode:'LaTeX',eqPreview:'Προεπισκόπηση',symbols:'Σύμβολα και δομές',g_greek:'Ελληνικά',g_ops:'Πράξεις και σχέσεις',g_struct:'Δομές',
    mode:'Εισαγωγή ως',m_display:'ξεχωριστή εξίσωση',m_inline:'μέσα στο κείμενο',m_numbered:'αριθμημένη εξίσωση',m_plain:'σκέτο LaTeX',m_keep:'όπως ήταν ({n})',
    insert:'Εισαγωγή στη θέση του κέρσορα',replace:'Αντικατάσταση στο έγγραφο',copy:'Αντιγραφή',copied:'Αντιγράφηκε.',copyFailed:'Επίλεξε τον κώδικα και αντίγραψέ τον.',
    editing:'Επεξεργάζεσαι τον τύπο στη θέση του κέρσορα: {n}',editingSel:'Θα αντικατασταθεί η επιλογή.',moved:'Το κείμενο άλλαξε στο μεταξύ· μπήκε στη θέση του κέρσορα.',
    inserted:'Μπήκε. Άλλαξέ το εδώ και πάτα «Αντικατάσταση» για να ενημερωθεί.',
    previewErr:'Έλεγξε το LaTeX: η προεπισκόπηση δείχνει σφάλμα.',noKatex:'Η προεπισκόπηση θέλει τα offline αρχεία μαθηματικών (Έγγραφα → Offline αρχεία).',
    katexNote:'Η προεπισκόπηση γίνεται με KaTeX· το ίδιο το LaTeX μπορεί να δέχεται και περισσότερες εντολές.',shortcut:'Ctrl+Enter στον κώδικα: εισαγωγή.',tooLong:'Έως {n} χαρακτήρες.',
    imgH:'📷 Από εικόνα (ChatGPT)',img1:'1. Πάρε εικόνα της εξίσωσης: στιγμιότυπο της περιοχής της (Windows: Win+Shift+S, macOS: Cmd+Shift+4) ή το αρχείο της εικόνας.',
    img2:'2. Αντίγραψε τις οδηγίες, άνοιξε το ChatGPT και επικόλλησέ τες εκεί μαζί με την εικόνα.',img3:'3. Επικόλλησε την απάντηση του ChatGPT στο πλαίσιο LaTeX παραπάνω: η προεπισκόπηση δείχνει αν διαβάστηκε σωστά.',
    imgCopy:'Αντιγραφή οδηγιών',imgChat:'↗ Άνοιγμα ChatGPT',imgPrivacy:'Το DesMou δεν στέλνει τίποτα: η εικόνα και το κείμενο πάνε στο ChatGPT μόνο αν τα βάλεις εσύ, με τους όρους του. Έλεγξε το αποτέλεσμα με την εικόνα.',
    imgCleaned:'Αφαιρέθηκαν τα ``` / $ της απάντησης.',fromImage:'Διαβάστηκε από εικόνα: έλεγξέ το στην προεπισκόπηση, το μοντέλο μπορεί να κάνει λάθος.',imgReading:'Διαβάζεται η εικόνα…',imgToBox:'Το μοντέλο εικόνας → LaTeX δεν είναι εγκατεστημένο: άνοιξε το «Εικόνα → εξίσωση» με την εικόνα σου.',imgBusy:'Διαβάζεται ήδη άλλος τύπος· δοκίμασε ξανά σε λίγο.',imgReadFailed:'Η εικόνα δεν διαβάστηκε.',imgDrop:'Επικόλλησε (Ctrl+V) ή σύρε εδώ μια εικόνα εξίσωσης για να διαβαστεί.',imgFailed:'Δεν άνοιξε το ChatGPT.',
    imgPrompt:'Στην εικόνα υπάρχει μια μαθηματική εξίσωση (ή λίγες). Γράψε ΜΟΝΟ τον κώδικα LaTeX της, όπως θα έμπαινε μέσα σε $$ … $$: χωρίς $ ή \\[ \\], χωρίς εξηγήσεις. Χρησιμοποίησε εντολές που δέχεται το KaTeX (amsmath: \\frac, \\sqrt, \\int, \\sum, aligned, cases, pmatrix). Πολλές γραμμές: ένα μπλοκ aligned. Γράψε \\text{?} όπου κάτι δεν διαβάζεται.',
    tbTitle:'Βοηθός πινάκων',rows:'Γραμμές',cols:'Στήλες',header:'Η πρώτη γραμμή είναι κεφαλίδα',format:'Μορφή',
    f_markdown:'πίνακας Markdown',f_tabular:'LaTeX tabular (κείμενο)',f_array:'LaTeX array (μαθηματικά)',f_bmatrix:'μητρώο [ ]',f_pmatrix:'μητρώο ( )',
    lines:'Γραμμές πλαισίου',l_header:'κάτω από την κεφαλίδα',l_grid:'πλέγμα',l_none:'καμία',align:'Στοίχιση στήλης {n}',a_l:'⇤ αριστερά',a_c:'↔ κέντρο',a_r:'⇥ δεξιά',
    caption:'Λεζάντα (πίνακας float του LaTeX, προαιρετικά)',paste:'Επικόλληση από λογιστικό φύλλο',
    pasteHint:'Αντίγραψε κελιά από Excel, LibreOffice ή Google Sheets και επικόλλησέ τα σε οποιοδήποτε κελί· ή εδώ (χωρισμένα με Tab, κόμμα ή ερωτηματικό).',
    fill:'Γέμισε τον πίνακα',tooBig:'Έως {r} γραμμές και {c} στήλες· τα υπόλοιπα έμειναν έξω.',cell:'Γραμμή {r}, στήλη {c}',code:'Κώδικας',
    tableEditing:'Επεξεργάζεσαι τον πίνακα στη θέση του κέρσορα.',simplified:'Μέρος του LaTeX αυτού του πίνακα (τύποι στηλών, συγχωνευμένα κελιά ή εντολές) δεν διατηρείται από τον βοηθό.',
    mathCells:'Τα κελιά είναι μαθηματικά LaTeX.',textCells:'Τα κελιά είναι κείμενο· ό,τι είναι μέσα σε $…$ μένει μαθηματικά.',previewContent:'Προεπισκόπηση περιεχομένου',
    cvTitle:'Εξώφυλλο',style:'Στυλ',s_plain:'Απλό',s_team:'Ομάδα επίλυσης θεμάτων',brand:'Γραμμή ομάδας',titleF:'Τίτλος',subtitle:'Εξέταση / υπότιτλος',author:'Συγγραφέας',solver:'Λύτης',
    reviewerA:'Ελεγκτής Α',reviewerB:'Ελεγκτής Β',date:'Ημερομηνία',tagline:'Σύνθημα',accent:'Χρώμα',
    cvSave:'Αποθήκευση εξωφύλλου',cvApply:'Αποθήκευση και εγγραφή στο {n}',cvRemove:'Αφαίρεση εξωφύλλου',cvSaved:'Το εξώφυλλο αποθηκεύτηκε.',cvRemoved:'Το εξώφυλλο αφαιρέθηκε.',
    cvApplied:'Το εξώφυλλο μπήκε στο {n}, ανάμεσα στα σχόλια «desmou:cover».',cvNoDoc:'Δεν υπάρχει \\begin{document} στο {n}.',cvMainOnly:'Άνοιξε το {n} στον editor για να μπει εκεί το εξώφυλλο.',
    cvMdNote:'Η πρώτη σελίδα της προεπισκόπησης και του «Εκτύπωση / PDF».',cvTexNote:'Ένα titlepage στην αρχή του εγγράφου· το DesMou ξαναγράφει μόνο τις γραμμές ανάμεσα στα σχόλια-σημάδια του.',
    cvPrivate:'Ό,τι γράφεις εδώ μένει στην ιδιωτική εγγραφή αυτού του εγγράφου, σε αυτόν τον υπολογιστή.',cvUnsaved:'Δεν έχει αποθηκευτεί ακόμη',cvConflict:'Το έγγραφο άλλαξε αλλού· πάτα ξανά αποθήκευση.',
    navNone:'Άνοιξε πρώτα ένα έγγραφο στον editor (Έγγραφα).',brandDefault:'ΟΜΑΔΑ ΕΠΙΛΥΣΗΣ ΘΕΜΑΤΩΝ ΣΗΜΜΥ',taglineDefault:'Λύσεις γραμμένες από φοιτητές για φοιτητές',nobody:'—'}};
const dtw=(k,n)=>{const s=(dtWords[typeof lang==='string'&&lang==='el'?'el':'en'][k])??k;return n===undefined?s:s.replace('{n}',String(n));};
const DT_LIMIT={code:20000,rows:50,cols:20,cell:2000,paste:200000};

// ---------------------------------------------------------------- equation blocks
// name [en, el], LaTeX, search words (both languages; greeklish is matched by skeleton).
const DT_BLOCKS=[
  [['Fraction','Κλάσμα'],String.raw`\frac{a}{b}`,'διαίρεση division ratio λόγος'],
  [['Powers and indices','Δυνάμεις και δείκτες'],String.raw`x_{n+1} = a\,x_n^{2}`,'εκθέτης exponent subscript superscript δείκτης'],
  [['Square root','Τετραγωνική ρίζα'],String.raw`\sqrt{a^2 + b^2}`,'ρίζα root sqrt'],
  [['n-th root','Ρίζα n τάξης'],String.raw`\sqrt[n]{x}`,'ρίζα root'],
  [['Definite integral','Ορισμένο ολοκλήρωμα'],String.raw`\int_{a}^{b} f(x)\,\mathrm{d}x`,'ολοκλήρωμα integral'],
  [['Double integral','Διπλό ολοκλήρωμα'],String.raw`\iint_{S} f(x,y)\,\mathrm{d}x\,\mathrm{d}y`,'ολοκλήρωμα integral επιφάνεια surface'],
  [['Line integral','Επικαμπύλιο ολοκλήρωμα'],String.raw`\oint_{C} \mathbf{E}\cdot\mathrm{d}\mathbf{l}`,'ολοκλήρωμα integral κυκλοφορία circulation πεδία fields'],
  [['Sum','Άθροισμα'],String.raw`\sum_{k=1}^{N} a_k`,'άθροισμα sum σειρά series'],
  [['Product','Γινόμενο'],String.raw`\prod_{k=1}^{N} a_k`,'γινόμενο product'],
  [['Limit','Όριο'],String.raw`\lim_{x \to 0} \frac{\sin x}{x} = 1`,'όριο limit'],
  [['Derivative','Παράγωγος'],String.raw`\frac{\mathrm{d}y}{\mathrm{d}x}`,'παράγωγος derivative'],
  [['Partial derivative','Μερική παράγωγος'],String.raw`\frac{\partial f}{\partial x}`,'μερική partial παράγωγος derivative'],
  [['Second-order ODE','Διαφορική 2ης τάξης'],String.raw`\frac{\mathrm{d}^2 y}{\mathrm{d}t^2} + 2\zeta\omega_n \frac{\mathrm{d}y}{\mathrm{d}t} + \omega_n^2\, y = 0`,'διαφορική εξίσωση ode differential equation ταλάντωση oscillator'],
  [['System of equations','Σύστημα εξισώσεων'],String.raw`\begin{cases} 2x + y = 5 \\ x - y = 1 \end{cases}`,'σύστημα system cases'],
  [['Piecewise function','Συνάρτηση κατά τμήματα'],String.raw`f(x) = \begin{cases} x^2, & x \ge 0 \\ -x, & x < 0 \end{cases}`,'κλάδους piecewise cases τμήματα'],
  [['Aligned equations','Στοιχισμένες εξισώσεις'],String.raw`\begin{aligned} V &= R\,I \\ P &= V\,I = R\,I^2 \end{aligned}`,'στοίχιση align aligned πολλές γραμμές multiline βήματα steps'],
  [['2×2 matrix','Μητρώο 2×2'],String.raw`A = \begin{bmatrix} a & b \\ c & d \end{bmatrix}`,'πίνακας μητρώο matrix'],
  [['3×3 matrix','Μητρώο 3×3'],String.raw`A = \begin{pmatrix} a_{11} & a_{12} & a_{13} \\ a_{21} & a_{22} & a_{23} \\ a_{31} & a_{32} & a_{33} \end{pmatrix}`,'πίνακας μητρώο matrix'],
  [['Column vector','Διάνυσμα στήλη'],String.raw`\mathbf{x} = \begin{bmatrix} x_1 \\ x_2 \\ x_3 \end{bmatrix}`,'διάνυσμα vector'],
  [['Determinant','Ορίζουσα'],String.raw`\det A = \begin{vmatrix} a & b \\ c & d \end{vmatrix} = ad - bc`,'ορίζουσα determinant'],
  [['Eigenvalues','Ιδιοτιμές'],String.raw`A\mathbf{v} = \lambda\mathbf{v}, \qquad \det(A - \lambda I) = 0`,'ιδιοτιμές ιδιοδιανύσματα eigenvalues eigenvectors γραμμική άλγεβρα linear algebra'],
  [['Norm and inner product','Νόρμα και εσωτερικό γινόμενο'],String.raw`\|\mathbf{x}\|_2 = \sqrt{\langle \mathbf{x}, \mathbf{x} \rangle}`,'νόρμα norm εσωτερικό inner product'],
  [['Complex impedance','Μιγαδική αντίσταση'],String.raw`Z = R + j\omega L = |Z|\,e^{j\varphi}`,'σύνθετη αντίσταση impedance μιγαδικός complex κυκλώματα circuits'],
  [['Phasor','Φάσορας'],String.raw`v(t) = V_m \cos(\omega t + \varphi) \;\leftrightarrow\; \tilde{V} = V_m \angle \varphi`,'φάσορας phasor ημιτονικό sinusoid κυκλώματα circuits'],
  [['Three-phase power','Τριφασική ισχύς'],String.raw`P = \sqrt{3}\, V_L I_L \cos\varphi`,'τριφασικό three phase ισχύς power ενέργεια'],
  [['Fourier transform','Μετασχηματισμός Fourier'],String.raw`X(f) = \int_{-\infty}^{\infty} x(t)\, e^{-j 2\pi f t}\,\mathrm{d}t`,'φουριε fourier σήματα signals φάσμα spectrum'],
  [['Laplace transform','Μετασχηματισμός Laplace'],String.raw`X(s) = \int_{0^-}^{\infty} x(t)\, e^{-st}\,\mathrm{d}t`,'λαπλας laplace σήματα signals έλεγχος control'],
  [['z-transform','Μετασχηματισμός z'],String.raw`X(z) = \sum_{n=-\infty}^{\infty} x[n]\, z^{-n}`,'z transform διακριτό discrete σήματα signals'],
  [['Convolution','Συνέλιξη'],String.raw`y(t) = (x * h)(t) = \int_{-\infty}^{\infty} x(\tau)\, h(t - \tau)\,\mathrm{d}\tau`,'συνέλιξη convolution σήματα signals συστήματα systems'],
  [['Transfer function','Συνάρτηση μεταφοράς'],String.raw`H(s) = \frac{Y(s)}{X(s)} = \frac{\omega_n^2}{s^2 + 2\zeta\omega_n s + \omega_n^2}`,'συνάρτηση μεταφοράς transfer function έλεγχος control'],
  [['Euler’s formula','Τύπος του Euler'],String.raw`e^{j\theta} = \cos\theta + j\sin\theta`,'euler όιλερ μιγαδικός complex εκθετικό exponential'],
  [['Taylor series','Σειρά Taylor'],String.raw`f(x) = \sum_{n=0}^{\infty} \frac{f^{(n)}(a)}{n!}\,(x - a)^n`,'σειρά series taylor ανάπτυγμα expansion'],
  [['Binomial coefficient','Διωνυμικός συντελεστής'],String.raw`\binom{n}{k} = \frac{n!}{k!\,(n - k)!}`,'συνδυασμοί combinations διωνυμικός binomial'],
  [['Bayes’ rule','Κανόνας του Bayes'],String.raw`P(A \mid B) = \frac{P(B \mid A)\,P(A)}{P(B)}`,'πιθανότητα probability bayes δεσμευμένη conditional'],
  [['Expectation and variance','Μέση τιμή και διασπορά'],String.raw`E[X] = \sum_{x} x\,p(x), \qquad \operatorname{Var}(X) = E[X^2] - E[X]^2`,'μέση τιμή expectation mean διασπορά variance πιθανότητες στατιστική statistics'],
  [['Normal distribution','Κανονική κατανομή'],String.raw`f(x) = \frac{1}{\sigma\sqrt{2\pi}}\, e^{-\frac{(x - \mu)^2}{2\sigma^2}}`,'κανονική κατανομή normal gaussian γκαουσιανή distribution'],
  [['Maxwell’s equations','Εξισώσεις Maxwell'],String.raw`\nabla \cdot \mathbf{D} = \rho_v, \qquad \nabla \times \mathbf{E} = -\frac{\partial \mathbf{B}}{\partial t}`,'maxwell μάξγουελ πεδία fields ηλεκτρομαγνητισμός electromagnetics'],
  [['Units','Μονάδες'],String.raw`R = 20\,\Omega, \qquad I = 5\,\mathrm{A}, \qquad P = 500\,\mathrm{W}`,'μονάδες units si'],
  [['Recurrence and complexity','Αναδρομή και πολυπλοκότητα'],String.raw`T(n) = 2\,T(n/2) + O(n) \;\Rightarrow\; T(n) = O(n \log n)`,'πολυπλοκότητα complexity αλγόριθμοι algorithms αναδρομή recurrence'],
  [['De Morgan','De Morgan'],String.raw`\overline{A \cdot B} = \overline{A} + \overline{B}`,'λογική logic boolean πύλες gates ψηφιακά digital'],
];
const DT_SYMBOLS={
  g_greek:[['α','\\alpha'],['β','\\beta'],['γ','\\gamma'],['δ','\\delta'],['ε','\\varepsilon'],['ζ','\\zeta'],['η','\\eta'],['θ','\\theta'],['λ','\\lambda'],['μ','\\mu'],['ξ','\\xi'],['π','\\pi'],
    ['ρ','\\rho'],['σ','\\sigma'],['τ','\\tau'],['φ','\\varphi'],['χ','\\chi'],['ψ','\\psi'],['ω','\\omega'],['Γ','\\Gamma'],['Δ','\\Delta'],['Θ','\\Theta'],['Λ','\\Lambda'],['Π','\\Pi'],['Σ','\\Sigma'],['Φ','\\Phi'],['Ψ','\\Psi'],['Ω','\\Omega']],
  g_ops:[['±','\\pm'],['×','\\times'],['·','\\cdot'],['÷','\\div'],['≤','\\le'],['≥','\\ge'],['≠','\\ne'],['≈','\\approx'],['≡','\\equiv'],['∝','\\propto'],['∞','\\infty'],['∂','\\partial'],['∇','\\nabla'],
    ['→','\\to'],['⇒','\\Rightarrow'],['⇔','\\Leftrightarrow'],['∈','\\in'],['⊂','\\subset'],['∪','\\cup'],['∩','\\cap'],['∀','\\forall'],['∃','\\exists'],['∠','\\angle'],['°','^{\\circ}']],
  // A structure's first {} gets the selected text of the code, or the cursor.
  g_struct:[['a/b','\\frac{}{}'],['xⁿ','^{}'],['xₙ','_{}'],['√','\\sqrt{}'],['∫','\\int_{}^{}'],['∑','\\sum_{}^{}'],['lim','\\lim_{}'],['( )','\\left(  \\right)'],['| |','\\left|  \\right|'],
    ['x̄','\\overline{}'],['x⃗','\\vec{}'],['x̂','\\hat{}'],['ẋ','\\dot{}'],['bold','\\mathbf{}'],['text','\\text{}'],['rm','\\mathrm{}']],
};
const dtNorm=(s)=>typeof navNorm==='function'?navNorm(s):String(s??'').normalize('NFD').replace(/\p{M}/gu,'').toLowerCase().replace(/[^\p{L}\p{N}]+/gu,' ').trim();
const dtSkel=(w)=>typeof navLatin==='function'?navLatin(w):w;
let dtIndex=null;
// The blocks whose words start with every word of the query (exact, else by skeleton, so
// "olokliroma", "ολοκληρωμα" and "ολοκλήρωμα" all find the integrals). Empty query: all.
function dtFind(q){
  if(!dtIndex)dtIndex=DT_BLOCKS.map(([name,tex,keys],k)=>{const words=[...new Set(dtNorm(name.join(' ')+' '+keys+' '+tex.replace(/\\[a-zA-Z]+/g,m=>' '+m.slice(1)+' ')).split(' ').filter(Boolean))];
    return {k,words,skel:words.map(dtSkel)};});
  const terms=dtNorm(q).split(' ').filter(Boolean).slice(0,8);
  // greeklish h may be η or χ: the query's skeleton variants of the Navigator (D106).
  const variants=(t)=>typeof navLatinVariants==='function'?navLatinVariants(t):[dtSkel(t)];
  if(!terms.length)return DT_BLOCKS.map((_,k)=>k);
  const scored=[];
  for(const b of dtIndex){let score=0,all=true;
    for(const t of terms){if(b.words.some(w=>w.startsWith(t))){score+=2;continue;}
      if(variants(t).some(s=>s.length>=2&&b.skel.some(w=>w.startsWith(s)))){score+=1;continue;}all=false;break;}
    if(all)scored.push([score,b.k]);}
  return scored.sort((a,b)=>b[0]-a[0]||a[1]-b[1]).map(x=>x[1]);
}

// ---------------------------------------------------------------- math regions in a source
const DT_MATH_ENVS=new Set(['equation','equation*','align','align*','gather','gather*','multline','multline*','flalign','flalign*','eqnarray','eqnarray*','displaymath','math']);
// Every math region of `text`, in order: {start, end, open, close, inner, kind: display |
// inline | env, env}. Markdown skips code fences and code spans; LaTeX skips % comments.
// A `$` that opens inline Markdown math is not followed by a space, and the one that
// closes it is not preceded by a space nor followed by a digit (prices stay text).
function dtMathRegions(text,format){
  const out=[],n=text.length,md=format==='markdown';let i=0,lineStart=true;
  const escaped=(k)=>{let b=0;for(let x=k-1;x>=0&&text[x]==='\\';x--)b++;return b%2===1;};
  // The next `close` from `from` that is not escaped (a `$` after an odd run of backslashes).
  const findClose=(close,from)=>{let j=from;for(;;){const k=text.indexOf(close,j);if(k<0)return -1;if(close[0]!=='\\'&&escaped(k)){j=k+1;continue;}return k;}};
  while(i<n){
    const c=text[i];
    if(md&&lineStart){
      const eol=text.indexOf('\n',i),m=/^ {0,3}(`{3,}|~{3,})/.exec(text.slice(i,eol<0?n:eol));
      if(m){const fence=new RegExp('^ {0,3}'+(m[1][0]==='`'?'`':'~')+'{'+m[1].length+',}[ \\t]*$');let j=eol;
        while(j>=0){const next=text.indexOf('\n',j+1),line=text.slice(j+1,next<0?n:next);j=next;if(fence.test(line))break;}
        i=j<0?n:j+1;lineStart=true;continue;}
    }
    lineStart=false;
    if(c==='\n'){lineStart=true;i++;continue;}
    if(md&&c==='`'){let k=i;while(text[k]==='`')k++;const run=text.slice(i,k),e=text.indexOf(run,k);i=e<0?k:e+run.length;continue;}
    if(!md&&c==='%'){const e=text.indexOf('\n',i);i=e<0?n:e;continue;}
    if(c==='\\'){
      const d=text[i+1];
      if(d==='['||d==='('){const close=d==='['?'\\]':'\\)',k=findClose(close,i+2);
        if(k>=0){out.push({start:i,end:k+2,open:'\\'+d,close,inner:text.slice(i+2,k),kind:d==='['?'display':'inline',env:''});i=k+2;continue;}}
      const m=/^\\begin\{([a-zA-Z]+\*?)\}/.exec(text.slice(i,i+40));
      if(m&&DT_MATH_ENVS.has(m[1])){const close='\\end{'+m[1]+'}',k=text.indexOf(close,i+m[0].length);
        if(k>=0){out.push({start:i,end:k+close.length,open:m[0],close,inner:text.slice(i+m[0].length,k),kind:'env',env:m[1]});i=k+close.length;continue;}}
      i+=2;continue;}
    if(c==='$'){
      if(text[i+1]==='$'){const k=findClose('$$',i+2);if(k>=0){out.push({start:i,end:k+2,open:'$$',close:'$$',inner:text.slice(i+2,k),kind:'display',env:''});i=k+2;continue;}i+=2;continue;}
      // Inline: the first unescaped `$` after it closes it (as the preview reads it).
      const k=findClose('$',i+1);
      const ok=k>i+1&&(!md||(!/\s/.test(text[i+1])&&!/\s/.test(text[k-1])&&!/[0-9]/.test(text[k+1]||'')&&!text.slice(i+1,k).includes('\n\n')));
      if(ok){out.push({start:i,end:k+1,open:'$',close:'$',inner:text.slice(i+1,k),kind:'inline',env:''});i=k+1;continue;}
      i++;continue;}
    i++;
  }
  return out;
}
// The math region around the cursor or selection [a, b] (b >= a), or null.
function dtMathAt(text,a,b=a,format='markdown'){
  if(text.length>2*1024*1024)return null;
  for(const r of dtMathRegions(text,format)){if(r.start>b)break;if(r.start<=a&&b<=r.end)return r;}
  return null;
}
const dtMode=(r)=>!r?'':r.kind==='inline'?'inline':r.kind==='display'?'display':r.env==='equation'?'numbered':'keep';
// The text to insert for `code` in a mode; `target` is the region being edited ("keep").
function dtWrap(code,mode,format,target=null){
  const tex=String(code).trim();
  if(mode==='plain')return {text:tex,block:false};
  if(mode==='inline')return {text:'$'+tex.replace(/\s*\n\s*/g,' ')+'$',block:false};
  if(mode==='numbered'&&format==='latex')return {text:'\\begin{equation}\n'+tex+'\n\\end{equation}',block:true};
  if(mode==='keep'&&target){const nl=/^[ \t]*\n/.test(target.inner);return {text:target.open+(nl?'\n'+tex+'\n':tex)+target.close,block:target.kind!=='inline'};}
  return {text:format==='latex'?'\\[\n'+tex+'\n\\]':'$$\n'+tex+'\n$$',block:true};
}
// Newlines around a block inserted at [a, b] of `text`: a block starts and ends its own
// line(s); Markdown tables also need a blank line before and after.
function dtPad(text,a,b,block,blank=false){
  if(!block)return {before:'',after:''};
  const left=text.slice(Math.max(0,a-2),a),right=text.slice(b,b+2),want=blank?2:1;
  const have=(s,fromEnd)=>{let k=0;const t=fromEnd?[...s].reverse().join(''):s;while(k<t.length&&t[k]==='\n')k++;return k;};
  const before=a===0?'':'\n'.repeat(Math.max(0,want-have(left,true)));
  const after=b>=text.length?'':'\n'.repeat(Math.max(0,want-have(right,false)));
  return {before,after};
}

// ---------------------------------------------------------------- tables
const dtTexEscape=(s)=>String(s).replace(/[\\{}$&#_%~^]/g,c=>({'\\':'\\textbackslash{}','{':'\\{','}':'\\}','$':'\\$','&':'\\&','#':'\\#','_':'\\_','%':'\\%','~':'\\textasciitilde{}','^':'\\textasciicircum{}'})[c]);
// A text cell of tabular: escaped, except $…$ math, which stays as typed.
const dtTexCell=(s)=>String(s).replace(/\r?\n/g,' ').trim().split(/(\$[^$]+\$)/).map((p,k)=>k%2?p:dtTexEscape(p)).join('');
function dtTexUnescape(s){
  return String(s).split(/(\$[^$]+\$)/).map((p,k)=>k%2?p:p.replace(/\\textbackslash\{\}/g,'\\').replace(/\\textasciitilde\{\}/g,'~').replace(/\\textasciicircum\{\}/g,'^').replace(/\\([{}$&#_%])/g,'$1')).join('');
}
function dtModel(cells,align,header=true){
  const cols=Math.max(1,...cells.map(r=>r.length));
  return {cells:cells.map(r=>Array.from({length:cols},(_,k)=>String(r[k]??''))),align:Array.from({length:cols},(_,k)=>['l','c','r'].includes(align?.[k])?align[k]:'l'),header};
}
function dtTableCode(m,format,lines='header'){
  const n=m.cells[0].length;
  if(format==='markdown'){
    const esc=(s)=>String(s).replace(/\r?\n/g,' ').trim().replace(/\|/g,'\\|');
    let rows=m.cells.map(r=>r.map(esc));if(!m.header)rows=[Array(n).fill(''),...rows];
    const w=Array.from({length:n},(_,k)=>Math.max(3,...rows.map(r=>[...r[k]].length)));
    const pad=(s,k)=>{const extra=w[k]-[...s].length,a=m.align[k];return a==='r'?' '.repeat(extra)+s:a==='c'?' '.repeat(extra>>1)+s+' '.repeat(extra-(extra>>1)):s+' '.repeat(extra);};
    const line=(r)=>'| '+r.map(pad).join(' | ')+' |';
    const sep='| '+w.map((x,k)=>m.align[k]==='c'?':'+'-'.repeat(x-2)+':':m.align[k]==='r'?'-'.repeat(x-1)+':':'-'.repeat(x)).join(' | ')+' |';
    return [line(rows[0]),sep,...rows.slice(1).map(line)].join('\n');
  }
  const math=format!=='tabular',cell=(s)=>math?String(s).replace(/\r?\n/g,' ').trim():dtTexCell(s);
  const rows=m.cells.map(r=>r.map(cell).join(' & '));
  if(format==='tabular'){
    const grid=lines==='grid',rule=lines!=='none';
    const spec=grid?'|'+m.align.join('|')+'|':m.align.join('');
    const body=[];if(rule)body.push('  \\hline');
    rows.forEach((r,k)=>{const last=k===rows.length-1;body.push('  '+r+(last&&!rule?'':' \\\\'));if(grid||(rule&&(last||(k===0&&m.header))))body.push('  \\hline');});
    return ['\\begin{tabular}{'+spec+'}',...body,'\\end{tabular}'].join('\n');
  }
  const head=format==='array'?'\\begin{array}{'+m.align.join('')+'}':'\\begin{'+format+'}';
  return [head,...rows.map((r,k)=>'  '+r+(k<rows.length-1?' \\\\':'')),'\\end{'+(format==='array'?'array':format)+'}'].join('\n');
}
// Cells of a Markdown table row, by the same rules as the preview (web/markdown.js).
function dtMdCells(l){let s=l.trim();if(s.startsWith('|'))s=s.slice(1);if(s.endsWith('|')&&!s.endsWith('\\|'))s=s.slice(0,-1);
  const parts=[];let cur='',code=false;for(let k=0;k<s.length;k++){const c=s[k];if(c==='\\'&&s[k+1]==='|'){cur+='|';k++;continue;}if(c==='`')code=!code;if(c==='|'&&!code){parts.push(cur.trim());cur='';continue;}cur+=c;}
  parts.push(cur.trim());return parts;}
const DT_MD_SEP=/^ {0,3}\|?[ \t]*:?-+:?[ \t]*(\|[ \t]*:?-+:?[ \t]*)*\|?[ \t]*$/;
const DT_TABLE_ENVS=['tabular','tabular*','array','bmatrix','pmatrix'];
// The table around the cursor: {start, end, model, format, simplified} or null.
function dtTableAt(text,pos,format){
  if(text.length>2*1024*1024)return null;
  if(format==='markdown'){
    const lines=[];let off=0;for(const l of text.split('\n')){lines.push([off,l]);off+=l.length+1;}
    let i=lines.findIndex(([o,l])=>pos>=o&&pos<=o+l.length);if(i<0)return null;
    const isRow=(l)=>l.includes('|')&&l.trim()!=='';
    if(!isRow(lines[i][1]))return null;
    let a=i,b=i;while(a>0&&isRow(lines[a-1][1]))a--;while(b+1<lines.length&&isRow(lines[b+1][1]))b++;
    // The table starts at the row before the delimiter row.
    let h=-1;for(let k=a;k<b;k++)if(DT_MD_SEP.test(lines[k+1][1])&&lines[k+1][1].includes('-')){h=k;break;}
    if(h<0||i<h)return null;
    const head=dtMdCells(lines[h][1]),align=dtMdCells(lines[h+1][1]).map(c=>c.startsWith(':')&&c.endsWith(':')?'c':c.endsWith(':')?'r':'l');
    let end=h+1;const rows=[head];for(let k=h+2;k<=b;k++){if(DT_MD_SEP.test(lines[k][1]))break;rows.push(dtMdCells(lines[k][1]).slice(0,Math.max(head.length,1)));end=k;}
    if(i>end)return null;
    const empty=head.every(c=>!c);const cells=empty?rows.slice(1):rows;
    if(!cells.length||cells.length>DT_LIMIT.rows||head.length>DT_LIMIT.cols)return null;
    return {start:lines[h][0],end:lines[end][0]+lines[end][1].length,model:dtModel(cells,align,!empty),format:'markdown',lines:'header',simplified:false};
  }
  let best=null;
  for(const env of DT_TABLE_ENVS){
    const open='\\begin{'+env+'}',close='\\end{'+env+'}';let from=0;
    while(true){const s=text.indexOf(open,from);if(s<0||s>pos)break;const e=text.indexOf(close,s+open.length);if(e<0)break;
      if(pos<=e+close.length&&(!best||s>best.s))best={s,e:e+close.length,env,bodyFrom:s+open.length,bodyTo:e};from=s+open.length;}
  }
  if(!best)return null;
  let k=best.bodyFrom,spec='',simplified=false;
  if(best.env==='tabular*'){simplified=true;const w=dtBraced(text,k);if(w)k=w.end;}
  if(['tabular','tabular*','array'].includes(best.env)){const sp=dtBraced(text,k);if(!sp)return null;spec=sp.inner;k=sp.end;}
  const align=[];for(let j=0;j<spec.length;j++){const c=spec[j];if('lcr'.includes(c))align.push(c);else if('pmbX'.includes(c)){align.push('l');simplified=true;const w=dtBraced(spec,j+1);if(w)j=w.end-1;}else if(c==='@'||c==='>'||c==='<'||c==='!'){simplified=true;const w=dtBraced(spec,j+1);if(w)j=w.end-1;}else if(c!=='|'&&c!==' ')simplified=true;}
  const body=text.slice(k,best.bodyTo);
  if(/\\(multicolumn|multirow|cline|cellcolor|rowcolor)\b/.test(body))simplified=true;
  // Split into rows at \\ and into cells at & (outside braces, not escaped).
  const rows=[];let cur=[''],depth=0,headerRule=false,rowIndex=0;
  const strip=(s)=>s.replace(/\\(hline|toprule|midrule|bottomrule)\b/g,'').trim();
  for(let j=0;j<body.length;j++){
    const c=body[j];
    if(c==='\\'&&body[j+1]==='\\'&&depth===0){rows.push(cur);cur=[''];rowIndex++;j++;const opt=/^\s*\[[^\]]*\]/.exec(body.slice(j+1,j+40));if(opt)j+=opt[0].length;
      if(rowIndex===1&&/^\s*\\(hline|midrule)/.test(body.slice(j+1)))headerRule=true;continue;}
    if(c==='\\'){cur[cur.length-1]+=c+(body[j+1]||'');j++;continue;}
    if(c==='{')depth++;else if(c==='}')depth=Math.max(0,depth-1);
    if(c==='&'&&depth===0){cur.push('');continue;}
    cur[cur.length-1]+=c;
  }
  if(cur.some(x=>strip(x)))rows.push(cur);
  const isTab=best.env.startsWith('tabular');
  const cells=rows.map(r=>r.map(x=>{const v=strip(x);return isTab?dtTexUnescape(v):v;})).filter(r=>r.some(x=>x!==''));
  if(!cells.length||cells.length>DT_LIMIT.rows||Math.max(...cells.map(r=>r.length))>DT_LIMIT.cols)return null;
  const kind=isTab?'tabular':best.env;
  const lines=!isTab?'none':/\|/.test(spec)?'grid':/\\hline|\\toprule/.test(body)?'header':'none';
  return {start:best.s,end:best.e,model:dtModel(cells,align,isTab&&headerRule),format:kind,lines,simplified};
}
// {inner, end} of the {…} group starting at text[k] (after spaces), or null.
function dtBraced(text,k){while(text[k]===' '||text[k]==='\n')k++;if(text[k]!=='{')return null;let d=0;for(let j=k;j<text.length;j++){if(text[j]==='\\'){j++;continue;}if(text[j]==='{')d++;else if(text[j]==='}'&&--d===0)return {inner:text.slice(k+1,j),end:j+1};}return null;}
// Rows of cells from pasted spreadsheet text: tab-separated (Excel, LibreOffice, Google
// Sheets), else comma or semicolon separated; quoted fields may hold the separator,
// newlines and "" for a quote.
function dtGrid(text){
  text=String(text).slice(0,DT_LIMIT.paste).replace(/\r\n?/g,'\n').replace(/\n+$/,'');
  if(!text)return [];
  const first=text.split('\n')[0],sep=first.includes('\t')?'\t':(first.split(';').length>first.split(',').length?';':first.includes(',')?',':'\t');
  const rows=[];let row=[],cur='',q=false;
  for(let i=0;i<text.length;i++){const c=text[i];
    if(q){if(c==='"'){if(text[i+1]==='"'){cur+='"';i++;}else q=false;}else cur+=c;continue;}
    if(c==='"'&&cur==='')q=true;else if(c===sep){row.push(cur);cur='';}else if(c==='\n'){row.push(cur);rows.push(row);row=[];cur='';}else cur+=c;}
  row.push(cur);rows.push(row);
  return rows.map(r=>r.map(x=>x.trim()));
}
// The table as Markdown for the preview of a tabular (KaTeX cannot draw tabular).
function dtPreviewMarkdown(m){const mm={...m,cells:m.cells.map(r=>r.map(x=>x===''?' ':x))};return dtTableCode(mm,'markdown');}

// ---------------------------------------------------------------- cover page
const DT_COVER_FIELDS=['style','brand','title','subtitle','author','reviewer_a','reviewer_b','date','tagline','accent'];
const DT_ACCENT={plain:'#1f4e79',team:'#7446a7'};
function dtCoverDefaults(meta){
  const course=meta?.course_id&&typeof docsCourseTitle==='function'?docsCourseTitle(meta.course_id):'';
  const exam=meta?.course_id&&typeof docsExamOptions==='function'?docsExamOptions(meta.course_id).find(e=>e.year===meta.year&&e.period===meta.period)?.label:'';
  let date='';try{date=new Date().toLocaleDateString(lang==='el'?'el-GR':'en-GB',{month:'long',year:'numeric'});}catch{}
  return {style:'plain',brand:dtw('brandDefault'),title:course||meta?.title||'',subtitle:exam||[meta?.period,meta?.year].filter(Boolean).join(' '),
    author:'',reviewer_a:'',reviewer_b:'',date,tagline:dtw('taglineDefault'),accent:DT_ACCENT.plain};
}
const dtCoverSame=(a,b)=>!!a===!!b&&(!a||DT_COVER_FIELDS.every(k=>a[k]===b[k]));
const dtClean=(s)=>String(s??'').replace(/[\u0000-\u001f\u007f]+/g,' ').replace(/\s+/g,' ').trim().slice(0,200);
// The first sheet of the Markdown preview and of its print (text nodes only).
function dtCoverSheet(doc,c){
  const el=(tag,text,cls)=>{const e=doc.createElement(tag);if(cls)e.className=cls;if(text!==undefined)e.textContent=text;return e;};
  const sheet=el('section','','dt-cover dt-cover-'+c.style);sheet.dataset.dtCover=c.style;
  if(/^#[0-9a-f]{6}$/.test(c.accent))sheet.style.setProperty('--dt-accent',c.accent); // CSSOM, allowed by style-src 'self'
  if(c.style==='team'){
    if(c.brand)sheet.append(el('div',c.brand,'dt-cover-brand'));
    sheet.append(el('div',c.title,'dt-cover-title'));if(c.subtitle)sheet.append(el('div',c.subtitle,'dt-cover-sub'));
    const dl=el('dl','','dt-cover-people');
    for(const [k,label] of [['author','solver'],['reviewer_a','reviewerA'],['reviewer_b','reviewerB']]){dl.append(el('dt',dtw(label)),el('dd',c[k]||dtw('nobody')));}
    sheet.append(dl);if(c.tagline)sheet.append(el('div',c.tagline,'dt-cover-tag'));
  }else{
    sheet.append(el('div',c.title,'dt-cover-title'),el('div','','dt-cover-rule'));
    if(c.subtitle)sheet.append(el('div',c.subtitle,'dt-cover-sub'));
    const foot=el('div','','dt-cover-foot');if(c.author)foot.append(el('div',c.author,'dt-cover-author'));if(c.date)foot.append(el('div',c.date,'dt-cover-date'));sheet.append(foot);
  }
  return sheet;
}
const DT_COVER_BEGIN='% desmou:cover begin',DT_COVER_END='% desmou:cover end',DT_XCOLOR='\\usepackage{xcolor} % desmou:cover';
function dtCoverTex(c,labels){
  const t=dtTexEscape,hex=(c.accent||'#000000').slice(1).toUpperCase(),L=[DT_COVER_BEGIN+' (DesMou: Cover page; edit it there or here)','\\begin{titlepage}','  \\centering'];
  if(c.style==='team'){
    L.push('  \\vspace*{2.4cm}');
    if(c.brand)L.push('  {\\Large\\bfseries\\color[HTML]{'+hex+'} '+t(c.brand)+'\\par}','  \\vspace{1.4cm}');
    L.push('  {\\Huge\\bfseries '+t(c.title)+'\\par}');
    if(c.subtitle)L.push('  \\vspace{0.7cm}','  {\\Large '+t(c.subtitle)+'\\par}');
    L.push('  \\vspace{2cm}','  \\begin{tabular}{@{}rl@{}}');
    for(const [k,label] of [['author','solver'],['reviewer_a','reviewerA'],['reviewer_b','reviewerB']])L.push('    \\textbf{'+t(labels[label])+':} & '+t(c[k]||labels.nobody)+' \\\\');
    L.push('  \\end{tabular}','  \\vfill');
    if(c.tagline)L.push('  {\\normalsize\\itshape '+t(c.tagline)+'\\par}','  \\vspace{1cm}');
  }else{
    L.push('  \\vspace*{3cm}','  {\\Huge\\bfseries\\color[HTML]{'+hex+'} '+t(c.title)+'\\par}','  \\vspace{0.6cm}','  {\\color[HTML]{'+hex+'}\\rule{0.5\\textwidth}{0.8pt}\\par}');
    if(c.subtitle)L.push('  \\vspace{0.8cm}','  {\\Large '+t(c.subtitle)+'\\par}');
    L.push('  \\vfill');if(c.author)L.push('  {\\Large '+t(c.author)+'\\par}');if(c.date)L.push('  \\vspace{0.4cm}','  {\\large '+t(c.date)+'\\par}');
    L.push('  \\vspace{1.5cm}');
  }
  L.push('\\end{titlepage}',DT_COVER_END);
  return L.join('\n');
}
// The main .tex text with the cover block put in (or replaced, or removed for c = null):
// {text} or {error: 'nodoc'}. xcolor is loaded just before \begin{document} when the
// preamble does not load it already; both lines carry the desmou:cover marker. A block written
// before D378 or D330 carries an earlier name in its marker (character codes here): it is found and
// replaced the same way.
const DT_COVER_MARK='(?:desmou|'+String.fromCharCode(107,121,107,108,111,109,97)+'|'+String.fromCharCode(109,97,114,118,108)+'):cover';
function dtCoverApply(text,c,labels){
  const block=new RegExp('^% '+DT_COVER_MARK+' begin[^\\n]*\\n[\\s\\S]*?^% '+DT_COVER_MARK+' end[^\\n]*\\n?','m');
  const xline=new RegExp('^\\\\usepackage\\{xcolor\\} % '+DT_COVER_MARK+'[^\\n]*\\n?','m');
  if(!c){const out=text.replace(block,'').replace(xline,'');return {text:out};}
  text=text.replace(xline,'');  // put back below when still needed, so it carries the current marker
  const tex=dtCoverTex(c,labels)+'\n';
  let out;
  if(block.test(text))out=text.replace(block,()=>tex);
  else{const m=/^[^%\n]*\\begin\{document\}[^\n]*\n?/m.exec(text);if(!m)return {error:'nodoc'};
    const at=m.index+m[0].length;out=text.slice(0,at)+(m[0].endsWith('\n')?'':'\n')+tex+text.slice(at);}
  const pre=out.slice(0,/^[^%\n]*\\begin\{document\}/m.exec(out)?.index??0);
  if(!/\\(usepackage|RequirePackage)(\[[^\]]*\])?\{[^}]*\bxcolor\b/.test(pre.replace(/(^|[^\\])%[^\n]*/g,'$1'))){
    const m=/^[^%\n]*\\begin\{document\}/m.exec(out);out=out.slice(0,m.index)+DT_XCOLOR+'\n'+out.slice(m.index);}
  return {text:out};
}

// ---------------------------------------------------------------- editing the source
// Replaces [a, b] of the editor's text through the textarea (one undo step), then marks the
// document dirty (autosave). Returns the new [start, end] of `text`.
function dtPut(st,a,b,text){
  const ta=st.ui?.ta;if(!ta)return null;
  ta.focus();ta.setSelectionRange(a,b);docsInsert(st,text);
  st.sel=[a+text.length,a+text.length];
  return [a,a+text.length];
}
// The whole text replaced by `next`, as one edit of the part that differs.
function dtPutAll(st,next){
  const ta=st.ui?.ta;if(!ta)return;const cur=ta.value;if(cur===next)return;
  let p=0;while(p<cur.length&&p<next.length&&cur[p]===next[p])p++;
  let s=0;while(s<cur.length-p&&s<next.length-p&&cur[cur.length-1-s]===next[next.length-1-s])s++;
  dtPut(st,p,cur.length-s,next.slice(p,next.length-s));
}
// Puts `text` (a block or not) at the target region, if it is unchanged, else at the
// selection; returns {start, end, moved} of what was put.
function dtPlace(st,target,text,block,blank=false){
  const ta=st.ui?.ta;if(!ta)return null;
  let a=ta.selectionStart,b=ta.selectionEnd,moved=false;
  if(target){if(ta.value.slice(target.start,target.end)===target.orig){a=target.start;b=target.end;}else moved=true;}
  const pad=dtPad(ta.value,a,b,block,blank),r=dtPut(st,a,b,pad.before+text+pad.after);
  return r&&{start:a+pad.before.length,end:a+pad.before.length+text.length,moved};
}

// ---------------------------------------------------------------- UI
function dtState(st){
  if(!st.dt){const md=st.meta?.format!=='latex',eg=lang==='el';
    st.dt={open:null,eq:{code:String.raw`\frac{a}{b}`,mode:'display',q:'',target:null,note:'',status:'',all:false},
      tb:{model:dtModel(eg?[['Μέγεθος','Σύμβολο','Τιμή'],['Τάση','$V$','100 V'],['Ρεύμα','$I$','5 A']]:[['Quantity','Symbol','Value'],['Voltage','$V$','100 V'],['Current','$I$','5 A']],['l','c','r']),
        format:md?'markdown':'tabular',lines:'header',caption:'',target:null,note:'',status:'',paste:''},
      cv:{form:null,status:'',busy:false}};}
  return st.dt;
}
// Toolbar buttons of an editor view: the three tools (no cover for the thesis template).
function dtToolButtons(st){
  const d=dtState(st),out=[];
  for(const kind of ['eq','table','cover']){
    if(kind==='cover'&&st.meta?.template==='thesis')continue;
    const b=button(dtw(kind),()=>dtToggle(st,kind));b.dataset.dtOpen=kind;b.setAttribute('aria-pressed',String(d.open===kind));out.push(b);}
  return out;
}
// D386: «Εικόνα → εξίσωση» sends a reading here (web/imgtex.js): the builder of this solution opens with it in its code box, as a new equation.
function dtBuilderTake(st,latex){
  if(!st?.meta||typeof latex!=='string'||!latex.trim())return false;
  const d=dtState(st);d.eq.code=latex.trim().slice(0,DT_LIMIT.code);d.eq.target=null;d.eq.note='';d.eq.status=dtw('fromImage');
  if(d.eq.mode==='keep')d.eq.mode='display';
  if(d.open!=='eq')d.open='eq';
  dtRefresh(st);return true;
}
function dtToggle(st,kind){
  const d=dtState(st);
  if(d.open===kind){d.open=null;}
  else{d.open=kind;const ta=st.ui?.ta;
    if(ta){const a=ta.selectionStart,b=ta.selectionEnd,fmt=st.meta.format;
      if(kind==='eq'){const r=dtMathAt(ta.value,a,b,fmt);
        if(r){d.eq.target={start:r.start,end:r.end,orig:ta.value.slice(r.start,r.end),open:r.open,close:r.close,inner:r.inner,kind:r.kind};d.eq.code=r.inner.trim();d.eq.mode='keep';d.eq.note=dtw('editing',(r.open+'…'+r.close));}
        else if(b>a&&b-a<=DT_LIMIT.code){d.eq.target={start:a,end:b,orig:ta.value.slice(a,b),open:'',close:'',inner:'',kind:'selection'};d.eq.code=ta.value.slice(a,b);d.eq.mode='display';d.eq.note=dtw('editingSel');}
        else{d.eq.target=null;d.eq.note='';if(d.eq.mode==='keep')d.eq.mode='display';}}
      if(kind==='table'){const r=dtTableAt(ta.value,a,fmt);
        if(r){d.tb.target={start:r.start,end:r.end,orig:ta.value.slice(r.start,r.end),wrapped:false};d.tb.model=r.model;d.tb.format=r.format;d.tb.lines=r.lines;d.tb.caption='';
          d.tb.note=dtw('tableEditing')+(r.simplified?' '+dtw('simplified'):'');}
        else{d.tb.target=null;d.tb.note='';if(fmt==='markdown'&&d.tb.format==='tabular')d.tb.format='markdown';if(fmt==='latex'&&d.tb.format==='markdown')d.tb.format='tabular';}}}
    if(kind==='cover')d.cv.form=null;}
  dtRefresh(st);
  requestAnimationFrame(()=>{const first=st.panel?.querySelector('.dt-panel [data-dt-focus]');if(first&&d.open)first.focus({preventScroll:true});});
}
// Redraws the tools of an editor view (toolbar state and the open panel) without touching
// its textarea, so the browser's undo history of the source stays (Ctrl+Z after an insert).
// Removing the old panel blurs a focused field, whose `change` may ask for another redraw:
// that one runs right after this one instead of inside it.
let dtRefreshing=false;
function dtRefresh(st){
  if(dtRefreshing){queueMicrotask(()=>dtRefresh(st));return;}
  dtRefreshing=true;
  try{dtRefreshNow(st);}finally{dtRefreshing=false;}
}
function dtRefreshNow(st){
  const panel=st.panel;
  if(!panel?.isConnected||!st.ui?.ta?.isConnected){if(panel)docsEditorBuild(panel,st);return;}
  const d=dtState(st);
  for(const b of panel.querySelectorAll(':scope > .docs-toolbar [data-dt-open]'))b.setAttribute('aria-pressed',String(d.open===b.dataset.dtOpen));
  const old=panel.querySelector(':scope > .dt-panel'),fresh=dtPanel(st);
  if(old&&fresh)old.replaceWith(fresh);else if(old)old.remove();else if(fresh)panel.querySelector(':scope > .docs-toolbar')?.after(fresh);
}
// The open tool's panel of an editor view (or null).
function dtPanel(st){
  const d=dtState(st);if(!d.open||!st.meta)return null;
  const box=node('section');box.className='dt-panel';box.dataset.dtPanel=d.open;
  const head=node('div');head.className='dt-head';
  const title=node('h3',dtw(d.open==='eq'?'eqTitle':d.open==='table'?'tbTitle':'cvTitle'));
  const x=button('✕',()=>dtToggle(st,d.open));x.setAttribute('aria-label',dtw('close'));x.title=dtw('close');x.className='dt-x';
  head.append(title,x);box.append(head);
  box.addEventListener('keydown',e=>{if(e.key==='Escape'&&!e.defaultPrevented){e.preventDefault();e.stopPropagation();const k=d.open;dtToggle(st,k);st.ui?.ta?.focus();}});
  if(d.open==='eq')dtEquationPanel(st,box);else if(d.open==='table')dtTablePanel(st,box);else dtCoverPanel(st,box);
  return box;
}
const dtLabel=(text,control,cls)=>{const l=node('label');if(cls)l.className=cls;l.append(node('span',text),control);return l;};
function dtCopy(text,status,say){navigator.clipboard?.writeText(text).then(()=>say(dtw('copied')),()=>say(dtw('copyFailed')))??say(dtw('copyFailed'));}

function dtEquationPanel(st,box){
  const d=st.dt.eq,fmt=st.meta.format;
  // Search and blocks
  const search=node('input');search.type='search';search.placeholder=dtw('eqSearchPh');search.value=d.q;search.dataset.dtFocus='1';search.dataset.dtEqSearch='1';
  const chips=node('div');chips.className='dt-chips';chips.setAttribute('role','list');
  const drawChips=()=>{chips.replaceChildren();const found=dtFind(d.q),shown=d.all?found:found.slice(0,14);
    if(!found.length)chips.append(node('span',dtw('noMatch')));
    for(const k of shown){const [name,tex]=DT_BLOCKS[k],b=button(name[lang==='el'?1:0],()=>{d.code=tex;code.value=tex;update();code.focus();});
      b.title=tex;b.dataset.dtBlock=String(k);b.setAttribute('role','listitem');chips.append(b);}
    if(found.length>shown.length){const m=button(dtw('more',found.length-shown.length),()=>{d.all=true;drawChips();});m.className='dt-more';chips.append(m);}};
  search.addEventListener('input',()=>{d.q=search.value;d.all=false;drawChips();});
  search.addEventListener('keydown',e=>{if(e.key==='Enter'){e.preventDefault();chips.querySelector('[data-dt-block]')?.click();}});
  box.append(dtLabel(dtw('eqSearch'),search,'dt-search'),chips);
  {const hint=node('p',dtw('imgDrop'));hint.className='dt-foot';hint.dataset.dtImgDrop='1';box.append(hint);} // D386
  // Symbols and structures
  const sym=node('details');sym.className='dt-symbols';sym.append(node('summary',dtw('symbols')));
  for(const [group,items] of Object.entries(DT_SYMBOLS)){const row=node('div');row.className='dt-symrow';row.append(node('span',dtw(group)));
    for(const [label,tex] of items){const b=button(label,()=>dtSymbol(code,tex,update));b.title=tex;b.className='dt-sym';row.append(b);}sym.append(row);}
  box.append(sym);
  // Code and preview
  const grid=node('div');grid.className='dt-grid2';
  const code=node('textarea');code.className='dt-code';code.spellcheck=false;code.rows=4;code.value=d.code;code.maxLength=DT_LIMIT.code;code.dataset.dtEqCode='1';
  code.setAttribute('aria-label',dtw('eqCode'));
  const preview=node('div');preview.className='dt-preview md-preview';preview.setAttribute('aria-label',dtw('eqPreview'));preview.dataset.dtEqPreview='1';
  const pstatus=node('p');pstatus.className='dt-status';pstatus.setAttribute('role','status');
  const left=node('div');left.append(dtLabel(dtw('eqCode'),code,'dt-stack'));
  const right=node('div');right.append(node('span',dtw('eqPreview'),),preview,pstatus);right.className='dt-stack';
  grid.append(left,right);box.append(grid);
  let timer=0,seq=0;
  const update=()=>{d.code=code.value;clearTimeout(timer);timer=setTimeout(async()=>{const my=++seq;const tex=d.code.trim();
      if(!tex){preview.replaceChildren();pstatus.textContent='';return;}
      const r=await mdMathOne(preview,tex,true);if(my!==seq)return;
      preview.dataset.katex=String(r.katex);preview.dataset.failed=String(r.failed);
      pstatus.textContent=!r.katex?dtw('noKatex'):r.failed?dtw('previewErr'):fmt==='latex'?dtw('katexNote'):'';},120);};
  code.addEventListener('input',update);
  code.addEventListener('keydown',e=>{if((e.ctrlKey||e.metaKey)&&e.key==='Enter'){e.preventDefault();put();}});
  // T007 slice 8 (D144): an answer pasted from ChatGPT loses its ``` fence and $ / \[ delimiters.
  code.addEventListener('paste',e=>{const text=e.clipboardData?.getData('text/plain');if(!text)return;const clean=dtCleanPasted(text);if(clean===text)return;
    e.preventDefault();code.setRangeText(clean,code.selectionStart,code.selectionEnd,'end');update();say(dtw('imgCleaned'));});
  // Mode and actions
  const modes=fmt==='latex'?['display','numbered','inline','plain']:['display','inline','plain'];
  const opts=[...(d.target&&d.target.kind!=='selection'?[['keep',dtw('m_keep',d.target.open+'…'+d.target.close)]]:[]),...modes.map(m=>[m,dtw('m_'+m)])];
  if(!opts.some(o=>o[0]===d.mode))d.mode=opts[0][0];
  const mode=select(opts,d.mode,v=>{d.mode=v;});mode.dataset.dtEqMode='1';
  const status=node('p');status.className='dt-status';status.setAttribute('role','status');status.textContent=d.status||d.note;
  const say=(s)=>{d.status=s;status.textContent=s;};
  const put=()=>{
    if(d.code.length>DT_LIMIT.code){say(dtw('tooLong',DT_LIMIT.code));return;}
    const t=d.target,w=dtWrap(d.code,d.mode,fmt,d.mode==='keep'?t:null),r=dtPlace(st,t,w.text,w.block);if(!r)return;
    const ta=st.ui.ta;
    // The builder stays on what it put, so "Replace" updates it again.
    const reg=d.mode==='plain'?null:dtMathAt(ta.value,r.start+1,r.start+1,fmt);
    d.target=reg&&reg.start===r.start?{start:reg.start,end:reg.end,orig:ta.value.slice(reg.start,reg.end),open:reg.open,close:reg.close,inner:reg.inner,kind:reg.kind}
      :{start:r.start,end:r.end,orig:w.text,open:'',close:'',inner:'',kind:'selection'};
    if(d.target.kind!=='selection')d.mode='keep';
    d.note=dtw('editing',d.target.open+'…'+d.target.close);d.status=r.moved?dtw('moved'):dtw('inserted');
    dtRefresh(st);if(st.meta.format==='markdown'&&st.preview)docsPreview(st);
  };
  const ins=button(d.target?dtw('replace'):dtw('insert'),put);ins.className='primary';ins.dataset.dtEqInsert='1';
  const cp=button(dtw('copy'),()=>dtCopy(dtWrap(d.code,d.mode,fmt,d.target).text,status,say));
  const row=node('div');row.className='dt-row';row.append(dtLabel(dtw('mode'),mode,'dt-inline'),ins,cp);
  box.append(row,status,node('p',dtw('shortcut'),));box.lastChild.className='dt-foot';
  box.append(dtFromImage(say));
  // D386 (USER D262, D264 S1): a picture pasted or dropped on the builder is read by the local model into the code box; without the model, the
  // box «Εικόνα → εξίσωση» opens with the picture (its install button and the ChatGPT route are there). The shared piece is web/imgtex.js.
  const takeImage=async(files)=>{
    if(!files.length||typeof imgtexRecognize!=='function')return;
    let ready=false;try{ready=imgtexReady(await imgtexModel());}catch{}
    if(!ready){say(dtw('imgToBox'));imgtexOpenWith(files);return;}
    say(dtw('imgReading'));
    try{const image=await imgtexDecode(files[0]);try{const r=await imgtexRecognize(image,null,box.ownerDocument);d.code=r.latex||'';code.value=d.code;d.target=null;update();say(dtw('fromImage'));}finally{image.close?.();}}
    catch(e){say(dtw(e?.status===429?'imgBusy':'imgReadFailed'));}
  };
  box.addEventListener('paste',e=>{const r=imgtexFiles(e.clipboardData);if(!r.files.length)return;e.preventDefault();takeImage(r.files);});
  box.addEventListener('dragover',e=>{if(!imgtexHasFiles(e))return;e.preventDefault();e.stopPropagation();e.dataTransfer.dropEffect='copy';});
  box.addEventListener('drop',e=>{if(!imgtexHasFiles(e))return;e.preventDefault();e.stopPropagation();const r=imgtexFiles(e.dataTransfer);if(r.files.length)takeImage(r.files);else say(itw('notImage'));});
  drawChips();update();
}
// T007 slice 8 (D144, USER D135 (4) "image → LaTeX after a measurement"): a local recognition
// engine was measured for size only (OPT-042: about 180 MB of models plus the runtime; its
// accuracy is not measured yet), so the dependency-free route is offered: the person gives the
// picture to ChatGPT with fixed instructions and pastes the answer into the builder, whose
// preview shows at once whether it reads right. DesMou sends nothing (as the D124 handoff).
function dtFromImage(say){
  const box=node('details');box.className='dt-symbols dt-image';box.dataset.dtImage='1';box.append(node('summary',dtw('imgH')));
  const copy=button(dtw('imgCopy'),async()=>{try{await navigator.clipboard.writeText(dtw('imgPrompt'));say(dtw('copied'));}catch{say(dtw('copyFailed'));}});copy.dataset.dtImageCopy='1';
  const chat=button(dtw('imgChat'),async()=>{try{await api('/api/open-guide',{key:'chatgpt'});}catch{say(dtw('imgFailed'));}});chat.dataset.dtImageChat='1';
  const row=node('div');row.className='dt-row';row.append(copy,chat);
  const note=node('p',dtw('imgPrivacy'));note.className='dt-foot';
  box.append(node('p',dtw('img1')),node('p',dtw('img2')),row,node('p',dtw('img3')),note);
  return box;
}
// The LaTeX of an answer as people paste it: a ```latex fence, $$ … $$, \[ … \], \( … \) or
// $ … $ around it removed (once, outermost), surrounding blank lines trimmed.
function dtCleanPasted(text){
  let t=String(text).replace(/\r\n?/g,'\n');
  const fence=/^\s*```[A-Za-z]*[ \t]*\n([\s\S]*?)\n?```\s*$/.exec(t);if(fence)t=fence[1];
  const trimmed=t.trim();
  for(const [a,b] of [['$$','$$'],['\\[','\\]'],['\\(','\\)'],['$','$']])
    if(trimmed.length>a.length+b.length&&trimmed.startsWith(a)&&trimmed.endsWith(b)){const inner=trimmed.slice(a.length,trimmed.length-b.length);if(a!=='$'||!inner.includes('$'))return inner.trim();}
  return fence?trimmed:text;
}
// Inserts a symbol or structure at the cursor of the builder's code; the selection goes
// into the first {} of a structure (or the cursor does).
function dtSymbol(code,tex,update){
  const a=code.selectionStart,b=code.selectionEnd,sel=code.value.slice(a,b);
  let text=tex,caret;const k=tex.indexOf('{}');
  if(k>=0){text=tex.slice(0,k+1)+sel+tex.slice(k+1);caret=a+k+1+sel.length;}
  else{const sp=tex.indexOf('  ');if(sp>=0){text=tex.slice(0,sp+1)+sel+tex.slice(sp+1);caret=a+sp+1+sel.length;}else{text=tex+(/[a-zA-Z]$/.test(tex)?' ':'');caret=a+text.length;}}
  code.focus();code.setRangeText(text,a,b,'end');code.setSelectionRange(caret,caret);update();
}

function dtTablePanel(st,box){
  const d=st.dt.tb,fmt=st.meta.format,m=d.model;
  const formats=fmt==='latex'?['tabular','array','bmatrix','pmatrix']:['markdown','array','bmatrix','pmatrix'];
  if(!formats.includes(d.format))d.format=formats[0];
  const num=(value,max,change)=>{const i=node('input');i.type='number';i.min='1';i.max=String(max);i.value=String(value);i.className='dt-num';
    i.addEventListener('change',()=>{const v=Math.max(1,Math.min(max,parseInt(i.value,10)||1));i.value=String(v);change(v);});return i;};
  const rows=num(m.cells.length,DT_LIMIT.rows,v=>{dtResize(m,v,m.cells[0].length);redraw();});rows.dataset.dtRows='1';rows.dataset.dtFocus='1';
  const cols=num(m.cells[0].length,DT_LIMIT.cols,v=>{dtResize(m,m.cells.length,v);redraw();});cols.dataset.dtCols='1';
  const header=node('input');header.type='checkbox';header.checked=m.header;header.onchange=()=>{m.header=header.checked;redrawCells();};
  const hl=node('label');hl.className='dt-inline';hl.append(header,node('span',dtw('header')));
  const format=select(formats.map(f=>[f,dtw('f_'+f)]),d.format,v=>{d.format=v;redraw();});format.dataset.dtFormat='1';
  const row1=node('div');row1.className='dt-row';row1.append(dtLabel(dtw('rows'),rows,'dt-inline'),dtLabel(dtw('cols'),cols,'dt-inline'),hl,dtLabel(dtw('format'),format,'dt-inline'));
  if(d.format==='tabular'){const lines=select(['header','grid','none'].map(v=>[v,dtw('l_'+v)]),d.lines,v=>{d.lines=v;output();});row1.append(dtLabel(dtw('lines'),lines,'dt-inline'));}
  box.append(row1);
  const own=!d.target||d.target.wrapped;
  if(d.format==='tabular'&&own){const cap=node('input');cap.type='text';cap.maxLength=200;cap.value=d.caption;cap.addEventListener('input',()=>{d.caption=cap.value;output();});
    box.append(dtLabel(dtw('caption'),cap,'dt-stack'));}
  const scroll=node('div');scroll.className='dt-table-scroll';const table=node('table');table.className='dt-cells';scroll.append(table);box.append(scroll);
  box.append(node('p',d.format==='tabular'||d.format==='markdown'?dtw('textCells'):dtw('mathCells')));box.lastChild.className='dt-foot';
  // Paste area
  const paste=node('details');paste.className='dt-paste';paste.append(node('summary',dtw('paste')),node('p',dtw('pasteHint')));
  const pta=node('textarea');pta.rows=3;pta.value=d.paste;pta.setAttribute('aria-label',dtw('paste'));pta.addEventListener('input',()=>{d.paste=pta.value;});
  paste.append(pta,button(dtw('fill'),()=>{const g=dtGrid(pta.value);if(!g.length)return;dtFill(m,g,0,0,true,say);d.paste='';redraw();}));box.append(paste);
  // Code and preview
  const grid=node('div');grid.className='dt-grid2';
  const code=node('textarea');code.className='dt-code';code.readOnly=true;code.rows=6;code.spellcheck=false;code.dataset.dtTableCode='1';code.setAttribute('aria-label',dtw('code'));
  const preview=node('div');preview.className='dt-preview md-preview';preview.dataset.dtTablePreview='1';
  const l=node('div');l.className='dt-stack';l.append(node('span',dtw('code')),code);
  const r=node('div');r.className='dt-stack';r.append(node('span',d.format==='tabular'?dtw('previewContent'):dtw('eqPreview')),preview);
  grid.append(l,r);box.append(grid);
  const status=node('p');status.className='dt-status';status.setAttribute('role','status');status.textContent=d.status||d.note;
  const say=(s)=>{d.status=s;status.textContent=s;};
  const text=()=>{const core=dtTableCode(m,d.format,d.lines);
    if(d.format==='tabular'&&d.caption.trim()&&own)return '\\begin{table}[htbp]\n\\centering\n'+core+'\n\\caption{'+dtTexEscape(dtClean(d.caption))+'}\n\\end{table}';
    if(d.format==='tabular'&&own)return '\\begin{center}\n'+core+'\n\\end{center}';
    return core;};
  // A table found in the source is replaced by the environment alone; the builder's own
  // insert carries its wrapper ($$ / \[ \], center or table float) and is replaced whole.
  const wrapped=()=>{const t=text();if(d.format==='markdown'||d.format==='tabular'||!own)return t;return fmt==='latex'?'\\[\n'+t+'\n\\]':'$$\n'+t+'\n$$';};
  let timer=0,seq=0;
  const output=()=>{code.value=wrapped();clearTimeout(timer);timer=setTimeout(async()=>{const my=++seq;
      if(d.format==='markdown'||d.format==='tabular'){preview.replaceChildren(mdRender(dtPreviewMarkdown(m),preview.ownerDocument));await mdMath(preview);}
      else{const r=await mdMathOne(preview,dtTableCode(m,d.format),true);if(my===seq&&!r.katex)say(dtw('noKatex'));}},120);};
  const redrawCells=()=>{
    table.replaceChildren();const n=m.cells[0].length;
    if(d.format!=='bmatrix'&&d.format!=='pmatrix'){const tr=node('tr');
      for(let c=0;c<n;c++){const td=node('td');const s=select([['l',dtw('a_l')],['c',dtw('a_c')],['r',dtw('a_r')]],m.align[c],v=>{m.align[c]=v;output();});
        s.setAttribute('aria-label',dtw('align',c+1));s.className='dt-align';td.append(s);tr.append(td);}table.append(tr);}
    m.cells.forEach((cells,ri)=>{const tr=node('tr');if(m.header&&ri===0&&d.format!=='bmatrix'&&d.format!=='pmatrix')tr.className='dt-head-row';
      cells.forEach((v,ci)=>{const td=node('td'),i=node('input');i.type='text';i.value=v;i.maxLength=DT_LIMIT.cell;i.dataset.r=String(ri);i.dataset.c=String(ci);
        i.setAttribute('aria-label',dtw('cell').replace('{r}',ri+1).replace('{c}',ci+1));
        i.addEventListener('input',()=>{m.cells[ri][ci]=i.value;output();});
        i.addEventListener('paste',e=>{const t=e.clipboardData?.getData('text/plain')||'';if(!/[\t\n]/.test(t.replace(/\n+$/,'')))return;e.preventDefault();
          dtFill(m,dtGrid(t),ri,ci,false,say);rows.value=String(m.cells.length);cols.value=String(m.cells[0].length);redrawCells();output();
          table.querySelector('input[data-r="'+ri+'"][data-c="'+ci+'"]')?.focus();});
        i.addEventListener('keydown',e=>{if(e.key!=='Enter')return;e.preventDefault();let next=ri+1;
          if(next>=m.cells.length){if(m.cells.length>=DT_LIMIT.rows)return;dtResize(m,m.cells.length+1,m.cells[0].length);rows.value=String(m.cells.length);redrawCells();output();}
          table.querySelector('input[data-r="'+next+'"][data-c="'+ci+'"]')?.focus();});
        td.append(i);tr.append(td);});table.append(tr);});
    output();};
  const redraw=()=>{d.model=m;dtRefresh(st);};
  const put=()=>{const t=d.target,w=wrapped(),block=true,r=dtPlace(st,t,w,block,d.format==='markdown');if(!r)return;
    d.target={start:r.start,end:r.end,orig:st.ui.ta.value.slice(r.start,r.end),wrapped:true};
    // Editing again replaces exactly the inserted text (with its wrapper, if any).
    d.status=r.moved?dtw('moved'):dtw('inserted');d.note='';dtRefresh(st);if(st.meta.format==='markdown'&&st.preview)docsPreview(st);};
  const ins=button(d.target?dtw('replace'):dtw('insert'),put);ins.className='primary';ins.dataset.dtTableInsert='1';
  const cp=button(dtw('copy'),()=>dtCopy(code.value,status,say));
  const row=node('div');row.className='dt-row';row.append(ins,cp);box.append(row,status);
  redrawCells();
}
function dtResize(m,r,c){
  r=Math.max(1,Math.min(DT_LIMIT.rows,r));c=Math.max(1,Math.min(DT_LIMIT.cols,c));
  m.cells=Array.from({length:r},(_,i)=>Array.from({length:c},(_,j)=>m.cells[i]?.[j]??''));
  m.align=Array.from({length:c},(_,j)=>m.align[j]||'l');
}
// Pasted rows into the model from cell (r, c), growing it within the limits; `replace`
// makes the model exactly the pasted rows.
function dtFill(m,g,r,c,replace,say){
  const R=g.length,C=Math.max(...g.map(x=>x.length));
  if(replace){m.cells=[];m.align=[];dtResize(m,Math.min(R,DT_LIMIT.rows),Math.min(C,DT_LIMIT.cols));}
  else dtResize(m,Math.max(m.cells.length,r+R),Math.max(m.cells[0].length,c+C));
  for(let i=0;i<R;i++)for(let j=0;j<g[i].length;j++){if(r+i<m.cells.length&&c+j<m.cells[0].length)m.cells[r+i][c+j]=String(g[i][j]).slice(0,DT_LIMIT.cell);}
  if(r+R>DT_LIMIT.rows||c+C>DT_LIMIT.cols)say(dtw('tooBig').replace('{r}',DT_LIMIT.rows).replace('{c}',DT_LIMIT.cols));
}

function dtCoverPanel(st,box){
  const d=st.dt.cv,meta=st.meta,latex=meta.format==='latex';
  if(!d.form)d.form={...(meta.cover||dtCoverDefaults(meta))};
  const f=d.form;
  const style=select([['plain',dtw('s_plain')],['team',dtw('s_team')]],f.style,v=>{if(f.accent===DT_ACCENT[f.style])f.accent=DT_ACCENT[v];f.style=v;dtRefresh(st);dtCoverLive(st);});
  style.dataset.dtCoverStyle='1';style.dataset.dtFocus='1';
  const grid=node('div');grid.className='docs-form dt-cover-form';grid.append(dtLabel(dtw('style'),style));
  const field=(key,label)=>{const i=node('input');i.type='text';i.maxLength=200;i.value=f[key];i.dataset.dtCover=key;i.addEventListener('input',()=>{f[key]=i.value;dtCoverLive(st);mark();});grid.append(dtLabel(dtw(label),i));};
  if(f.style==='team')field('brand','brand');
  field('title','titleF');field('subtitle','subtitle');field('author',f.style==='team'?'solver':'author');
  if(f.style==='team'){field('reviewer_a','reviewerA');field('reviewer_b','reviewerB');field('tagline','tagline');}else field('date','date');
  const color=node('input');color.type='color';color.value=f.accent;color.dataset.dtCover='accent';color.addEventListener('input',()=>{f.accent=color.value.toLowerCase();dtCoverLive(st);mark();});
  grid.append(dtLabel(dtw('accent'),color));
  box.append(grid,node('p',latex?dtw('cvTexNote'):dtw('cvMdNote')),node('p',dtw('cvPrivate')));
  for(const p of box.querySelectorAll(':scope > p'))p.className='dt-foot';
  const status=node('p');status.className='dt-status';status.setAttribute('role','status');status.dataset.dtCoverStatus='1';
  const mark=()=>{status.textContent=dtCoverSame(dtCoverValue(f),meta.cover)?d.status:dtw('cvUnsaved');};
  // WebKit can deliver a programmatic fill's final input/change after another panel
  // refresh. Read the actual visible fields at the Save gesture, rather than relying
  // exclusively on earlier input events (D497, PDF titlepage author regression).
  const coverAtClick=()=>{
    for(const input of grid.querySelectorAll('input[data-dt-cover]'))
      f[input.dataset.dtCover]=input.value;
    return dtCoverValue(f);
  };
  const save=button(latex?dtw('cvApply',meta.main):dtw('cvSave'),()=>dtCoverSave(st,coverAtClick(),status));save.className='primary';save.dataset.dtCoverSave='1';
  const remove=button(dtw('cvRemove'),()=>dtCoverSave(st,null,status));remove.dataset.dtCoverRemove='1';remove.disabled=!meta.cover&&!(latex&&new RegExp('% '+DT_COVER_MARK+' begin').test(st.content));
  save.disabled=d.busy||!connected;
  const row=node('div');row.className='dt-row';row.append(save,remove);box.append(row,status);
  status.textContent=d.status;mark();
}
const dtCoverValue=(f)=>({style:f.style==='team'?'team':'plain',brand:dtClean(f.brand),title:dtClean(f.title),subtitle:dtClean(f.subtitle),author:dtClean(f.author),
  reviewer_a:dtClean(f.reviewer_a),reviewer_b:dtClean(f.reviewer_b),date:dtClean(f.date),tagline:dtClean(f.tagline),accent:/^#[0-9a-f]{6}$/.test(f.accent)?f.accent:DT_ACCENT.plain});
// The cover shown in the Markdown preview: the open form (unsaved edits too), else the saved one.
function dtCoverShown(st){const d=st.dt;if(d?.open==='cover'&&d.cv.form)return dtCoverValue(d.cv.form);return st.meta?.cover||null;}
let dtLiveTimer=0;
function dtCoverLive(st){if(st.meta?.format!=='markdown'||!st.preview)return;clearTimeout(dtLiveTimer);dtLiveTimer=setTimeout(()=>docsPreview(st,true),150);}
async function dtCoverSave(st,cover,status){
  const d=st.dt.cv,meta=st.meta,latex=meta.format==='latex';
  const labels={solver:dtw('solver'),reviewerA:dtw('reviewerA'),reviewerB:dtw('reviewerB'),nobody:dtw('nobody')};
  if(latex){
    if(st.path!==meta.main){d.status=dtw('cvMainOnly',meta.main);status.textContent=d.status;return;}
    const r=dtCoverApply(st.ui?.ta?.value??st.content,cover,labels);
    if(r.error){d.status=dtw('cvNoDoc',meta.main);status.textContent=d.status;return;}
  }
  d.busy=true;
  const send=async()=>api('/api/documents/cover',{id:st.id,expected:st.meta.revision,cover});
  let r=null;
  try{r=await send();}
  catch(e){if(e.status===409){try{const info=await api('/api/documents/files',{id:st.id});Object.assign(st.meta,{revision:info.revision,cover:info.cover});r=await send();}catch{}}}
  d.busy=false;
  if(!r){d.status=dtw('cvConflict');status.textContent=d.status;return;}
  Object.assign(st.meta,{revision:r.revision,cover:r.cover});
  if(latex){const now=dtCoverApply(st.ui.ta.value,cover,labels);if(!now.error)dtPutAll(st,now.text);d.status=cover?dtw('cvApplied',meta.main):dtw('cvRemoved');}
  else d.status=cover?dtw('cvSaved'):dtw('cvRemoved');
  d.form=cover?{...cover}:null;if(!cover)st.dt.open=null;
  dtRefresh(st);docsRefresh();
}

// ---------------------------------------------------------------- Navigator
if(typeof navigatorGuide==='function'){
  const S=(en,el,target)=>({en,el,target});
  navigatorGuide({id:'equation',cues:['εξισωσ','equation','τυπο','formula','κλασμ','fraction','ολοκληρ','integral','συμβολ','symbol','katex'],title:{en:'Writing an equation',el:'Πώς γράφω εξίσωση'},steps:[
    S('In a document, “∑ Equation” opens the equation builder; with the cursor inside a formula, it opens that formula.','Σε ένα έγγραφο, το «∑ Εξίσωση» ανοίγει τον βοηθό εξισώσεων· αν ο κέρσορας είναι μέσα σε τύπο, ανοίγει εκείνον τον τύπο.','[data-dt-open="eq"]'),
    S('Find a ready block (Greek, English or greeklish: “olokliroma”), or type LaTeX; symbols and structures are one click away. The preview renders as you type.','Βρες έτοιμο block (ελληνικά, αγγλικά ή greeklish: «olokliroma») ή γράψε LaTeX· τα σύμβολα και οι δομές είναι ένα κλικ. Η προεπισκόπηση ενημερώνεται καθώς γράφεις.','[data-dt-eq-search]'),
    S('Choose “display”, “inline” (or “numbered” in LaTeX) and press Insert, or Ctrl+Enter.','Διάλεξε «ξεχωριστή εξίσωση», «μέσα στο κείμενο» (ή «αριθμημένη» στο LaTeX) και πάτα Εισαγωγή ή Ctrl+Enter.','[data-dt-eq-insert]')]});
  navigatorGuide({id:'table',cues:['πινακ','table','κελι','cell','excel','tabular','μητρω','matrix','στηλ','column'],title:{en:'Making a table',el:'Πώς φτιάχνω πίνακα'},steps:[
    S('In a document, “▦ Table” opens the table builder; with the cursor inside a table, it opens that table.','Σε ένα έγγραφο, το «▦ Πίνακας» ανοίγει τον βοηθό πινάκων· αν ο κέρσορας είναι μέσα σε πίνακα, ανοίγει εκείνον.','[data-dt-open="table"]'),
    S('Set rows and columns, type in the cells (Enter goes down), or paste a range copied from Excel or LibreOffice into any cell.','Όρισε γραμμές και στήλες, γράψε στα κελιά (το Enter πάει κάτω) ή επικόλλησε σε οποιοδήποτε κελί μια περιοχή από Excel ή LibreOffice.','[data-dt-rows]'),
    S('Choose the format (Markdown, tabular, array, matrix) and press Insert.','Διάλεξε μορφή (Markdown, tabular, array, μητρώο) και πάτα Εισαγωγή.','[data-dt-table-insert]')]});
  navigatorGuide({id:'cover',cues:['εξωφυλλ','cover','λυτη','solver','ελεγκτ','reviewer','titlepage','σελιδα τιτλ','title page'],title:{en:'The cover page',el:'Το εξώφυλλο'},steps:[
    S('In a solution, “▭ Cover” opens the cover form: plain (title, exam, author, date) or the solutions-team style (solver, reviewers A and B).','Σε μια λύση, το «▭ Εξώφυλλο» ανοίγει τη φόρμα: απλό (τίτλος, εξέταση, συγγραφέας, ημερομηνία) ή στυλ ομάδας επίλυσης (λύτης, ελεγκτές Α και Β).','[data-dt-open="cover"]'),
    S('Markdown: the cover is the first page of the preview and of “Print / PDF”. LaTeX: “Save and write” puts a titlepage into the main .tex file.','Markdown: το εξώφυλλο είναι η πρώτη σελίδα της προεπισκόπησης και του «Εκτύπωση / PDF». LaTeX: το «Αποθήκευση και εγγραφή» βάζει titlepage στο κύριο αρχείο .tex.','[data-dt-cover-save]')]});
}
if(typeof navigatorRegister==='function'){
  const DT_NAV={eq:['εξισωσ','equation','τυπο','formula'],table:['πινακ','table','tabular','μητρω','matrix'],cover:['εξωφυλλ','cover','titlepage']};
  const DT_VERB=['βαλ','βαζ','προσθ','φτιαξ','εισαγ','γραψ','ανοιξ','add','insert','make','create','open','write'];
  const which=(q)=>Object.keys(DT_NAV).find(k=>navHas(q,DT_NAV[k]));
  navigatorRegister({id:'doctools',score:q=>which(q)&&navHas(q,DT_VERB)&&!navHas(q,NAV_CUE.how)?0.88:0,answer:q=>{
    const kind=which(q),st=navCurrentEditor(),feature=({eq:'equation',table:'table'})[kind]; // D216: the feature of web/features.js
    if(!st||(kind==='cover'&&st.meta.template==='thesis'))return {text:dtw('navNone'),feature,items:[],actions:[navAction(nw('view_open',nw('v_docs')),()=>workspaceOpen('docs'))]};
    const label=dtw(kind).replace(/^\S+\s/,'')+' · '+st.meta.title;
    return {text:label,feature,items:[],actions:[navAction(label,()=>{const t=dockTabs().find(v=>v.kind==='editor'&&v.ref===st.id);if(t){t.visible=true;dockActivate(dockGroupOf(t.id).id,t.id);}
      if(st.dt?.open!==kind)dtToggle(st,kind);return true;})]};}});
}
