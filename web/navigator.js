'use strict';
// R53 app-native Navigator (USER, iteration 10): local and offline. It understands short
// Greek or English requests with rules (accent- and case-free stems, a bounded topic lexicon
// EN/EL -> course words), finds courses, exams, files, the user's private planner records and
// guides, and proposes actions. Nothing runs without the user's click or Enter on the
// proposal ("Κάνε το"), nothing leaves the device and nothing is generated: every answer is
// built from data already in this workspace and says why it matched. New features register
// their own intents and guides (navigatorRegister / navigatorGuide).
const NAV_WORDS={en:{title:'Navigator',local:'Local · offline · nothing leaves this device',placeholder:'Ask anything: “add linear algebra to my favourites”, “past exams of signals 2024”, “how do I upload a solution?”',send:'Ask',you:'You',why:'Why: ',doIt:'Do it',show:'Show me',open:'Open',preview:'Preview',which:'Which one do you mean?',none:'I did not find this. Closest results:',nothing:'Nothing matched. Try one of these:',done:'Done.',failed:'That did not work; nothing was changed.',next:'Next',back:'Back',close:'Close',step:'Step {n}',missing:'This element is not on screen right now.',cap:'I can open courses and exams, search your documents, files, Inbox and notes (also written in greeklish), set the statement of a solution, manage favourites, windows and settings, and show you step by step where to click.',fav_add:'Add “{n}” to favourites',fav_remove:'Remove “{n}” from favourites',fav_already:'“{n}” is already a favourite.',fav_not:'“{n}” is not a favourite.',fav_list:'Your favourite courses:',fav_empty:'No favourite courses yet. Ask e.g. “add linear algebra to favourites”, or press ☆ on a course page.',fav_only:'Show only favourites in the course list',course_open:'Open course',course_suggest:'Courses that match:',exams:'Exams of “{n}”',exams_none:'No exam dates of “{n}” in the local cache{y}.',exam_open:'Open with year {n}',files:'Files of “{n}”',files_none:'No files of “{n}” in the local cache{y}.',notes:'In your private planner:',notes_none:'Nothing in your private planner matches.',planner_open:'Open in planner',view_open:'Open {n}',windows_back:'Return every separate window and view to its default position',detach:'Open “{n}” in a separate window',close_view:'Close “{n}”',lang_set:'Switch the language to {n}',group_set:'Group the course list: {n}',forum_course:'Forum discussions of “{n}”',forum_open:'Open the Forum',forum_none:'No Forum address yet: set it in Settings → Forum.',forum_nolink:'No discussion link for this course yet: add it in the Forum view (or a search address in Settings → Forum).',search:'Search results:',year:' for {n}',g_none:'no grouping',g_semester:'by semester',g_year_study:'by year of study',g_year_exam:'by newest exam year',v_planner:'the planner',v_help:'Help',v_home:'Home',v_settings:'Settings',v_forum:'the Forum view',v_inbox:'the Inbox',v_navigator:'the Navigator',v_docs:'Documents',v_coursemap:'the course map',v_organize:'Organize',doc_new:'New solution draft (Markdown) for “{n}”',doc_new_tex:'New LaTeX solution for “{n}”',
    docs_mine:'Your documents',docs_for:' for “{n}”',docs_none:'No documents yet{n}.',st_open_short:'Statement',
    inbox_list:'Latest files in the Inbox:',inbox_empty:'The Inbox is empty. Files you download in the DesMou Forum window, or drop on DesMou, come here.',busy:'Busy, try again.',
    attach_to:'Attach to “{n}”',as_statement:'Use as the statement of “{n}”',to_figures:'Add to the figures of “{n}”',md_from:'New Markdown solution from this file',
    st_pick:'Which PDF is the statement of “{n}”?',st_set:'Use “{y}” as the statement of “{n}”',st_open:'Open the statement of “{n}”',st_none:'“{n}” has no statement yet: choose one with “Statement…” in the editor, or from the Inbox.',
    st_nodoc:'Open a solution first (or tell me which one), then ask again.',st_nopdf:'There is no PDF in the Inbox.',
    compile_do:'Compile “{n}”',compile_none:'Open a LaTeX solution first.',searching:'Searching this workspace…',
    search_none:'Nothing in this workspace matches “{n}”.',did_you_mean:'Did you mean “{n}”?',words:'Words: ',any_word:' (any of them)',line:'line {n}',
    s_public:'public',s_private:'yours, on this device',clear:'Clear history',remove:'Remove this question and its answer',fold:'Hide the answer',unfold:'Show the answer',
    cl_title:'{n}: {y} courses',cl_none:'No course matches {n}.',cl_flow_sems:'Flow {n} has courses in semesters {y}.',cl_noflows:'The local cache has no flow data yet: press “Refresh public sources”.',
    cl_filter:'Show semester {n} in the course list',sem:'semester {n}',sems:'semesters {n}',flow:'flow {n}',flow_named:'flow {n} ({y})',c_required:'required',c_choice:'elective',c_language:'language',not_taught:'not taught this year',with_material:'with files',
    fl_title:'The flows of the study guide:',fl_ask:'flow {n}',fl_count:'{n} courses',winter:'winter semesters',spring:'spring semesters',
    ux_title:'Upcoming exams{n}:',ux_none:'No upcoming exam dates{n} in the local cache.',ux_mine:' of your favourite courses',ux_open:'Open course',k_course:'course',k_exam:'exam',k_artifact:'file',k_document:'document',k_attachment:'attached file',k_inbox:'Inbox',k_note:'note',k_task:'task',k_plan:'plan'},
el:{title:'Navigator',local:'Τοπικό · offline · τίποτα δεν φεύγει από τη συσκευή',placeholder:'Ρώτα ό,τι θες: «βάλε τη γραμμική άλγεβρα στα αγαπημένα», «παλιά θέματα σήματα 2024», «πώς ανεβάζω μια λύση;»',send:'Ρώτα',you:'Εσύ',why:'Γιατί: ',doIt:'Κάνε το',show:'Δείξε μου',open:'Άνοιγμα',preview:'Προεπισκόπηση',which:'Ποιο εννοείς;',none:'Δεν το βρήκα ακριβώς. Πλησιέστερα αποτελέσματα:',nothing:'Δεν βρέθηκε κάτι. Δοκίμασε κάποιο από αυτά:',done:'Έγινε.',failed:'Δεν έγινε· δεν άλλαξε τίποτα.',next:'Επόμενο',back:'Πίσω',close:'Κλείσιμο',step:'Βήμα {n}',missing:'Αυτό το στοιχείο δεν φαίνεται τώρα στην οθόνη.',cap:'Μπορώ να ανοίγω μαθήματα και εξετάσεις, να ψάχνω στα έγγραφα, στα αρχεία, στα Εισερχόμενα και στις σημειώσεις σου (και σε greeklish), να ορίζω την εκφώνηση μιας λύσης, να διαχειρίζομαι αγαπημένα, παράθυρα και ρυθμίσεις και να σου δείχνω βήμα-βήμα πού να πατήσεις.',fav_add:'Προσθήκη «{n}» στα αγαπημένα',fav_remove:'Αφαίρεση «{n}» από τα αγαπημένα',fav_already:'Το «{n}» είναι ήδη στα αγαπημένα.',fav_not:'Το «{n}» δεν είναι στα αγαπημένα.',fav_list:'Τα αγαπημένα σου μαθήματα:',fav_empty:'Δεν έχεις ακόμη αγαπημένα μαθήματα. Πες π.χ. «βάλε τη γραμμική άλγεβρα στα αγαπημένα» ή πάτα ☆ στη σελίδα ενός μαθήματος.',fav_only:'Εμφάνιση μόνο των αγαπημένων στη λίστα μαθημάτων',course_open:'Άνοιγμα μαθήματος',course_suggest:'Μαθήματα που ταιριάζουν:',exams:'Εξετάσεις «{n}»',exams_none:'Δεν υπάρχουν ημερομηνίες εξετάσεων του «{n}» στην τοπική cache{y}.',exam_open:'Άνοιγμα με έτος {n}',files:'Αρχεία «{n}»',files_none:'Δεν υπάρχουν αρχεία του «{n}» στην τοπική cache{y}.',notes:'Στον ιδιωτικό σου planner:',notes_none:'Τίποτα στον ιδιωτικό σου planner δεν ταιριάζει.',planner_open:'Άνοιγμα στον planner',view_open:'Άνοιγμα: {n}',windows_back:'Επιστροφή όλων των ξεχωριστών παραθύρων και views στη θέση τους',detach:'Άνοιγμα «{n}» σε ξεχωριστό παράθυρο',close_view:'Κλείσιμο «{n}»',lang_set:'Αλλαγή γλώσσας σε {n}',group_set:'Ομαδοποίηση λίστας μαθημάτων: {n}',forum_course:'Συζητήσεις στο Forum για «{n}»',forum_open:'Άνοιγμα του Forum',forum_none:'Δεν έχει οριστεί διεύθυνση Forum: Ρυθμίσεις → Forum.',forum_nolink:'Δεν υπάρχει ακόμη σύνδεσμος συζήτησης για αυτό το μάθημα: πρόσθεσέ τον στο view Forum (ή διεύθυνση αναζήτησης στις Ρυθμίσεις → Forum).',search:'Αποτελέσματα αναζήτησης:',year:' για το {n}',g_none:'χωρίς ομαδοποίηση',g_semester:'ανά εξάμηνο',g_year_study:'ανά έτος σπουδών',g_year_exam:'ανά πιο πρόσφατο έτος εξέτασης',v_planner:'planner',v_help:'Βοήθεια',v_home:'Αρχική',v_settings:'Ρυθμίσεις',v_forum:'Forum',v_inbox:'τα Εισερχόμενα',v_navigator:'Navigator',v_docs:'τα Έγγραφα',v_coursemap:'τον χάρτη μαθημάτων',v_organize:'την Οργάνωση',doc_new:'Νέο πρόχειρο λύσης (Markdown) για «{n}»',doc_new_tex:'Νέα λύση LaTeX για «{n}»',
    docs_mine:'Τα έγγραφά σου',docs_for:' για «{n}»',docs_none:'Δεν έχεις ακόμη έγγραφα{n}.',st_open_short:'Εκφώνηση',
    inbox_list:'Τα πιο πρόσφατα αρχεία στα Εισερχόμενα:',inbox_empty:'Τα Εισερχόμενα είναι άδεια. Εδώ έρχονται όσα κατεβάζεις στο παράθυρο Forum του DesMou ή αφήνεις πάνω στο DesMou.',busy:'Απασχολημένο, δοκίμασε ξανά.',
    attach_to:'Επισύναψη στο «{n}»',as_statement:'Ως εκφώνηση της «{n}»',to_figures:'Στις εικόνες (figures) της «{n}»',md_from:'Νέα λύση Markdown από αυτό το αρχείο',
    st_pick:'Ποιο PDF είναι η εκφώνηση της «{n}»;',st_set:'Ορισμός του «{y}» ως εκφώνησης της «{n}»',st_open:'Άνοιγμα της εκφώνησης της «{n}»',st_none:'Η «{n}» δεν έχει ακόμη εκφώνηση: διάλεξε μία από το «Εκφώνηση…» στον editor ή από τα Εισερχόμενα.',
    st_nodoc:'Άνοιξε πρώτα μια λύση (ή πες μου ποια) και ρώτα ξανά.',st_nopdf:'Δεν υπάρχει PDF στα Εισερχόμενα.',
    compile_do:'Μεταγλώττιση «{n}»',compile_none:'Άνοιξε πρώτα μια λύση LaTeX.',searching:'Αναζήτηση σε αυτόν τον χώρο εργασίας…',
    search_none:'Τίποτα σε αυτόν τον χώρο εργασίας δεν ταιριάζει με «{n}».',did_you_mean:'Μήπως εννοείς «{n}»;',words:'Λέξεις: ',any_word:' (κάποια από αυτές)',line:'γραμμή {n}',
    s_public:'δημόσιο',s_private:'δικό σου, σε αυτή τη συσκευή',clear:'Καθαρισμός ιστορικού',remove:'Αφαίρεση της ερώτησης και της απάντησης',fold:'Απόκρυψη απάντησης',unfold:'Εμφάνιση απάντησης',
    cl_title:'{n}: {y} μαθήματα',cl_none:'Κανένα μάθημα για {n}.',cl_flow_sems:'Η ροή {n} έχει μαθήματα στα εξάμηνα {y}.',cl_noflows:'Η τοπική cache δεν έχει ακόμη στοιχεία ροών: πάτα «Ανανέωση δημόσιων πηγών».',
    cl_filter:'Εμφάνιση του {n}ου εξαμήνου στη λίστα μαθημάτων',sem:'{n}ο εξάμηνο',sems:'εξάμηνα {n}',flow:'ροή {n}',flow_named:'ροή {n} ({y})',c_required:'υποχρεωτικό',c_choice:'επιλογής',c_language:'γλώσσα',not_taught:'δεν διδάσκεται φέτος',with_material:'με αρχεία',
    fl_title:'Οι ροές του οδηγού σπουδών:',fl_ask:'ροή {n}',fl_count:'{n} μαθήματα',winter:'χειμερινά εξάμηνα',spring:'εαρινά εξάμηνα',
    ux_title:'Επόμενες εξετάσεις{n}:',ux_none:'Δεν υπάρχουν επόμενες ημερομηνίες εξετάσεων{n} στην τοπική cache.',ux_mine:' των αγαπημένων σου μαθημάτων',ux_open:'Άνοιγμα μαθήματος',k_course:'μάθημα',k_exam:'εξέταση',k_artifact:'αρχείο',k_document:'έγγραφο',k_attachment:'επισυναμμένο αρχείο',k_inbox:'Εισερχόμενα',k_note:'σημείωση',k_task:'εργασία',k_plan:'πλάνο'}};
const nw=(k,n,y)=>{const s=(NAV_WORDS[typeof lang==='string'&&lang==='el'?'el':'en'][k])||k;return s.replace('{n}',n===undefined?'':String(n)).replace('{y}',y===undefined?'':String(y));};

// ---------------------------------------------------------------- text
const NAV_STOP=new Set('και η ο οι το τα τη της την τον των του τους τις στο στη στην στον στα στις στους σε για με απο από μου σου μας ενα ενας μια μιας ειναι θα να τι που πως πού πώς ποιο ποια ποιος οτι αν οχι ναι the a an of to in on for and or my me i is are do does with from at by it this that please what which how where can you'.split(' ').map(navNorm));
function navNorm(s){return String(s??'').normalize('NFD').replace(/\p{M}/gu,'').toLowerCase().replace(/ς/g,'σ').replace(/[^\p{L}\p{N}]+/gu,' ').trim();}
function navTokens(s){return navNorm(s).split(' ').filter(Boolean);}
// T007 slice 2 (D106): the Latin "skeleton" of a word, the same for Greek script and greeklish
// (γραμμική / grammiki / grammikh -> gramiki). Same rules as desmou/search/__init__.py, checked
// against one shared table (fixtures/search_normalization.json).
const NAV_GREEK={'α':'a','β':'v','γ':'g','δ':'d','ε':'e','ζ':'z','η':'i','θ':'8','ι':'i','κ':'k','λ':'l','μ':'m','ν':'n','ξ':'x','ο':'o','π':'p','ρ':'r','σ':'s','τ':'t','υ':'y','φ':'f','χ':'x','ψ':'ps','ω':'o'};
const NAV_PAIRS=[['ks','x'],['ou','U'],['oy','U'],['au','av'],['ay','av'],['af','av'],['eu','ev'],['ey','ev'],['ef','ev'],['ai','e'],['ei','i'],['oi','i'],['mp','b'],['nt','d'],['gk','g'],['gg','g'],['ng','g']];
const navIsGreek=w=>/[Ͱ-Ͽἀ-῿]/.test(w);
function navCanon(s,h){
    if(h==='first')s=s.replaceAll('h','i');
    s=s.replaceAll('th','8').replaceAll('ch','x');
    for(const [a,b] of NAV_PAIRS)s=s.replaceAll(a,b);
    s=s.replaceAll('h',h==='x'?'x':'i').replace(/[yuwb]/g,c=>({y:'i',u:'i',w:'o',b:'v'})[c]);
    if(/\p{L}/u.test(s))s=s.replaceAll('3','x');
    return s.replaceAll('U','u').replace(/(.)\1+/gu,'$1');
}
function navLatin(w){return navCanon(navIsGreek(w)?[...w].map(c=>NAV_GREEK[c]??c).join(''):w,'x');}
function navLatinVariants(w){return navIsGreek(w)?[navLatin(w)]:[...new Set(['x','i','first'].map(h=>navCanon(w,h)))];}
const navSkel=new Map();
function navSkelOf(w){let s=navSkel.get(w);if(s===undefined){if(navSkel.size>4000)navSkel.clear();s=navLatin(w);navSkel.set(w,s);}return s;}
// A query token matches a cue stem when it starts with it ("αγαπημ" ~ αγαπημένα/αγαπημένο);
// a greeklish token (Latin letters) matches a Greek cue by skeleton ("agapimena" ~ αγαπημ).
const navCue=c=>c.replace(/ς/g,'σ');
const navHas=(q,cues)=>cues.some(c=>(c=navCue(c)).includes(' ')?(' '+q.norm+' ').includes(' '+c):q.tokens.some(t=>t.startsWith(c))||navGreeklish(q,c));
// Cues of four or more skeleton letters match as prefixes, shorter ones ("νεο") whole words only.
function navGreeklish(q,c){if(!q.latin?.length||!navIsGreek(c))return false;const s=navSkelOf(c);return s.length>=4?q.latin.some(vs=>vs.some(v=>v.startsWith(s))):s.length===3&&q.latin.some(vs=>vs.includes(s));}
const navStem=t=>t.length>5?t.slice(0,Math.max(5,t.length-3)):t;
// Bounded topic lexicon: words of a request (EN, or Greek topics that are not in a course
// title) -> words of course titles. Extend with care; every entry is a plain mapping.
const NAV_TOPICS=[
 ['linear algebra','γραμμικη αλγεβρα'],['matrix','γραμμικη αλγεβρα'],['matrices','γραμμικη αλγεβρα'],['eigen','γραμμικη αλγεβρα'],['πινακ','γραμμικη αλγεβρα'],['ιδιοτιμ','γραμμικη αλγεβρα'],['ιδιοδιανυσμ','γραμμικη αλγεβρα'],['οριζουσ','γραμμικη αλγεβρα'],
 ['signals','σηματα συστηματα'],['fourier','σηματα συστηματα'],['laplace','σηματα συστηματα'],['μετασχηματισμ','σηματα συστηματα'],['συνελιξ','σηματα συστηματα'],['convolution','σηματα συστηματα'],
 ['circuits','κυκλωματων'],['circuit','κυκλωματων'],['kirchhoff','κυκλωματων'],['electromagnet','ηλεκτρομαγνητικα πεδια'],['maxwell','ηλεκτρομαγνητικα πεδια'],['fields','πεδια'],
 ['probability','πιθανοτητων στατιστικη'],['statistics','πιθανοτητων στατιστικη'],['στοχαστ','στοχαστικα'],['calculus','μαθηματικη αναλυση'],['integral','μαθηματικη αναλυση'],['ολοκληρωμ','μαθηματικη αναλυση'],['παραγωγ','μαθηματικη αναλυση'],['derivative','μαθηματικη αναλυση'],
 ['differential equations','διαφορικεσ εξισωσεισ'],['ode','διαφορικεσ εξισωσεισ'],['numerical','αριθμητικη αναλυση'],['complex analysis','μιγαδικεσ συναρτησεισ'],['complex functions','μιγαδικεσ συναρτησεισ'],['discrete math','διακριτα μαθηματικα'],['graph','διακριτα μαθηματικα'],['γραφ','διακριτα μαθηματικα'],
 ['programming','προγραμματισμοσ'],['python','προγραμματισμοσ'],['κωδικ','προγραμματισμοσ'],['algorithm','προγραμματιστικεσ τεχνικεσ'],['αλγοριθμ','προγραμματιστικεσ τεχνικεσ'],['machine learning','μηχανικη μαθηση'],['neural','μηχανικη μαθηση'],['νευρωνικ','μηχανικη μαθηση'],
 ['control','αυτοματο ελεγχο'],['pid','αυτοματο ελεγχο'],['bode','αυτοματο ελεγχο'],['power systems','ηλεκτρικησ ενεργειασ'],['power electronics','βιομηχανικη ηλεκτρονικη'],['electronics','ηλεκτρονικη'],['transistor','ηλεκτρονικη'],['τρανζιστορ','ηλεκτρονικη'],
 ['networks','δικτυα'],['telecommunications','τηλεπικοινωνιεσ'],['telecom','τηλεπικοινωνιεσ'],['computer architecture','αρχιτεκτονικη υπολογιστων'],['logic design','λογικη σχεδιαση'],['digital','ψηφιακων'],['physics','φυσικη'],['quantum','κβαντικη φυσικη'],['κβαντ','κβαντικη φυσικη'],['mechanics','μηχανικη'],['measurements','μετρησεισ'],['materials','υλικων'],
 ['english','αγγλικη γλωσσα'],['french','γαλλικη γλωσσα'],['philosophy','φιλοσοφια'],['economics','οικονομια'],
];
// Words of the request itself that are never part of a course name.
// Latin entries shorter than 4 letters match whole words only ("new" must not drop "newton").
const NAV_FUNCTION_WORDS=['βαλ','προσθ','αφαιρ','βγαλ','αγαπημ','favo','favou','add','remove','show','open','close','ανοιξ','κλεισ','δειξ','θελ','want','θεμα','εξετα','exam','past','παλι','αρχει','file','pdf','λυσ','solution','σημειωσ','note','forum','φορουμ','συζητ','discuss','παραθυρ','window','οθον','screen','νεο','new','ξεχωρ','separate','μαθημ','course','planner','ρυθμισ','setting','πως','how','where','ψαξ','βρ','find','search','παρακαλ','please','ολα','all','μονο','only','λιστ','list','γλωσσ','language','ομαδοπ','group',
    'εγγραφ','document','προχειρ','draft','εκφωνησ','statement','εισερχομ','inbox','κατεβασ','download','ληψ','μεταγλωττ','compile','αναζητ','latex','markdown','figure','εικον','image','τελευται','latest','recent','last','μεσα','inside','γραψ','write','κειμεν','text','δικ','mine','my','ωσ','σαν',
    'ροη','ροεσ','flow','εξαμην','semester','ετοσ','ετουσ','year','υποχρεωτικ','επιλογ','required','elective','compulsory','κορμ','core','χειμεριν','εαριν','winter','spring',
    'διδασκ','taught','επομεν','upcoming','next','ποτε','when','δινω','προγραμμ','schedule','κατευθυνσ','roh','roi',
    // T007 slice 6 (D131): comments on PDFs and the person's organization of the exam files.
    'σχολι','comment','μετονομ','renam','μετακιν','moved','οργανωσ','organiz'];
// Greeklish: the same stop and request words written in Latin letters ("sta", "agapimena").
const NAV_STOP_LATIN=new Set([...NAV_STOP].filter(navIsGreek).map(navLatin));
const NAV_FUNCTION_LATIN=NAV_FUNCTION_WORDS.filter(navIsGreek).map(f=>navLatin(navCue(f))).filter(s=>s.length>=3);
const navLetters=t=>!navIsGreek(t)&&/\p{L}/u.test(t);
function navStopWord(t){return NAV_STOP.has(t)||navLetters(t)&&NAV_STOP_LATIN.has(navLatin(t));}
function navFunctionWord(t){
    if(NAV_FUNCTION_WORDS.some(f=>/^[a-z]{1,3}$/.test(f)?t===f:t.startsWith(navCue(f))))return true;
    if(!navLetters(t))return false;const vs=navLatinVariants(t);return NAV_FUNCTION_LATIN.some(s=>vs.some(v=>v.startsWith(s)));
}

// The parsed request every intent reads: tokens, a 4-digit year, course candidates.
const navLatinOf=tokens=>tokens.filter(t=>navLetters(t)&&t.length>=3&&!NAV_STOP.has(t)).map(navLatinVariants);
function navParse(raw){
    const norm=navNorm(raw),all=norm.split(' ').filter(Boolean);
    // USER D173 (D174): a course title in the request is found first, on all its words, before
    // any word is read as a command ("Γλώσσες Προγραμματισμού" is a course, not the planner;
    // "Θεμελιώδη Θέματα …" is a course, not past exams). The words of the title are then taken
    // out, and only the rest of the request is read for commands ("θέματα" + a title = exams).
    const titled=navTitled(all);
    const tokens=titled?all.filter((t,k)=>!titled.used.has(k)):all;
    const q={raw:String(raw??'').slice(0,500),norm:titled?tokens.join(' '):norm,tokens,full:{norm,tokens:all,latin:navLatinOf(all)}};
    // Skeletons of the Latin-letter words, for greeklish (navHas, navCourses).
    q.latin=titled?navLatinOf(tokens):q.full.latin;
    const y=norm.match(/(?:^| )((?:19|20)[0-9]{2})(?= |$)/);q.year=y?Number(y[1]):null;
    // Course words of the request: tokens that are neither stop words nor request words, plus topic expansions.
    const content=tokens.filter(t=>!navStopWord(t)&&!navFunctionWord(t)&&!/^[0-9]+$/.test(t));
    const expanded=[...content];const topics=[];
    for(const [from,to] of NAV_TOPICS)if(navHas(q,[from])){expanded.push(...navCue(to).split(' '));topics.push(from);}
    q.titleWords=new Set(titled?titled.words:[]);q.titled=!!titled;
    q.content=titled?[...titled.words,...content]:content;q.topics=topics;
    q.courses=titled?titled.courses:navCourses(expanded,norm);
    // "this / that course" (or nothing named) means the course view the user is looking at.
    if(!q.courses.length&&navHas(q,['αυτο','αυτη','εκειν','τρεχον','this','that','current','here','εδω'])){const c=navCurrentCourse();if(c){q.courses=[{course:c,score:1,hit:1}];q.current=true;}}
    return q;
}
Object.assign(NAV_WORDS.en,{ask_view:'open {n}',v_github:'the GitHub workflow',v_chat:'the chat'});
// USER D216: a solution with no course named; corrections; the next steps.
Object.assign(NAV_WORDS.en,{doc_new_any:'New solution draft (Markdown), no course yet',doc_new_tex_any:'New LaTeX solution, no course yet',corrected:'Did you mean “{n}”? This is the answer to it.',as_typed:'No, as I wrote it: “{n}”',next_step:'Next step:'});
Object.assign(NAV_WORDS.el,{ask_view:'άνοιξε {n}',v_github:'τη Ροή GitHub',v_chat:'το chat'});
Object.assign(NAV_WORDS.el,{doc_new_any:'Νέο πρόχειρο λύσης (Markdown), χωρίς μάθημα ακόμη',doc_new_tex_any:'Νέα λύση LaTeX, χωρίς μάθημα ακόμη',corrected:'Μήπως εννοείς «{n}»; Απαντώ σε αυτό.',as_typed:'Όχι, όπως το έγραψα: «{n}»',next_step:'Επόμενο βήμα:'});
// D174: the key of a word without its Greek ending, on the Latin skeleton, so that a title
// matches in any case and in greeklish ("γλωσσών"/"glwsses" ~ "Γλώσσες"; "Σημάτων" ~
// "Σήματα"), while a command verb does not ("μεταγλώττισε" is not "Μεταγλωττιστές").
const NAV_ENDINGS=['aton','atos','ata','eon','ies','ias','ion','ia','on','os','us','as','es','is','u','o','a','e','i'];
function navLemma(s){for(const e of NAV_ENDINGS)if(s.length-e.length>=3&&s.endsWith(e))return s.slice(0,-e.length);return s;}
// Roman numerals and the letters of "Πεδία Α/Β" tell parts of a course apart; the skeleton
// cannot (it folds "ιι" into "ι"), so they are compared as marks.
const NAV_MARKS={'ι':'1','ιι':'2','ιιι':'3','ιv':'4','i':'1','ii':'2','iii':'3','iv':'4','α':'α','β':'β','γ':'γ','a':'α','b':'β'};
// A number or an ordinal ("2024", "8ο", "6th") is not part of a title; "8emata" is greeklish.
const navNumberWord=t=>/^[0-9]+(?:ο|ου|η|ησ|o|ou|h|hs|th|st|nd|rd)?$/.test(t);
// Greeklish stop words by every skeleton ("sth"/"sthn" = στη/στην, not "σθ").
const navStopAny=t=>navStopWord(t)||navLetters(t)&&navLatinVariants(t).some(v=>NAV_STOP_LATIN.has(v));
function navWordKind(t,titleWord){
    if(navNumberWord(t))return /^[1-4]$/.test(t)?{kind:'other',mark:t}:{kind:'other'}; // "ηλεκτρονική 2" = ΙΙ
    if(NAV_MARKS[t])return {kind:'mark',mark:NAV_MARKS[t]};
    if(t.length<2||(titleWord?NAV_STOP.has(t):navStopAny(t)))return {kind:'stop'};
    const keys=navIsGreek(t)?[navLemma(navSkelOf(t))]:navLetters(t)?[...new Set(navLatinVariants(t).map(navLemma))]:[t];
    return {kind:'word',keys};
}
// Every name of a course as words and its first mark; an index from word key to names.
function navTitleIndex(index){
    if(index.byKey)return index.byKey;
    const byKey=new Map();
    for(const e of index)for(const name of new Set([e.c.title,...(e.c.titles||[])])){
        const parts=navTokens(name).map(t=>navWordKind(t,true)),words=parts.filter(p=>p.kind==='word').map(p=>p.keys);
        if(!words.length)continue;
        const nm={e,words,mark:parts.find(p=>p.kind==='mark')?.mark||null};
        for(const k of new Set(words.flat())){let list=byKey.get(k);if(!list)byKey.set(k,list=[]);list.push(nm);}
    }
    return index.byKey=byKey;
}
// The longest run of the request that spells most of one name, in order: the request words
// are consecutive (only stop words and marks between them); the name may miss a word.
function navAlign(nm,req){
    let best=null;
    for(let s=0;s<req.length;s++){
        if(req[s].kind!=='word')continue;
        let j=-1,cover=0,last=s;const used=[];
        for(let p=s;p<req.length;p++){
            const r=req[p];
            if(r.kind==='stop'||r.kind==='mark')continue;
            if(r.kind!=='word')break;
            let jj=-1;for(let x=j+1;x<nm.words.length;x++)if(nm.words[x].some(k=>r.keys.includes(k))){jj=x;break;}
            if(jj<0)break;
            j=jj;cover++;used.push(p);last=p;
        }
        if(cover&&(!best||cover>best.cover))best={cover,used,start:s,last};
    }
    const n=nm.words.length;
    // "Most of" a name: all of a one- or two-word name, two thirds of a longer one.
    if(!best||best.cover<(n<=2?n:Math.ceil(2*n/3)))return null;
    let markScore=0;
    if(nm.mark)for(let p=best.start;p<=Math.min(req.length-1,best.last+1);p++)if(req[p].mark){
        markScore=req[p].mark===nm.mark?0.5:-0.5;if(markScore>0&&p>best.last)best.used.push(p);break;}
    for(let p=best.start;p<=best.last;p++)if(req[p].kind!=='word'&&!best.used.includes(p))best.used.push(p);
    return {cover:best.cover,used:best.used,score:best.cover/n+(best.cover===n?1:0)+markScore+Math.min(best.cover,4)*0.05};
}
// The courses whose title the request spells (or most of it), best first, and the request
// words the best of them use. null when no title is spelled: then words are read as before.
function navTitled(all){
    const index=navCourseIndex();if(!index.length||!all.length)return null;
    const byKey=navTitleIndex(index),req=all.map(t=>navWordKind(t,false)),names=new Set();
    for(const r of req)if(r.kind==='word')for(const k of r.keys)for(const nm of byKey.get(k)||[])names.add(nm);
    const best=new Map();
    for(const nm of names){const a=navAlign(nm,req);if(a&&!(best.get(nm.e)?.score>=a.score))best.set(nm.e,a);}
    if(!best.size)return null;
    const ranked=[...best].map(([e,a])=>({course:e.c,score:a.score,hit:a.cover,used:a.used})).sort((a,b)=>b.score-a.score||a.course.title.localeCompare(b.course.title));
    const used=new Set();for(const x of ranked)if(ranked[0].score-x.score<0.01)x.used.forEach(k=>used.add(k));
    return {courses:ranked.slice(0,8).map(({course,score,hit})=>({course,score,hit})),used,words:all.filter((t,k)=>used.has(k)&&req[k].kind==='word')};
}
const navTitleCache=new WeakMap();
function navCourseIndex(){
    const courses=(typeof data!=='undefined'&&data?.courses)||[];
    let index=navTitleCache.get(courses);if(index)return index;
    index=courses.map(c=>{const names=[c.title,...(c.titles||[])];const words=[...new Set(names.flatMap(n=>navTokens(n)).filter(t=>!NAV_STOP.has(t)&&t.length>1))];const title=navNorm(c.title);
        return {c,words,stems:words.map(navStem),skels:words.map(w=>navStem(navLatin(w))),title,titleSkel:title.split(' ').map(navLatin).join(' ')};});
    navTitleCache.set(courses,index);return index;
}
// Score = share of the course's title words found in the request (prefix stems, so Greek
// endings do not matter) + a bonus for the whole title as a phrase. Returns the best few.
function navCourses(words,norm){
    if(!words.length)return [];
    const stems=[...new Set(words.map(navStem))];
    // Greeklish words compare by skeleton ("kuklwmata" ~ Κυκλώματα).
    const skels=[...new Set(words.filter(w=>navLetters(w)&&w.length>=3).flatMap(navLatinVariants).map(navStem))];
    // D216: a course word of one letter ("ΙΙ" is "i" on the skeleton) is not a prefix of every
    // word that starts with that letter ("html", "internet" gave Ηλεκτρονική ΙΙ).
    const near=(list,s)=>s.length>=2&&list.some(w=>w.startsWith(s)||s.startsWith(w)&&w.length>=4);
    const normSkel=skels.length?' '+norm.split(' ').map(navLatin).join(' ')+' ':'';
    const out=[];
    for(const e of navCourseIndex()){
        let hit=0;e.stems.forEach((s,k)=>{if(near(stems,s)||skels.length&&near(skels,e.skels[k]))hit++;});
        if(!hit)continue;
        const phrase=e.title.length>3&&((' '+norm+' ').includes(' '+e.title+' ')||!!normSkel&&normSkel.includes(' '+e.titleSkel+' '));
        const score=hit/e.stems.length+(phrase?1:0)+Math.min(hit,4)*0.05;
        if(hit/e.stems.length>=0.5||phrase||hit>=2)out.push({course:e.c,score,hit});
    }
    out.sort((a,b)=>b.score-a.score||a.course.title.localeCompare(b.course.title));
    return out.slice(0,8);
}
// The courses the request most likely means: all within 0.01 of the best score.
function navBest(q){const best=q.courses[0];return best?q.courses.filter(x=>best.score-x.score<0.01).map(x=>x.course):[];}

// ---------------------------------------------------------------- registry
const NAV_INTENTS=[],NAV_GUIDES=[];
// intent: {id, score(q) -> 0..1, answer(q) -> {text, items, why}}; higher score wins.
function navigatorRegister(intent){NAV_INTENTS.push(intent);}
// guide: {id, cues:[stems], title:{en,el}, steps:[{en,el,target?,prepare?}], action?}
function navigatorGuide(guide){NAV_GUIDES.push(guide);}
const navText=x=>typeof x==='string'?x:x[typeof lang==='string'&&lang==='el'?'el':'en'];
const navAction=(label,run,change=false,extra={})=>({label,run,change,...extra});
function navCourseItem(c,more=[]){return {label:c.title,detail:(c.semesters||[]).length?(lang==='el'?'Εξάμηνο ':'Semester ')+c.semesters.join(' / '):'',actions:[navAction(nw('course_open'),()=>workspaceOpen('course',c.id)),...(typeof shellOpenCourse==='function'?[navAction('📊 '+nw('stats_short'),()=>shellOpenCourse(c.id,'stats')),navAction('💬 Chat',()=>chatOpen(c.id))]:[]),...more]};} // D324: the course's statistics and chat (web/shell.js)
// Several equally good courses: ask instead of guessing (R53 ambiguity rule).
function navWhich(cands,make){return {text:nw('which'),items:cands.map(c=>({label:c.title,detail:(c.semesters||[]).length?(lang==='el'?'Εξάμηνο ':'Semester ')+c.semesters.join(' / '):'',actions:make(c)}))};}
function navCurrentCourse(){
    const tabs=typeof dockTabs==='function'?dockTabs():[];
    const t=tabs.find(v=>v.id===dockFocus&&v.kind==='course')||groups.map(g=>tabs.find(v=>v.id===g.active&&v.kind==='course')).find(Boolean)||[...tabs].reverse().find(v=>v.kind==='course');
    return t?navCourseOf(t.course):null;
}
function navWhy(q){const parts=[...q.content.slice(0,6)];if(q.current)parts.push(lang==='el'?'το μάθημα που βλέπεις':'the course you are viewing');if(q.topics.length)parts.push('→ '+q.topics.join(', '));if(q.year)parts.push(String(q.year));return parts.length?nw('why')+parts.join(' · '):'';}
const navCourseOf=id=>(typeof data!=='undefined'&&data?.courses||[]).find(c=>c.id===id);

const NAV_CUE={
    fav:['αγαπημ','favo','αστερ','star'],add:['βαλ','προσθ','θελ','κανε','add','mark','put','want','βαζ'],remove:['αφαιρ','βγαλ','διαγρ','remove','unmark','delete','take'],
    show:['δειξ','εμφαν','μονο','λιστ','show','only','list','ποια','ποιο','which','see','δω','βλεπ'],open:['ανοιξ','ανοιγ','δειξ','πηγαιν','πηγ','open','show','go','θελ'],
    how:['πως','how','τι κανω','βημα','οδηγ','guide','εξηγ','explain','βοηθ','help me'],close:['κλεισ','close','γυρν','επαναφ','return','reset','μαζεψ'],
    window:['παραθυρ','window','οθον','screen'],detach:['νεο παραθυρ','ξεχωρ','δευτερη οθον','αλλη οθον','second screen','other screen','new window','separate','detach'],
    exams:['θεμα','εξετα','exam','past','παλι','διαγων','test'],files:['αρχει','pdf','λυσει','λυση','solution','file','υλικ','material','document'],
    mine:['σημειωσ','note','εργασι','task','πλανα','plan','planner μου','δικα μου','my files','my notes','μου'],
    forum:['forum','φορουμ','συζητησ','discussion','discuss'],lang:['γλωσσ','language'],change:['αλλαξ','αλλαγ','change','switch','γυρισ'],
    group:['ομαδοπ','group','ανα ετ','ανα εξαμ','κατα ετ','κατα εξαμ','by year','by semester'],search:['ψαξ','βρ','find','search','αναζητ'],
    hello:['γεια','καλημερ','hello','hi ','τι μπορεισ','what can','βοηθεια','help'],
};
const NAV_VIEWS=[['planner',['planner','προγραμματισμ','πλανο','ημερολογ','calendar']],['help',['βοηθει','help']],['home',['αρχικ','home']],['settings',['ρυθμισ','setting','επιλογ']],['inbox',['inbox','εισερχομ','ληψει','downloads']],['forum',['forum','φορουμ']],['navigator',['navigator','bot']],['docs',['εγγραφ','προχειρ','latex','markdown','διπλωματικ','documents','drafts','thesis']],['coursemap',['χαρτ','map']],['organize',['οργανωσ','organize','φακελ','folder']],['github',['github','γκιτχαμπ','pull request','ροη git','ελεγκτ','συντονιστ','κλειδι επιβεβαιωσ','confirmation key']],['chat',['chat','τσατ','καναλι','καναλια','channel']]]; // coursemap, organize: T007 slice 4; github: T008/T009 (D135); chat: D186
function navView(q){for(const [kind,cues] of NAV_VIEWS)if(navHas(q,cues))return kind;return null;}
function navOpenView(kind){if(kind==='settings'){settingsOpen();return;}workspaceOpen(kind);}

// How-to questions come first: "πώς βάζω αγαπημένο" is a guide, not an action.
navigatorRegister({id:'howto',score:q=>navHas(q,NAV_CUE.how)&&navGuideFor(q)?0.95:0,answer:q=>{const g=navGuideFor(q);return {text:navText(g.title),guide:g,feature:g.feature,items:[],actions:[navAction(nw('show'),(b)=>navSpotlight(g,0,b)),...(g.action?[navAction(navText(g.action.label),g.action.run,!!g.action.change)]:[])]};}});
navigatorRegister({id:'favorite_remove',score:q=>navHas(q,NAV_CUE.fav)&&navHas(q,NAV_CUE.remove)&&q.courses.length?0.9:0,answer:q=>{
    const cands=navBest(q);const make=c=>settingsIsFavorite(c.id)?[navAction(nw('fav_remove',c.title),()=>settingsToggleFavorite(c.id),true)]:[];
    if(cands.length>1)return navWhich(cands,make);const c=cands[0];
    return settingsIsFavorite(c.id)?{text:nw('fav_remove',c.title),items:[],actions:make(c),why:navWhy(q)}:{text:nw('fav_not',c.title),items:[navCourseItem(c)],why:navWhy(q)};}});
navigatorRegister({id:'favorite_add',score:q=>navHas(q,NAV_CUE.fav)&&q.courses.length&&!navHas(q,NAV_CUE.remove)?0.88:0,answer:q=>{
    const cands=navBest(q);const make=c=>settingsIsFavorite(c.id)?[]:[navAction(nw('fav_add',c.title),()=>settingsToggleFavorite(c.id),true)];
    if(cands.length>1)return navWhich(cands,make);const c=cands[0];
    return settingsIsFavorite(c.id)?{text:nw('fav_already',c.title),items:[navCourseItem(c)],why:navWhy(q)}:{text:nw('fav_add',c.title),items:[navCourseItem(c)],actions:make(c),why:navWhy(q)};}});
navigatorRegister({id:'favorites',score:q=>navHas(q,NAV_CUE.fav)&&!q.courses.length?0.85:0,answer:()=>{
    const ids=settingsValue.course_list.favorites,courses=ids.map(navCourseOf).filter(Boolean);
    if(!courses.length)return {text:nw('fav_empty'),items:[]};
    const only=settingsValue.course_list.filter==='favorites'?[]:[navAction(nw('fav_only'),()=>settingsSet(v=>{v.course_list.filter='favorites';}),true)];
    return {text:nw('fav_list'),items:courses.map(c=>navCourseItem(c)),actions:only};}});
navigatorRegister({id:'language',score:q=>navHas(q,NAV_CUE.change)&&(navHas(q,NAV_CUE.lang)||navHas(q,['στα αγγλικα','στα ελληνικα','σε αγγλικα','σε ελληνικα','to english','to greek','in english','in greek']))||!q.titled&&navHas(q,['βαλε αγγλικα','βαλε ελληνικα','set english','set greek'])?0.86:0,answer:q=>{
    const to=navHas(q,['αγγλικ','english'])?'en':navHas(q,['ελληνικ','greek'])?'el':(lang==='el'?'en':'el');
    return {text:nw('lang_set',to==='el'?'Ελληνικά':'English'),items:[],actions:[navAction(nw('lang_set',to==='el'?'Ελληνικά':'English'),()=>{$('lang').value=to;lang=to;translate();},true)]};}});
navigatorRegister({id:'group',score:q=>navHas(q,NAV_CUE.group)&&!(navHas(q,NAV_CUE.exams)&&navHas(q,['περιοδ','period']))&&!navHas(q,['καρτελ','παραθυρ','ανοιχτ','tabs','windows','open views'])?0.8:0,answer:q=>{ // not the open views (USER D249: features.js grouping)
    const semester=navHas(q,['εξαμην','semester']),none=navHas(q,['χωρισ','καμια','none','no group','ungroup']),exam=navHas(q,['ακαδημ','εξετασ','exam year','academic','προσφατ','recent']);
    const v={group:none?'none':semester?'semester':'year',year_basis:exam?'exam':'study'};
    const label=nw(v.group==='none'?'g_none':v.group==='semester'?'g_semester':v.year_basis==='exam'?'g_year_exam':'g_year_study');
    return {text:nw('group_set',label),items:[],actions:[navAction(nw('group_set',label),()=>settingsSet(s=>{s.course_list.group=v.group;s.course_list.year_basis=v.year_basis;}),true)]};}});
navigatorRegister({id:'close_windows',score:q=>navHas(q,NAV_CUE.close)&&(navHas(q,NAV_CUE.window)||navHas(q,['ολα','all','everything']))&&!q.courses.length?0.84:0,answer:()=>({text:nw('windows_back'),items:[],actions:[navAction(nw('windows_back'),()=>dockResetPositions(),true)]})});
navigatorRegister({id:'detach',score:q=>navHas(q,NAV_CUE.detach)?(q.courses.length||navView(q)?0.87:0.72):0,answer:q=>{
    if(!q.courses.length&&!navView(q)){const g=NAV_GUIDES.find(x=>x.id==='windows');return {text:navText(g.title),guide:g,items:[],actions:[navAction(nw('show'),(b)=>navSpotlight(g,0,b))]};} // D216
    const make=c=>[navAction(nw('detach',c.title),()=>navDetach('course',c.id),true)];
    const cands=navBest(q);if(cands.length>1)return navWhich(cands,make);
    if(cands.length)return {text:nw('detach',cands[0].title),items:[],actions:make(cands[0]),why:navWhy(q)};
    const kind=navView(q);return {text:nw('detach',nw('v_'+kind)),items:[],actions:[navAction(nw('detach',nw('v_'+kind)),()=>navDetach(kind),true)]};}});
navigatorRegister({id:'close_view',score:q=>navHas(q,NAV_CUE.close)&&q.courses.length&&!navHas(q,NAV_CUE.window)?0.8:0,answer:q=>{
    const open=navBest(q).filter(c=>dockTabs().some(t=>t.kind==='course'&&t.course===c.id));
    if(!open.length)return {text:nw('none'),items:navBest(q).map(c=>navCourseItem(c))};
    return {text:nw('close_view',open[0].title),items:[],actions:open.map(c=>navAction(nw('close_view',c.title),()=>{const t=dockTabs().find(v=>v.kind==='course'&&v.course===c.id);if(t)dockClose(dockGroupOf(t.id),t);},true))};}});
// USER D180: the ΣΗΜΜΥ Discord window, proposed; it opens on the click.
Object.assign(NAV_WORDS.en,{discord_open:'Open the ΣΗΜΜΥ Discord (sign in there with your Discord account)'});
Object.assign(NAV_WORDS.el,{discord_open:'Άνοιγμα του Discord της ΣΗΜΜΥ (συνδέεσαι εκεί με τον λογαριασμό σου)'});
navigatorRegister({id:'discord',score:q=>navHas(q,['discord','ντισκορ','dc σημμυ'])?0.84:0,answer:()=>({text:nw('discord_open'),items:[],actions:[navAction(nw('discord_open'),()=>discordOpen())]})});
navigatorRegister({id:'forum',score:q=>navHas(q,NAV_CUE.forum)&&!navHas(q,['κατεβασ','κατεβηκ','downloaded'])?0.83:0,answer:q=>{
    if(!settingsValue.forum.url)return {text:nw('forum_none'),items:[],actions:[navAction(nw('view_open',nw('v_settings')),()=>settingsOpen())]};
    const cands=navBest(q);
    if(!cands.length)return {text:nw('forum_open'),items:[],actions:[navAction(nw('forum_open'),()=>forumOpen(settingsValue.forum.url)),navAction(nw('view_open',nw('v_forum')),()=>workspaceOpen('forum'))]};
    return {text:cands.length>1?nw('which'):nw('forum_course',cands[0].title),items:cands.map(c=>({label:c.title,detail:forumCourseLink(c)?'':nw('forum_nolink'),actions:forumCourseLink(c)?[navAction(nw('forum_course',c.title),()=>forumOpen(forumCourseLink(c)))]:[navAction(nw('forum_open'),()=>forumOpen(settingsValue.forum.url)),navAction(nw('view_open',nw('v_forum')),()=>workspaceOpen('forum'))]})),why:navWhy(q)};}});
navigatorRegister({id:'exams',score:q=>navHas(q,NAV_CUE.exams)&&q.courses.length?0.82:0,answer:q=>{
    const cands=navBest(q);if(cands.length>1)return navWhich(cands,c=>[navAction(nw('exams',c.title),()=>navAsk(c.title+' '+(lang==='el'?'θέματα':'exams')+(q.year?' '+q.year:'')))]);
    const c=cands[0],rows=(data?.exams||[]).filter(e=>e.course_id===c.id&&(!q.year||e.year===q.year)).sort((a,b)=>b.year-a.year||String(b.date||'').localeCompare(String(a.date||''))).slice(0,12);
    const docs=(data?.artifacts||[]).filter(a=>a.course_id===c.id&&(!q.year||a.year===q.year)).slice(0,8);
    if(!rows.length&&!docs.length)return {text:nw('exams_none',c.title,q.year?nw('year',q.year):''),items:[navCourseItem(c)],why:navWhy(q)};
    const items=rows.map(e=>({label:[e.year,e.raw_period||e.period,e.date].filter(Boolean).join(' · '),detail:e.date_status||'',actions:[navAction(nw('exam_open',e.year),()=>dockOpen('course',c.id,{year:String(e.year),period:e.period||''}))]}));
    for(const a of docs)items.push(navDocItem(a));
    return {text:nw('exams',c.title),items,why:navWhy(q)};}});
navigatorRegister({id:'files',score:q=>navHas(q,NAV_CUE.files)&&q.courses.length&&!navHas(q,NAV_CUE.how)?0.81:0,answer:q=>{
    const cands=navBest(q);if(cands.length>1)return navWhich(cands,c=>[navAction(nw('files',c.title),()=>navAsk(c.title+' pdf'+(q.year?' '+q.year:'')))]);
    const c=cands[0],docs=(data?.artifacts||[]).filter(a=>a.course_id===c.id&&(!q.year||a.year===q.year)).slice(0,20);
    if(!docs.length)return {text:nw('files_none',c.title,q.year?nw('year',q.year):''),items:[navCourseItem(c)],why:navWhy(q)};
    return {text:nw('files',c.title),items:docs.map(navDocItem),why:navWhy(q)};}});
navigatorRegister({id:'mine',score:q=>navHas(q,NAV_CUE.mine)&&(navHas(q,NAV_CUE.search)||navHas(q,['σημειωσ','note','εργασι','task'])&&!navHas(q,['κραταω','κρατησ','keep','φτιαξ','pdf']))?0.79:0,answer:q=>({text:nw('notes'),items:[],pending:navMine(q),why:navWhy(q)})});
// T007 (D099): a new private solution draft for a course, proposed; it is created only on "Do it".
NAV_CUE.draft=['προχειρ','draft','latex','markdown'];NAV_CUE.create=['νεο','νεα','new','φτιαξ','create','ξεκιν','start','γραψ','write','κανε μου','make me','make a','καινουργ'];
navigatorRegister({id:'doc_new',score:q=>navHas(q,NAV_CUE.create)&&(navHas(q,NAV_CUE.draft)||navHas(q,['λυσ','solution']))&&(navHas(q,['λυσ','solution'])||!navHas(q,['πινακ','table','εξισωσ','equation','εξωφυλλ','cover']))/* D221: a table is the editor's tool */?(q.courses.length?0.9:navHas(q,['λυσ','solution'])&&!navHas(q,NAV_CUE.how)?0.86:0):0,answer:q=>{
    const tex=navHas(q,['latex']),cands=navBest(q),key=tex?'doc_new_tex':'doc_new';
    // D216: no course named: the solution is made without one (Documents can add it), only on "Do it".
    if(!cands.length)return {text:nw(tex?'doc_new_tex_any':'doc_new_any'),items:[],actions:[navAction(nw(tex?'doc_new_tex_any':'doc_new_any'),()=>docsCreate(tex?'latex':'markdown','solution',{title:'',course:'',exam:'',problem:''}),true),navAction(nw('view_open',nw('v_docs')),()=>workspaceOpen('docs'))],why:navWhy(q)};
    const make=c=>{const ex=q.year&&typeof docsExamOptions==='function'?docsExamOptions(c.id).find(e=>e.year===String(q.year)):null;
        return [navAction(nw(key,c.title),()=>docsCreate(tex?'latex':'markdown','solution',{title:'',course:c.id,exam:ex?ex.year+'\n'+ex.period:'',problem:''}),true)];};
    if(cands.length>1)return navWhich(cands,make);const c=cands[0];
    return {text:nw(key,c.title),items:[navCourseItem(c)],actions:make(c),why:navWhy(q)};}});
// T007 slice 2 (USER D105): your documents, the Inbox, a document's statement, compile, and
// search across this workspace (POST /api/search, desmou/search: local index, nothing leaves
// the device). Every change is still only proposed and runs on "Do it".
NAV_CUE.docs=['λυσ','solution','προχειρ','draft','εγγραφ','document','latex','markdown','διπλωματικ','thesis'];
NAV_CUE.my=['μου','my','δικ','mine'];
NAV_CUE.inbox=['εισερχομ','inbox','ληψ','download','κατεβασ','κατεβηκ'];
NAV_CUE.recent=['τελευται','προσφατ','latest','recent','last','τι κατεβασ','what did i download','κατεβηκ','κατεβασα'];
NAV_CUE.statement=['εκφωνησ','statement'];
NAV_CUE.use=['βαλ','κανε','χρησιμοπ','ορισ','use','set','make'];
NAV_CUE.compile=['μεταγλωττ','compile','build pdf','βγαλε pdf','φτιαξε pdf','κανε pdf'];
NAV_CUE.find=['ψαξ','ψαχν','βρες','αναζητ','search','find','look for','where is','που ειναι','που εχω'];
NAV_CUE.notes=['σημειωσ','note'];
// T007 slice 2 (USER D108): courses by semester, year of study, flow (ροή), category and
// season, read from the catalogue projection (flows, category, taught; desmou/api/workspace.py).
const NAV_ORDINALS={'πρωτο':1,'πρωτου':1,'δευτερο':2,'δευτερου':2,'τριτο':3,'τριτου':3,'τεταρτο':4,'τεταρτου':4,'πεμπτο':5,'πεμπτου':5,'εκτο':6,'εκτου':6,'εβδομο':7,'εβδομου':7,
    'ογδοο':8,'ογδοου':8,'ενατο':9,'ενατου':9,'εννατο':9,'εννατου':9,'δεκατο':10,'δεκατου':10,first:1,second:2,third:3,fourth:4,fifth:5,sixth:6,seventh:7,eighth:8,ninth:9,tenth:10};
// Flow letters typed in Latin letters ("flow L") and the reviewed name words of each flow.
const NAV_FLOW_LATIN={u:'Υ',y:'Υ',l:'Λ',h:'Η',d:'Δ',t:'Τ',s:'Σ',z:'Ζ',e:'Ε',o:'Ο',i:'Ι',f:'Φ',m:'Μ',r:'Ρ',a:'Α',k:'Κ'};
const NAV_FLOW_NAMES={'Υ':'Υπολογιστικά Συστήματα','Λ':'Λογισμικό Η/Υ','Η':'Ηλεκτρονική – Κυκλώματα – Υλικά','Δ':'Επικοινωνίες και Δίκτυα Υπολογιστών','Τ':'Κύματα και Τηλεπικοινωνίες',
    'Σ':'Σήματα, Έλεγχος και Ρομποτική','Ζ':'Ηλεκτρομηχανική Μετατροπή Ενέργειας, Υψηλές Τάσεις και Εγκαταστάσεις','Ε':'Συστήματα Ηλεκτρικής Ενέργειας','Ο':'Διοίκηση και Απόφαση','Ι':'Βιοϊατρική Μηχανική',
    'Φ':'Φυσική','Μ':'Μαθηματικά','Ρ':'Μη εντασσόμενα στις ροές','Α':'Ανθρωπιστικά','Κ':'Κορμός 6ου–7ου εξαμήνου'};
const NAV_FLOWS='ΥΛΗΔΤΣΖΕΟΙ';
// Distinctive words: they name a flow without the word "ροή" only in a course-list request.
const NAV_FLOW_WORDS=[['λογισμικ','Λ'],['software','Λ'],['υπολογιστικ','Υ'],['hardware','Υ'],['computer systems','Υ'],['ηλεκτρονικ','Η'],['κυκλωματ','Η'],['υλικ','Η'],['electronics','Η'],
    ['δικτυ','Δ'],['επικοινων','Δ'],['networks','Δ'],['τηλεπικοινων','Τ'],['κυματ','Τ'],['telecom','Τ'],['ελεγχ','Σ'],['ρομποτ','Σ'],['control','Σ'],['robotic','Σ'],['σηματ','Σ'],
    ['ηλεκτρομηχαν','Ζ'],['υψηλ','Ζ'],['high voltage','Ζ'],['ενεργει','Ε'],['power','Ε'],['energy','Ε'],['διοικησ','Ο'],['αποφασ','Ο'],['management','Ο'],['βιοιατρ','Ι'],['biomedical','Ι'],
    ['φυσικ','Φ'],['physics','Φ'],['μαθηματικ','Μ'],['mathemat','Μ'],['math ','Μ'],['maths ','Μ'],/* D216: not greeklish "mathimata" */['ανθρωπιστ','Α'],['humanities','Α'],['κορμ','Κ'],['core','Κ']];
NAV_CUE.flow=['ροη','ροεσ','flow','κατευθυνσ','roh','roi'];NAV_CUE.list=['μαθηματα','μαθηματων','courses','ποια','ποιο','which','λιστα','list','δειξ','show','εχει','has'];
function navFlowName(id){return (typeof data!=='undefined'&&data?.flows?.[id])||NAV_FLOW_NAMES[id]||id;}
function navFacets(q){
    const f={semesters:null,flow:null,category:null,taught:null,material:false,label:[]},t=q.tokens;
    const semCue=navHas(q,['εξαμην','semester']),yearCue=navHas(q,['ετοσ','ετουσ','year']),flowCue=navHas(q,NAV_CUE.flow);
    const sems=new Set();
    t.forEach((w,k)=>{
        let m=w.match(/^(10|[1-9])(ο|ου|η|ησ|o|ou|th|st|nd|rd)?$/),n=m?+m[1]:NAV_ORDINALS[w];
        if(!n)return;
        const near=[t[k-1],t[k+1]].filter(Boolean).map(x=>navNorm(x));
        const isYear=near.some(x=>x.startsWith('ετ')||x==='year');
        if(isYear&&n<=5){sems.add(2*n-1);sems.add(2*n);return;}
        if(m&&!m[2]&&!near.some(x=>x.startsWith('εξαμην')||x.startsWith('semester')))return; // a bare number is not a semester
        if(!m&&!(semCue||yearCue||flowCue))return; // "πρώτο" alone is not a semester
        sems.add(n);
    });
    if(!sems.size&&navHas(q,['χειμεριν','winter','fall']))[1,3,5,7,9].forEach(n=>sems.add(n)),f.label.push(nw('winter'));
    if(!sems.size&&navHas(q,['εαριν','spring']))[2,4,6,8,10].forEach(n=>sems.add(n)),f.label.push(nw('spring'));
    if(sems.size){f.semesters=[...sems].sort((a,b)=>a-b);if(!f.label.length)f.label.push(f.semesters.length===1?nw('sem',f.semesters[0]):nw('sems',f.semesters.join(', ')));}
    // The flow: a letter next to "ροή/flow", or a flow's words.
    t.forEach((w,k)=>{if(f.flow)return;const near=[t[k-1]];/* D216: the letter after the flow word; "η ροή …" is an article */if(!near.some(x=>x&&(x.startsWith('ροη')||x.startsWith('ροε')||x==='flow'||/^ro[ih]s?$/.test(x))))return;
        const up=w.length===1?(navIsGreek(w)?w.toUpperCase():NAV_FLOW_LATIN[w]):null;if(up&&NAV_FLOW_NAMES[up])f.flow=up;});
    if(!f.flow&&(flowCue||navHas(q,NAV_CUE.list)||sems.size)){const hit=NAV_FLOW_WORDS.find(([w,id])=>(flowCue||!['σηματ','υλικ','power','core'].includes(w))&&navHas(q,[w]));if(hit)f.flow=hit[1];}
    if(f.flow)f.label.push(nw('flow_named',f.flow,navFlowName(f.flow)));
    if(navHas(q,['υποχρεωτικ','required','compulsory']))f.category='required';else if(navHas(q,['επιλογ','elective','optional']))f.category='choice';
    if(f.category)f.label.push(nw('c_'+f.category));
    if(navHas(q,['δεν διδασκ','not taught','δε διδασκ']))f.taught=false;
    if(navHas(q,['με υλικ','με λυσ','με αρχει','λυμεν','with files','with solutions','with material']))f.material=true;
    f.any=!!(f.semesters||f.flow||f.category||f.taught===false||f.material);
    return f;
}
function navCourseFacts(c){
    const sem=(c.semesters||[]).length?((c.semesters.length===1?nw('sem',c.semesters[0]):nw('sems',c.semesters.join(', ')))):'';
    const flows=(c.flows||[]).map(x=>nw('flow',x)).join(', ');
    return [sem,flows,c.category?nw('c_'+c.category):'',c.taught===false?nw('not_taught'):''].filter(Boolean).join(' · ');
}
function navCoursesBy(f){
    const material=f.material?new Set([...(data?.artifacts||[]),...(data?.folders||[])].map(a=>a.course_id)):null;
    return (data?.courses||[]).filter(c=>!c.unresolved||material)
        .filter(c=>!f.semesters||(c.semesters||[]).some(s=>f.semesters.includes(s)))
        .filter(c=>!f.flow||(c.flows||[]).includes(f.flow))
        .filter(c=>!f.category||(f.category==='required'?c.category==='required'||(c.flows||[]).includes('Κ'):c.category===f.category||(c.flows||[]).some(x=>NAV_FLOWS.includes(x))))
        .filter(c=>f.taught!==false||c.taught===false)
        .filter(c=>!material||material.has(c.id))
        .sort((a,b)=>(a.semesters?.[0]??99)-(b.semesters?.[0]??99)||a.title.localeCompare(b.title,'el'));
}
navigatorRegister({id:'courses_list',score:q=>{const f=navFacets(q);return f.any&&!navHas(q,NAV_CUE.how)&&!navHas(q,NAV_CUE.group)?(navHas(q,NAV_CUE.list)||f.flow||!q.courses.length?0.85:0.75):0;},answer:q=>{
    const f=navFacets(q),label=f.label.join(' · ');
    if(f.flow&&!(data?.courses||[]).some(c=>(c.flows||[]).length))return {text:nw('cl_noflows'),items:[]};
    const rows=navCoursesBy(f);
    if(!rows.length){
        const inFlow=f.flow?[...new Set(navCoursesBy({...f,semesters:null}).flatMap(c=>c.semesters||[]))].sort((a,b)=>a-b):[];
        return {text:nw('cl_none',label)+(inFlow.length?' '+nw('cl_flow_sems',f.flow,inFlow.join(', ')):''),items:[],chips:inFlow.slice(0,4).map(s=>({label:nw('flow',f.flow)+' · '+nw('sem',s),ask:(lang==='el'?'ροή ':'flow ')+f.flow+' '+s+(lang==='el'?'ο εξάμηνο':'th semester')}))};
    }
    const one=f.semesters?.length===1?f.semesters[0]:null;
    const filter=one&&typeof $==='function'&&$('semester')?[navAction(nw('cl_filter',one),()=>{$('semester').value=String(one);if(typeof browse==='function')browse();})]:[];
    return {text:nw('cl_title',label,rows.length),items:rows.slice(0,40).map(c=>({label:c.title,detail:navCourseFacts(c),actions:[navAction(nw('course_open'),()=>workspaceOpen('course',c.id)),...(settingsIsFavorite(c.id)?[]:[navAction(nw('fav_add',c.title),()=>settingsToggleFavorite(c.id),true)])]})),actions:filter,why:nw('why')+label};}});
navigatorRegister({id:'flows_list',score:q=>navHas(q,['ροεσ','flows','κατευθυνσεισ','ροων'])&&!navFacets(q).flow?0.84:0,answer:()=>{
    const ids=Object.keys((typeof data!=='undefined'&&data?.flows&&Object.keys(data.flows).length?data.flows:NAV_FLOW_NAMES));
    return {text:nw('fl_title'),items:ids.map(id=>{const n=(data?.courses||[]).filter(c=>(c.flows||[]).includes(id)).length;return {label:id+' · '+navFlowName(id),detail:n?nw('fl_count',n):'',actions:[navAction(nw('fl_ask',id),()=>navAsk((lang==='el'?'ροή ':'flow ')+id))]};})};}});
navigatorRegister({id:'upcoming_exams',score:q=>navHas(q,['επομεν','upcoming','next exam','προσεχ','ποτε','when','δινω','προγραμμα εξετασ','exam schedule'])&&(navHas(q,NAV_CUE.exams)||navHas(q,['δινω','ποτε','when']))?0.86:0,answer:q=>{
    const today=new Date(Date.now()-new Date().getTimezoneOffset()*60000).toISOString().slice(0,10);
    const f=navFacets(q),named=navBest(q),mine=navHas(q,NAV_CUE.my)&&!named.length,fav=new Set(settingsValue?.course_list?.favorites||[]);
    const allowed=named.length?new Set(named.map(c=>c.id)):f.any?new Set(navCoursesBy(f).map(c=>c.id)):mine?fav:null;
    const rows=(data?.exams||[]).filter(e=>e.date&&e.date>=today&&(!allowed||allowed.has(e.course_id))).sort((a,b)=>a.date.localeCompare(b.date)||String(a.time||'').localeCompare(String(b.time||''))).slice(0,20);
    const suffix=named.length===1?nw('docs_for',named[0].title):mine?nw('ux_mine'):f.any?' · '+f.label.join(' · '):'';
    if(!rows.length)return {text:nw('ux_none',suffix),items:named.map(c=>navCourseItem(c))};
    return {text:nw('ux_title',suffix),items:rows.map(e=>{const c=navCourseOf(e.course_id);return {label:[e.date,e.time].filter(Boolean).join(' '),detail:[c?.title||'',e.raw_period||e.period,e.date_status&&e.date_status!=='confirmed'?e.date_status:''].filter(Boolean).join(' · '),
        actions:c?[navAction(nw('ux_open'),()=>dockOpen('course',c.id,{year:String(e.year),period:e.period||''}))]:[]};})};}});
navigatorRegister({id:'statement',score:q=>navHas(q,NAV_CUE.statement)?0.89:0,answer:q=>({text:nw('searching'),items:[],pending:navStatement(q),why:navWhy(q)})});
navigatorRegister({id:'compile',score:q=>navHas(q,NAV_CUE.compile)?0.87:0,answer:()=>{
    const st=navCurrentEditor('latex');
    if(!st)return {text:nw('compile_none'),items:[],actions:[navAction(nw('view_open',nw('v_docs')),()=>workspaceOpen('docs'))]};
    return {text:nw('compile_do',st.meta.title),items:[],actions:[navAction(nw('compile_do',st.meta.title),async()=>{await docsCompile(st,false);return true;},true)]};}});
navigatorRegister({id:'docs_mine',score:q=>navHas(q,NAV_CUE.docs)&&navHas(q,NAV_CUE.my)&&!navHas(q,NAV_CUE.create)&&!navHas(q,NAV_CUE.find)&&!navHas(q,['print','εκτυπ','τυπων','τυπωσ','export','εξαγωγ'])?0.86:0,answer:q=>({text:nw('docs_mine'),items:[],pending:navDocsMine(q),why:navWhy(q)})});
navigatorRegister({id:'inbox_list',score:q=>navHas(q,NAV_CUE.inbox)&&(!navHas(q,NAV_CUE.open)||navHas(q,NAV_CUE.recent))&&(!navHas(q,NAV_CUE.find)||!q.content.length)?0.8:0,answer:q=>({text:nw('inbox_list'),items:[],pending:navInboxList(q),why:navWhy(q)})});
navigatorRegister({id:'search',score:q=>navHas(q,NAV_CUE.find)&&(q.content.length||q.year)&&!(navHas(q,NAV_CUE.notes)&&navHas(q,NAV_CUE.mine))&&!navHas(q,['replace','αντικατασ','find and'])/* D216: find and replace */?(navUnexplained(q).length?0.92:0.76):0,answer:q=>({text:nw('searching'),items:[],pending:navSearch(q),why:navWhy(q)})});
// Content words of a request that no matched course title explains ("fourier" in "find fourier in my solutions").
function navUnexplained(q){const titles=navBest(q).flatMap(c=>navCourseIndex().find(e=>e.c===c)?.stems||[]);return q.content.filter(w=>!q.titleWords?.has(w)&&!titles.some(s=>navStem(w).startsWith(s)||s.startsWith(navStem(w))));}
function navCurrentEditor(format){
    if(typeof docsEditors==='undefined')return null;
    const tabs=dockTabs().filter(v=>v.kind==='editor'&&docsEditors.get(v.ref)?.meta&&(!format||docsEditors.get(v.ref).meta.format===format));
    const t=tabs.find(v=>v.id===dockFocus)||groups.map(g=>tabs.find(v=>v.id===g.active)).find(Boolean)||tabs.at(-1);
    return t?docsEditors.get(t.ref):null;
}
async function navDocs(){return (await api('/api/documents')).documents||[];}
function navDocRow(d){
    const course=navCourseOf(d.course_id)?.title||'';
    return {label:d.title,detail:[d.format==='latex'?'LaTeX':'Markdown',course,[d.period,d.year].filter(Boolean).join(' '),d.problem].filter(Boolean).join(' · '),
        actions:[navAction(nw('open'),()=>docsOpenEditor(d.id)),...(d.statement?[navAction(nw('st_open_short'),()=>docsOpenStatementOf(d))]:[])]};
}
async function navDocsMine(q){
    let list;try{list=await navDocs();}catch{return {text:nw('failed'),items:[]};}
    const cands=navBest(q),ids=new Set(cands.map(c=>c.id)),forc=cands.length===1?nw('docs_for',cands[0].title):'';
    const docs=list.filter(d=>!ids.size||ids.has(d.course_id)).sort((a,b)=>(b.updated||0)-(a.updated||0)).slice(0,12);
    const view=navAction(nw('view_open',nw('v_docs')),()=>workspaceOpen('docs'));
    if(!docs.length)return {text:nw('docs_none',forc),items:[],actions:[...(cands.length===1?[navAction(nw('doc_new',cands[0].title),()=>docsCreate('markdown','solution',{title:'',course:cands[0].id,exam:'',problem:''}),true)]:[]),view]};
    const open=navHas(q,NAV_CUE.open)&&docs.length===1?[navAction(nw('open')+': '+docs[0].title,()=>docsOpenEditor(docs[0].id))]:[];
    return {text:nw('docs_mine')+forc+':',items:docs.map(navDocRow),actions:[...open,view]};
}
async function navInbox(){return api('/api/inbox');}
function navInboxRow(e,course,meta){
    const pdf=e.media==='pdf'&&e.warning!=='mismatch',acts=[];
    if(e.warning!=='mismatch'&&e.media!=='program')acts.push(...navViewers({file:e.sha256,name:e.name}));
    if(course)acts.push(navAction(nw('attach_to',course.title),async()=>!!(await inboxCall('/api/inbox/attach',{name:e.name,sha256:e.sha256,course_id:course.id,year:'',period:'',problem:''},'attachedOk')),true));
    if(meta&&pdf)acts.push(navAction(nw('as_statement',meta.title),()=>inboxUseAsStatement(e,meta.id),true));
    if(meta?.format==='latex'&&inboxFigureOk(e))acts.push(navAction(nw('to_figures',meta.title),()=>inboxToFigures(e,meta.id),true));
    if(inboxTextOk(e))acts.push(navAction(nw('md_from'),()=>inboxNewMarkdown(e),true));
    return {label:e.name,detail:[inboxSize(e.size),e.media?iw('m_'+e.media):''].filter(Boolean).join(' · '),actions:acts};
}
function navInboxNamed(q,entries){
    const words=q.content.filter(w=>!navBest(q).length||navUnexplained(q).includes(w)).map(navStem);
    if(!words.length)return entries;
    const named=entries.filter(e=>{const t=navTokens(e.name);return words.every(w=>t.some(x=>x.startsWith(w)||navLatin(x).startsWith(navLatin(w))));});
    return named.length?named:entries;
}
async function navInboxList(q){
    let s;try{s=await navInbox();}catch(e){return {text:nw(e.status===429?'busy':'failed'),items:[]};}
    const entries=navInboxNamed(q,(s.entries||[]).filter(e=>e.state==='ready'&&e.sha256));
    const view=navAction(nw('view_open',nw('v_inbox')),()=>workspaceOpen('inbox'));
    if(!entries.length)return {text:nw('inbox_empty'),items:[],actions:[view]};
    const best=navBest(q),course=best.length===1?best[0]:null,st=navCurrentEditor();
    return {text:nw('inbox_list'),items:entries.slice(0,8).map(e=>navInboxRow(e,course,st?.meta?{...st.meta,id:st.id}:null)),actions:[view]};
}
async function navStatement(q){
    let docs;try{docs=await navDocs();}catch{return {text:nw('failed'),items:[]};}
    const cur=navCurrentEditor();let doc=cur?docs.find(d=>d.id===cur.id):null;
    if(!doc&&q.courses.length){const ids=new Set(navBest(q).map(c=>c.id)),cands=docs.filter(d=>ids.has(d.course_id));
        if(cands.length===1)doc=cands[0];else if(cands.length>1)return {text:nw('which'),items:cands.map(navDocRow)};}
    if(!doc)return {text:nw('st_nodoc'),items:[],actions:[navAction(nw('view_open',nw('v_docs')),()=>workspaceOpen('docs'))]};
    if(navHas(q,NAV_CUE.open)&&!navHas(q,NAV_CUE.use)&&!navHas(q,NAV_CUE.inbox))
        return doc.statement?{text:nw('st_open',doc.title),items:[],actions:[navAction(nw('st_open',doc.title),()=>docsOpenStatementOf(doc))]}:{text:nw('st_none',doc.title),items:[navDocRow(doc)]};
    let s;try{s=await navInbox();}catch(e){return {text:nw(e.status===429?'busy':'failed'),items:[]};}
    const list=navInboxNamed(q,(s.entries||[]).filter(e=>e.state==='ready'&&e.sha256&&e.media==='pdf'&&e.warning!=='mismatch')).slice(0,6);
    if(!list.length)return {text:nw('st_nopdf'),items:[],actions:[navAction(nw('view_open',nw('v_inbox')),()=>workspaceOpen('inbox'))]};
    return {text:nw('st_pick',doc.title),items:list.map(e=>({label:e.name,detail:inboxSize(e.size),actions:[navAction(nw('preview'),()=>inboxPreview(e.sha256,e.name)),navAction(nw('st_set',doc.title,e.name),()=>inboxUseAsStatement(e,doc.id),true)]})),
        actions:[navAction(nw('st_set',doc.title,list[0].name),()=>inboxUseAsStatement(list[0],doc.id),true)]};
}
// Search: the words of the request that are not request words, in this workspace's index.
async function navSearch(q){
    const words=[...q.content,...(q.year?[String(q.year)]:[])],text=words.length?words.join(' '):q.raw;
    const comments=navHas(q,NAV_CUE.comments),mine=navHas(q,NAV_CUE.my)||comments;
    const kinds=comments?['comment']:mine&&navHas(q,NAV_CUE.docs)?['document']:mine&&navHas(q,NAV_CUE.notes)?['note','task','plan']:navHas(q,NAV_CUE.inbox)?['inbox']:null;
    let r;try{r=await api('/api/search',{q:text,scopes:mine?['private']:['public','private'],...(kinds?{kinds}:{}),limit:12});}
    catch(e){return {text:nw(e.status===429?'busy':'failed'),items:[]};}
    const fix=Object.fromEntries((r.suggestions||[]).map(x=>[x.from,x.to]));
    const chips=r.suggestions?.length?[{label:nw('did_you_mean',r.corrected),ask:q.raw.split(/(\s+)/).map(w=>fix[navNorm(w)]||w).join('')}]:[];
    if(!r.results.length)return {text:nw('search_none',text),items:[],chips:chips.length?chips:navChips()};
    return {text:nw('search'),items:r.results.map(navSearchItem),chips,why:nw('words')+r.query.join(' · ')+(r.mode==='or'?nw('any_word'):'')};
}
function navSearchItem(r){
    const ref=r.ref,kind=nw('k_'+r.kind),scope=nw(r.scope==='private'?'s_private':'s_public');
    const item={label:r.title,detail:[kind,r.detail,r.line?nw('line',r.line):'',scope].filter(Boolean).join(' · '),snippet:r.snippet||'',marks:r.marks||[],actions:[]};
        if(r.kind==='course')item.actions.push(navAction(nw('course_open'),()=>workspaceOpen('course',ref.id)));
    else if(r.kind==='exam')item.actions.push(navAction(nw('exam_open',ref.year),()=>dockOpen('course',ref.course_id,{year:String(ref.year),period:ref.period||''})));
    else if(r.kind==='artifact'){
        // Slice 6 (D131): the person's name and place of the file; what they changed is said.
        const own=navOrgNote(ref.org);if(own)item.detail=[kind,r.detail,own,scope].filter(Boolean).join(' · ');
        if(ref.snapshot)item.actions.push(...navViewers({snapshot:ref.snapshot,path:ref.path,blob:ref.blob}));
        if(ref.course_id&&navCourseOf(ref.course_id))item.actions.push(navAction(nw('file_show'),()=>navShowFile(ref)));}
    else if(r.kind==='comment'){const img=ref.media==='image';/* D133: a comment on an image has no page */
        item.detail=[img?nw('k_comment_img'):kind,img?'':nw('c_page',ref.page),r.detail,scope].filter(Boolean).join(' · ');item.actions.push(navAction(img?nw('open'):nw('c_open',ref.page),()=>navOpenComment(ref)));}
    else if(r.kind==='document')item.actions.push(navAction(nw('open'),()=>docsOpenAt(ref.id,ref.path,r.line||0)));
    else if(r.kind==='attachment'){item.actions.push(...navViewers({file:ref.sha256,name:ref.name}));if(navCourseOf(ref.course_id))item.actions.push(navAction(nw('course_open'),()=>workspaceOpen('course',ref.course_id)));}
    else if(r.kind==='inbox'){if(ref.sha256)item.actions.push(...navViewers({file:ref.sha256,name:ref.name}));item.actions.push(navAction(nw('view_open',nw('v_inbox')),()=>workspaceOpen('inbox')));}
    else item.actions.push(navAction(nw('planner_open'),()=>navPlannerShow(r.kind,ref.id)));
    return item;
}
// T007 slice 6 (USER D129, design D131): the exam files as the person named and placed them
// (organization record, D122) in the search results and the lists, with what they changed;
// comments on PDF pages (D127) are searched and opened at their page; "what did I rename or
// move" lists the changed files. Every change is still proposed only (Organize view).
Object.assign(NAV_WORDS.en,{k_comment:'comment on a PDF',c_page:'page {n}',c_open:'Open at page {n}',file_show:'Show in the course',
    org_renamed:'your name (repository: {n})',org_moved:'moved by you from “{n}”',org_placed:'your year/period (repository: {n})',org_stale:'the file changed in the repository since',
    org_title:'Exam files you renamed or moved{n}:',org_none:'You have not renamed or moved any exam file{n}. Use ✎ on a file of a course page, or drag the file onto another course.',
    org_view:'Open Organize (changes and the git mv proposal)',cm_title:'Your comments on PDFs and images{n}:',cm_none:'No comments on PDFs or images yet{n}. Open a PDF or an image and write one beside it.',
    cm_count:'{n} comments · pages {y}',k_comment_img:'comment on an image',cm_count_img:'{n} comments · image'});
Object.assign(NAV_WORDS.el,{k_comment:'σχόλιο σε PDF',c_page:'σελίδα {n}',c_open:'Άνοιγμα στη σελίδα {n}',file_show:'Εμφάνιση στο μάθημα',
    org_renamed:'δικό σου όνομα (στο αποθετήριο: {n})',org_moved:'το μετακίνησες από «{n}»',org_placed:'δικό σου έτος/περίοδος (στο αποθετήριο: {n})',org_stale:'το αρχείο άλλαξε στο αποθετήριο από τότε',
    org_title:'Αρχεία θεμάτων που μετονόμασες ή μετακίνησες{n}:',org_none:'Δεν έχεις μετονομάσει ή μετακινήσει αρχείο θεμάτων{n}. Πάτα ✎ σε ένα αρχείο της σελίδας μαθήματος ή σύρε το αρχείο σε άλλο μάθημα.',
    org_view:'Άνοιγμα Οργάνωσης (αλλαγές και πρόταση git mv)',cm_title:'Τα σχόλιά σου σε PDF και εικόνες{n}:',cm_none:'Δεν υπάρχουν ακόμη σχόλια σε PDF ή εικόνες{n}. Άνοιξε ένα PDF ή μια εικόνα και γράψε δίπλα.',
    cm_count:'{n} σχόλια · σελίδες {y}',k_comment_img:'σχόλιο σε εικόνα',cm_count_img:'{n} σχόλια · εικόνα'});
NAV_CUE.comments=['σχολι','comment'];
NAV_CUE.organized=['μετονομασ','μετονομαζ','μετονομασα','μετακινησ','μετακινηθ','μετακινα','renamed','rename','moved','οργανωσ μου','my organization','αλλαγεσ μου','my changes','what did i move'];
// What the person changed of a file (server ref.org or client a.org): from where, which name.
function navOrgNote(org){
    if(!org||!(org.changed||[]).length&&!org.stale)return '';
    const out=[],ch=org.changed||[],from=org.from||{};
    if(ch.includes('course_id'))out.push(nw('org_moved',navCourseOf(from.course_id)?.title||from.course_id||'?'));
    else if(ch.includes('year')||ch.includes('period'))out.push(nw('org_placed',[from.year,from.period??from.raw_period].filter(Boolean).join(' · ')||'—'));
    if(ch.includes('name'))out.push(nw('org_renamed',from.name));
    if(org.stale)out.push(nw('org_stale'));
    return out.join(' · ');
}
// The course page of a file, at the file's year and period, with its row focused.
function navShowFile(f){
    dockOpen('course',f.course_id,{year:f.year!=null?String(f.year):'',period:f.period||''});
    if(f.id&&typeof shellFocusArtifact==='function')shellFocusArtifact(f.course_id,f.id); // D346: on the course page's Files tab
}
function navOpenComment(ref){
    if(typeof annOpenAt==='function'){annOpenAt({key:ref.key,ref:ref.pdf},ref.page,ref.note);return;}
    workspaceOpen('document',ref.pdf);
}
navigatorRegister({id:'organized',score:q=>navHas(q,NAV_CUE.organized)&&!navHas(q,NAV_CUE.how)&&!navHas(q,NAV_CUE.comments)?0.86:0,answer:q=>{
    const best=navBest(q),ids=new Set(best.map(c=>c.id)),forc=best.length===1?nw('docs_for',best[0].title):'';
    const files=(data?.artifacts||[]).filter(a=>a.org&&(a.org.changed.length||a.org.stale)&&(!ids.size||ids.has(a.course_id)||ids.has(a.org.from?.course_id)));
    const view=navAction(nw('org_view'),()=>workspaceOpen('organize'));
    if(!files.length)return {text:nw('org_none',forc),items:[],actions:[view],why:navWhy(q)};
    return {text:nw('org_title',forc),items:files.slice(0,30).map(a=>{const item=navDocItem(a),c=navCourseOf(a.course_id);
        item.detail=[c?.title||'',item.detail].filter(Boolean).join(' · ');
        if(c)item.actions.push(navAction(nw('file_show'),()=>navShowFile({course_id:a.course_id,year:a.year,period:a.period,id:a.artifact_id})));return item;}),actions:[view],why:navWhy(q)};}});
navigatorRegister({id:'comments_mine',score:q=>navHas(q,NAV_CUE.comments)&&!navHas(q,NAV_CUE.find)&&!navHas(q,NAV_CUE.how)?0.84:0,answer:q=>({text:nw('searching'),items:[],pending:navComments(q),why:navWhy(q)})});
async function navComments(q){
    let r;try{r=await api('/api/annotations/list',{});}catch(e){return {text:nw(e.status===429?'busy':'failed'),items:[]};}
    const best=navBest(q),ids=new Set(best.map(c=>c.id)),forc=best.length===1?nw('docs_for',best[0].title):'';
    const courseOf=s=>(s.ref.path?(data?.artifacts||[]).find(a=>a.blob===s.ref.blob)?.course_id:null)||s.course_id;
    const nameOf=s=>{const a=s.ref.path?(data?.artifacts||[]).find(x=>x.blob===s.ref.blob):null;return a&&typeof orgName==='function'?orgName(a):s.name;};
    const list=(r.annotations||[]).filter(s=>!ids.size||ids.has(courseOf(s))).slice(0,20);
    if(!list.length)return {text:nw('cm_none',forc),items:[]};
    const img=s=>s.media==='image'||String(s.key).startsWith('img:');/* D133 */
    return {text:nw('cm_title',forc),items:list.map(s=>({label:nameOf(s),detail:[navCourseOf(courseOf(s))?.title||'',img(s)?nw('cm_count_img',s.count):nw('cm_count',s.count,s.pages.join(', '))].filter(Boolean).join(' · '),
        actions:[navAction(img(s)?nw('open'):nw('c_open',s.pages[0]),()=>typeof annOpenAt==='function'?annOpenAt(s,s.pages[0],null):workspaceOpen('document',s.ref))]}))};
}
// D221: "where is the chat?", "where are my downloads?": a place of DesMou, when the request names only that view.
NAV_CUE.where=['που ειναι','που ειν','που βρισκ','που βρισκονται','που θα βρω','που μπορω να βρω','where is','where are','where can i find','where do i find'];
const NAV_WHERE_WORDS=new Set('που πού ειναι ειν βρισκ βρισκω βρισκεται βρισκονται θα βρω μπορω where is are can i find do the my'.split(' '));
function navOnlyView(q){return q.tokens.filter(t=>!navStopAny(t)&&!NAV_WHERE_WORDS.has(t)&&!/^[0-9]/.test(t)).every(w=>!!navView(navParse.one(w)));}
navParse.one=w=>{const t=navNorm(w);return {norm:t,tokens:[t],latin:navLatinOf([t])};};
navigatorRegister({id:'where_view',score:q=>navHas(q,NAV_CUE.where)&&!q.courses.length&&navView(q)&&navOnlyView(q)?0.93:0,answer:q=>{const kind=navView(q);return {text:nw('view_open',nw('v_'+kind)),items:[],actions:[navAction(nw('view_open',nw('v_'+kind)),()=>navOpenView(kind))]};}});
navigatorRegister({id:'open_view',score:q=>navView(q)&&!q.courses.length?(navHas(q,NAV_CUE.open)?0.78:0.5):0,answer:q=>{const kind=navView(q);return {text:nw('view_open',nw('v_'+kind)),items:[],actions:[navAction(nw('view_open',nw('v_'+kind)),()=>navOpenView(kind))]};}});
navigatorRegister({id:'hello',score:q=>navHas(q,NAV_CUE.hello)&&!q.courses.length?0.6:0,answer:()=>({text:nw('cap'),items:[],chips:navChips(),actions:typeof featuresOpen==='function'?[navAction(nw('view_open',nw('v_features')),()=>featuresOpen())]:[]})}); // D216: the features view
// A course or topic alone: suggest it with its next steps (open, exams, favourite, forum).
navigatorRegister({id:'course',score:q=>q.courses.length?0.7:0,answer:q=>{
    const cands=q.courses.filter(x=>x.score>=q.courses[0].score-0.3).slice(0,5).map(x=>x.course),best=navBest(q);
    const open=navHas(q,NAV_CUE.open)&&best.length===1?[navAction(nw('course_open')+': '+best[0].title,()=>workspaceOpen('course',best[0].id))]:[];
    // D174: a view named by words of the title ("προγραμματισμός" = planner) is the second choice.
    const alt=q.titled?navView(q.full):null,chips=alt?[{label:nw('view_open',nw('v_'+alt)),ask:nw('ask_view',nw('v_'+alt))}]:undefined;
    return {text:nw('course_suggest'),actions:open,chips,items:cands.map(c=>navCourseItem(c,[...(settingsIsFavorite(c.id)?[]:[navAction(nw('fav_add',c.title),()=>settingsToggleFavorite(c.id),true)]),navAction(nw('exams',c.title),()=>navAsk(c.title+' '+(lang==='el'?'θέματα':'exams')))])),why:navWhy(q)};}});
// A file of the snapshot as the person named and placed it (slice 6, D122/D131).
function navDocItem(a){const ref={snapshot:data.snapshot,path:a.path,blob:a.blob};
    return {label:typeof orgName==='function'?orgName(a):a.path.split('/').at(-1),detail:[a.year,a.raw_period,navOrgNote(a.org)].filter(Boolean).join(' · '),actions:ref.snapshot?navViewers(ref):[]};}
// A viewer for every file type (D109): Preview, and the same in a new window.
function navViewers(ref){return [navAction(nw('preview'),()=>viewerOpen(ref)),navAction(typeof fvw==='function'?fvw('window'):'⧉',()=>viewerOpen(ref,true))];}
function navDetach(kind,id){
    if(kind==='course')dockOpen('course',id);else if(kind==='settings'){settingsOpen();return;}else workspaceOpen(kind);
    const t=kind==='course'?dockTabs().find(v=>v.kind==='course'&&v.course===id):dockTabs().find(v=>v.kind===kind);
    if(t&&windowsCanOpen(t))windowsOpenOnScreen(t); // inside the same click: the popup keeps its user activation
}
function settingsSet(change){const next=settingsCopy();change(next);return settingsSave(next);}
// Private planner search: read once from the local API; text never leaves the device.
async function navMine(q){
    let record;try{record=await api('/api/planner');}catch{return {text:nw('failed'),items:[]};}
    const words=q.content.length?q.content:q.tokens.filter(t=>!NAV_STOP.has(t));
    const stems=words.map(navStem);
    const items=[];
    for(const [kind,field] of [['note','text'],['task','title'],['plan','title'],['favorite','label'],['progress','subject_id']])
        for(const r of record.records?.[kind]||[]){
            const hay=navTokens(r.value[field]||'');
            if(stems.length&&!stems.every(s=>hay.some(h=>h.startsWith(s))))continue;
            const text=String(r.value[field]||'');
            items.push({label:text.slice(0,90)+(text.length>90?'…':''),detail:kind,actions:[navAction(nw('planner_open'),()=>navPlannerShow(kind,r.entity_id))]});
            if(items.length>=12)break;
        }
    return items.length?{text:nw('notes'),items}:{text:nw('notes_none'),items:[]};
}
function navPlannerShow(kind,id){
    workspaceOpen('planner');
    const t=dockTabs().find(v=>v.kind==='planner'),p=t?.planner;if(!p)return;
    p.section={note:'notes',task:'study',plan:'study',progress:'study',favorite:'favorites'}[kind]||'schedule';p.editing[kind]=id;plannerDraw(p);
}

// ---------------------------------------------------------------- guides (step by step)
// A longer matched cue is a more specific one (T007 slice 3: "πώς βάζω εξίσωση" is the equation
// guide, not the statement guide's generic "βαζ"); ties keep the earlier guide.
// D221: a cue may be an array of words, all of them in the request ("αλλάζω" + "λέξη"); it weighs their total length.
const navCueHit=(q,c)=>Array.isArray(c)?c.every(x=>navHas(q,[x])):navHas(q,[c]),navCueLen=c=>Array.isArray(c)?c.join('').length:c.length;
function navGuideFor(q){let best=null,score=0;for(const g of NAV_GUIDES){const s=g.cues.filter(c=>navCueHit(q,c)).reduce((n,c)=>n+navCueLen(c),0);if(s>score){best=g;score=s;}}return best;}
const NAV_STEP=(en,el,target,prepare)=>({en,el,target,prepare});
navigatorGuide({id:'upload',cues:['ανεβ','υποβολ','υποβαλ','upload','submit','στειλ','send','συνεισφ','contribut','στελν'],title:{en:'Submitting a solution',el:'Υποβολή λύσης'},steps:[
    // USER D216: the GitHub workflow is there (T008/T009 slice 1), a test (MOCK) until the owner's sandbox.
    NAV_STEP('The GitHub workflow (solver, two reviewers, coordinator, Forum post with a confirmation key) is in DesMou, but it is a test (MOCK) until the owner’s sandbox repository is ready: it sends no real solution yet.','Η ροή GitHub (λύτης, δύο ελεγκτές, συντονιστής, ανάρτηση στο Forum με κλειδί επιβεβαίωσης) υπάρχει στο DesMou, αλλά είναι δοκιμαστική (MOCK) μέχρι να ετοιμαστεί το sandbox του ιδιοκτήτη: δεν στέλνει ακόμη πραγματική λύση.','#github'),
    NAV_STEP('Meanwhile write the solution in Documents (Markdown or LaTeX); it stays on this device.','Μέχρι τότε γράψε τη λύση στα Έγγραφα (Markdown ή LaTeX)· μένει μόνο σε αυτή τη συσκευή.','#docs'),
    NAV_STEP('Choose the route your solution will take later: Settings → Contribution (an approved maintainer, or the relay without a GitHub account).','Διάλεξε από τώρα τη διαδρομή που θα πάρει: Ρυθμίσεις → Συνεισφορά (εγκεκριμένος maintainer ή relay χωρίς λογαριασμό GitHub).','#settings-open'),
    NAV_STEP('The Git workflow for solutions (branch, review, two independent checks) is explained in Search → guide “Contribute a solution through Git”.','Η ροή Git για λύσεις (branch, έλεγχος, δύο ανεξάρτητοι έλεγχοι) εξηγείται στην Αναζήτηση → οδηγός «Συνεισφορά λύσης μέσω Git».','#discovery-launch')],
    action:{label:{en:'Open the GitHub workflow',el:'Άνοιγμα της Ροής GitHub'},run:()=>workspaceOpen('github')}});
navigatorGuide({id:'favorites',cues:['αγαπημ','favo','αστερ','star'],title:{en:'Favourite courses',el:'Αγαπημένα μαθήματα'},steps:[
    NAV_STEP('Beside each course in the list or the map on the left press ☆ (it shows when you point at the course or reach it with Tab); it becomes ★.','Δίπλα σε κάθε μάθημα στη λίστα ή στον χάρτη αριστερά πάτα ☆ (φαίνεται όταν δείξεις το μάθημα ή φτάσεις σε αυτό με Tab)· γίνεται ★.','#courses'),
    NAV_STEP('A course page has the same star at its top; both are one setting.','Η σελίδα ενός μαθήματος έχει το ίδιο αστέρι πάνω πάνω· είναι μία ρύθμιση.','.course-favorite'),
    NAV_STEP('To see only favourites press «★ Favourites» above the list (or ask me “show my favourites”).','Για να βλέπεις μόνο τα αγαπημένα πάτα «★ Αγαπημένα» πάνω από τη λίστα (ή πες μου «δείξε τα αγαπημένα μου»).','#cm-fav'),
    NAV_STEP('Or just tell me: “add linear algebra to my favourites” and press “Do it”.','Ή απλώς πες μου: «βάλε τη γραμμική άλγεβρα στα αγαπημένα» και πάτα «Κάνε το».','#navigator-input')]});
navigatorGuide({id:'exams',cues:['θεμα','εξετα','exam','past','παλι'],title:{en:'Finding past exams',el:'Πώς βρίσκω παλιά θέματα'},steps:[
    NAV_STEP('Search with Ctrl+K and choose the filter “Exams”, or ask me e.g. “past exams of signals 2024”.','Αναζήτησε με Ctrl+K και φίλτρο «Εξετάσεις», ή ρώτα με π.χ. «παλιά θέματα σήματα 2024».','#discovery-launch'),
    NAV_STEP('On a course page the matrix shows every year and period with exams and files; the filters narrow the table.','Στη σελίδα ενός μαθήματος ο πίνακας δείχνει κάθε έτος και περίοδο με εξετάσεις και αρχεία· τα φίλτρα περιορίζουν τον πίνακα.','.panel .filters'),
    NAV_STEP('A PDF of the course opens with “Preview”, in its own view that you can move to another window.','Ένα PDF του μαθήματος ανοίγει με «Προεπισκόπηση», σε δικό του view που μεταφέρεται και σε άλλο παράθυρο.')]});
navigatorGuide({id:'windows',cues:['παραθυρ','window','οθον','screen','detach','μεταφ','drag','συρ','tab','καρτελ'],title:{en:'Views, tabs and windows',el:'Views, καρτέλες και παράθυρα'},steps:[
    NAV_STEP('Every view has a ⠿ handle: drag it to an edge to dock it, onto another title to make a tab, or outside the app for a real window.','Κάθε view έχει λαβή ⠿: σύρε τη σε άκρη για docking, πάνω σε άλλον τίτλο για καρτέλα ή έξω από την εφαρμογή για πραγματικό παράθυρο.','.dock-grip'),
    NAV_STEP('⧉ opens the view in a separate window (on a second screen when the browser allows it).','Το ⧉ ανοίγει το view σε ξεχωριστό παράθυρο (σε δεύτερη οθόνη όταν το επιτρέπει ο browser).','[data-dock-action="detach"]'),
    NAV_STEP('Layout menu → “All to default positions” brings every view and window back; or ask me “close all windows”.','Μενού διάταξης → «Όλα στη θέση τους» επαναφέρει όλα τα views και τα παράθυρα· ή πες μου «κλείσε όλα τα παράθυρα».','#view-menu')]});
navigatorGuide({id:'planner',cues:['planner','προγραμματ','σημειωσ','note','εργασι','task','πλανο'],title:{en:'The private planner',el:'Ο ιδιωτικός planner'},steps:[
    NAV_STEP('Planner opens your private schedule, study plan, notes and favourites; everything stays on this device.','Ο planner ανοίγει το ιδιωτικό σου πρόγραμμα εξετάσεων, πλάνο μελέτης, σημειώσεις και αγαπημένα· όλα μένουν στη συσκευή.','#planner'),
    NAV_STEP('Unsaved changes are kept after a crash or restart when Settings → Planner allows it (on by default).','Οι μη αποθηκευμένες αλλαγές διατηρούνται μετά από κατάρρευση ή επανεκκίνηση όταν το επιτρέπουν οι Ρυθμίσεις → Planner (ενεργό από προεπιλογή).','#settings-open')],
    action:{label:{en:'Open the planner',el:'Άνοιγμα planner'},run:()=>workspaceOpen('planner')}});
navigatorGuide({id:'settings',cues:['ρυθμισ','setting','ομαδοπ','group','ετοσ','year','εξαμην','semester'],title:{en:'Settings',el:'Ρυθμίσεις'},steps:[
    NAV_STEP('⚙ Settings holds the course list (grouping, favourites), the planner drafts, the Forum address, contribution and experimental options.','Οι ⚙ Ρυθμίσεις έχουν τη λίστα μαθημάτων (ομαδοποίηση, αγαπημένα), τα προσχέδια του planner, το Forum, τη συνεισφορά και τα πειραματικά.','#settings-open')],
    action:{label:{en:'Open Settings',el:'Άνοιγμα ρυθμίσεων'},run:()=>settingsOpen()}});
navigatorGuide({id:'forum',cues:['forum','φορουμ','συζητησ','discussion'],title:{en:'Forum discussions',el:'Συζητήσεις στο Forum'},steps:[
    NAV_STEP('Set the Forum address (and its search address with {q}) in Settings → Forum.','Όρισε τη διεύθυνση του Forum (και τη διεύθυνση αναζήτησης με {q}) στις Ρυθμίσεις → Forum.','#settings-open'),
    NAV_STEP('The Forum view lists your courses with their discussion links; links open in your browser, where you are signed in.','Το view Forum δείχνει τα μαθήματά σου με τους συνδέσμους συζήτησης· ανοίγουν στον browser σου, όπου είσαι συνδεδεμένος.','#forum'),
    NAV_STEP('DesMou does not read, index or post to the Forum.','Το DesMou δεν διαβάζει, δεν ευρετηριάζει και δεν δημοσιεύει στο Forum.')],
    action:{label:{en:'Open the Forum view',el:'Άνοιγμα view Forum'},run:()=>workspaceOpen('forum')}});
navigatorGuide({id:'language',cues:['γλωσσ','language','αγγλικ','english','ελληνικ','greek'],title:{en:'Language',el:'Γλώσσα'},steps:[
    NAV_STEP('The language selector is at the top right; the whole app switches at once.','Η επιλογή γλώσσας είναι πάνω δεξιά· όλη η εφαρμογή αλλάζει αμέσως.','#lang')]});
navigatorGuide({id:'search',cues:['αναζητ','search','βρισκ','find','ψαχν'],title:{en:'Searching',el:'Αναζήτηση'},steps:[
    NAV_STEP('Ctrl+K searches courses, exams, files and guides; the last row asks me instead.','Το Ctrl+K ψάχνει μαθήματα, εξετάσεις, αρχεία και οδηγούς· η τελευταία γραμμή ρωτάει εμένα.','#discovery-launch'),
    NAV_STEP('Ask me “find convolution in my solutions”: I search the text of your documents, your files, the Inbox and your notes on this device, in Greek, without accents or in greeklish (“synelixi”), and open a document at the matching line.','Ρώτα με «ψάξε συνέλιξη στις λύσεις μου»: ψάχνω στο κείμενο των εγγράφων σου, στα αρχεία σου, στα Εισερχόμενα και στις σημειώσεις σου σε αυτή τη συσκευή, με ή χωρίς τόνους ή σε greeklish («synelixi»), και ανοίγω το έγγραφο στη γραμμή που ταιριάζει.','#navigator-input'),
    NAV_STEP('Documents → “Search your documents” does the same for your documents only.','Τα Έγγραφα → «Αναζήτηση στα έγγραφά σου» κάνει το ίδιο μόνο για τα έγγραφά σου.','#docs'),
    NAV_STEP('The search box on the left filters the course list.','Το πεδίο αναζήτησης αριστερά φιλτράρει τη λίστα μαθημάτων.','#query')]});
navigatorGuide({id:'statement',cues:['εκφωνησ','statement','ορισ','οριζ','βαζ','pdf'],title:{en:'The statement of a solution',el:'Η εκφώνηση μιας λύσης'},steps:[
    NAV_STEP('In the editor, “Statement…” lists the PDFs of the course (local cache and your files); choosing one opens it beside the editor and keeps it as the statement.','Στον editor, το «Εκφώνηση…» δείχνει τα PDF του μαθήματος (τοπική cache και τα αρχεία σου)· όποιο διαλέξεις ανοίγει δίπλα στον editor και μένει ως εκφώνηση.','[data-docs-statement]'),
    NAV_STEP('A PDF in the Inbox: “Statement of a solution…”, choose the solution, “Use as statement”. DesMou keeps a private copy, so the statement stays even after you discard the Inbox file.','Ένα PDF στα Εισερχόμενα: «Εκφώνηση λύσης…», διάλεξε τη λύση, «Ορισμός ως εκφώνηση». Το DesMou κρατά ιδιωτικό αντίγραφο, οπότε η εκφώνηση μένει ακόμη κι αν απορρίψεις το αρχείο από τα Εισερχόμενα.','#inbox'),
    NAV_STEP('Or ask me “use the latest pdf as the statement” while the solution is open.','Ή πες μου «βάλε το τελευταίο pdf ως εκφώνηση» ενώ η λύση είναι ανοιχτή.','#navigator-input')]});

// ---------------------------------------------------------------- corrections (USER D216)
// A word of the request is read as a word of the real vocabulary: the commands and features
// below, the words of the course titles and the stop words ("Μήπως εννοείς …;"). Words are
// compared on the Latin skeleton (D174), so accents, ι/η/υ/ει/οι, ο/ω, ε/αι, double letters and
// greeklish are not errors: a word with the whole skeleton of a command or stop word is that word
// ("βοηθία", "κε"); a word nothing understands is the nearest one by edits (a missing, extra,
// wrong or swapped letter; two in a word of 8 or more letters). A course title's word is never
// changed, so D174's title-first reading is the same. The corrected request is answered when its
// intent scores at least as high as the request as written, and the answer says so (greeklish
// read as its Greek word is not reported).
const NAV_VOCAB=('άνοιξε άνοιγμα κλείσε δείξε θέματα θέμα εξετάσεις εξέταση εξεταστική εξετάσεων αγαπημένα αγαπημένο εισερχόμενα έγγραφα έγγραφο ρυθμίσεις βοήθεια '
    +'πρόγραμμα προγράμματος χάρτης χάρτη μαθήματα μαθημάτων μάθημα οργάνωση μεταγλώττισε μεταγλώττιση μετατροπή εκτύπωση διπλωματική εξίσωση εξισώσεις πίνακα '
    +'πίνακας αντικατάσταση εύρεση κινητό αρχεία αρχείο λύση λύσεις σημειώσεις παλιά επόμενες ανεβάζω ανέβασμα κατέβασα εκφώνηση εξώφυλλο παράθυρα παράθυρο '
    +'αναζήτηση ψάξε βρες γλώσσα αγγλικά ελληνικά φάκελος φάκελο επισύναψη σχόλια εικόνες εκτελέσιμο πρότυπο αρχική ροή ροές εξάμηνο εξαμήνου ψευδώνυμο '
    +'planner markdown latex pdf chat discord forum github navigator html docx word synctex inbox settings help open close exams favourites favorites '
    +'documents print thesis equation table replace find search phone mobile compile convert files solution upload download window windows language '
    +'folder comments executable template').split(' ');
const NAV_VOCAB_EXTRA=[],NAV_CUES_EXTRA=[];
// Modules add their own words (feature names, read as corrections) and cues (understood words).
function navigatorVocabulary(words,cues=[]){for(const w of words)if(typeof w==='string'&&w)NAV_VOCAB_EXTRA.push(w);for(const c of cues)if(typeof c==='string'&&c)NAV_CUES_EXTRA.push(c);navVocabCache=null;}
const navKeysOf=t=>navIsGreek(t)?[navLemma(navSkelOf(t))]:navLetters(t)?[...new Set(navLatinVariants(t).map(navLemma))]:[t];
const navFullOf=t=>navIsGreek(t)?[navSkelOf(t)]:navLetters(t)?navLatinVariants(t):[t];
let navVocabCache=null;
function navVocabIndex(){
    const courses=(typeof data!=='undefined'&&data?.courses)||[];
    if(navVocabCache?.courses===courses&&navVocabCache.guides===NAV_GUIDES.length)return navVocabCache;
    const byKey=new Map(),byFirst=new Map(),titleKeys=new Set();
    // A command word wins a key over a title word; the first word of a kind keeps its key.
    const fulls=new Map();
    const add=(surface,kind)=>{const t=navNorm(surface);if(!t||t.includes(' '))return;for(const k of navKeysOf(t))if(k&&(!byKey.has(k)||kind==='cmd'&&byKey.get(k).kind!=='cmd'))byKey.set(k,{word:surface,kind,key:k});
        for(const f of navFullOf(t))if(f.length>=3&&(!fulls.has(f)||kind==='cmd'&&fulls.get(f).kind!=='cmd'))fulls.set(f,{word:surface,kind,full:f});};
    for(const w of [...NAV_VOCAB,...NAV_VOCAB_EXTRA])add(w.toLowerCase(),'cmd');
    for(const c of courses)for(const name of new Set([c.title,...(c.titles||[])]))for(const w of String(name).split(/[\s()\-–,.:;/&]+/)){
        const t=navNorm(w);if(!t||navWordKind(t,true).kind!=='word')continue;for(const k of navKeysOf(t))titleKeys.add(k);for(const f of navFullOf(t))titleKeys.add('='+f);add(w.toLowerCase(),'title');}
    // Edit distance is measured on whole skeletons ("θεμτα"/"θέματα": one letter), by first letter.
    for(const e of fulls.values()){let list=byFirst.get(e.full[0]);if(!list)byFirst.set(e.full[0],list=[]);list.push(e);}
    // The whole skeleton of a command or stop word: the same sound written otherwise ("βοηθία",
    // "άνιξε", "κε", "markdwon") is that word; another ending ("φακέλους") is not this.
    const byFull=new Map(),full=(w,kind)=>{const t=navNorm(w);if(!t||t.includes(' '))return;for(const f of navIsGreek(t)?[navSkelOf(t)]:navLetters(t)?navLatinVariants(t):[t])if(!byFull.has(f))byFull.set(f,{word:w,kind});};
    for(const w of [...NAV_VOCAB,...NAV_VOCAB_EXTRA])full(w.toLowerCase(),'cmd');for(const w of NAV_STOP)if(navIsGreek(w))full(w,'stop');
    // Every cue of the Navigator, its guides and its modules: a word that starts with one is understood.
    const cues=new Set();const cue=c=>{for(const x of [].concat(c))for(const p of navCue(String(x)).split(' '))if(p.length>=2)cues.add(p);};
    for(const list of Object.values(NAV_CUE))list.forEach(cue);for(const [,list] of NAV_VIEWS)list.forEach(cue);NAV_FUNCTION_WORDS.forEach(cue);
    for(const [from] of NAV_TOPICS)cue(from);for(const g of NAV_GUIDES)(g.cues||[]).forEach(cue);NAV_CUES_EXTRA.forEach(cue);
    const cueList=[...cues],cueSkels=cueList.filter(navIsGreek).map(navSkelOf);
    return navVocabCache={courses,guides:NAV_GUIDES.length,byKey,byFirst,byFull,titleKeys,cueList,cueSkels};
}
function navKnown(t,v){
    if(t.length<2||/^[0-9]/.test(t)||NAV_MARKS[t]||navStopAny(t))return true;
    if(v.cueList.some(c=>t.startsWith(c)))return true;
    if(navLetters(t)){const vs=navLatinVariants(t);if(v.cueSkels.some(s=>s.length>=4?vs.some(x=>x.startsWith(s)):s.length===3&&vs.includes(s)))return true;}
    return navKeysOf(t).some(k=>v.titleKeys.has(k));
}
// Damerau–Levenshtein (optimal string alignment) with a bound; Infinity past it.
function navEdits(a,b,max){
    if(Math.abs(a.length-b.length)>max)return Infinity;
    let p2=null,p=Array.from({length:b.length+1},(_,j)=>j);
    for(let i=1;i<=a.length;i++){const c=[i];let low=i;
        for(let j=1;j<=b.length;j++){let d=Math.min(p[j]+1,c[j-1]+1,p[j-1]+(a[i-1]===b[j-1]?0:1));
            if(p2&&i>1&&j>1&&a[i-1]===b[j-2]&&a[i-2]===b[j-1])d=Math.min(d,p2[j-2]+1);c[j]=d;if(d<low)low=d;}
        if(low>max)return Infinity;p2=p;p=c;}
    return p[b.length]<=max?p[b.length]:Infinity;
}
// The nearest vocabulary word of a word nothing understands, or null: the same key (another
// ending of a command word), else the fewest edits of its whole skeleton (1 up to 7 letters, 2
// from 8; a word of 3 letters only by two swapped letters, "pfd" → "pdf").
function navNearest(t,v){
    const keys=navKeysOf(t);
    for(const k of keys){const hit=v.byKey.get(k);if(hit&&hit.kind==='cmd')return {...hit,edits:0};}
    let best=null;
    for(const f of navFullOf(t)){
        if(f.length<3)continue;
        const max=f.length>=8?2:1;
        for(const e of v.byFirst.get(f[0])||[]){
            const d=f.length===3||e.full.length===3?(f.length===e.full.length&&navEdits(f,e.full,1)===1&&[...f].sort().join('')===[...e.full].sort().join('')?1:Infinity):navEdits(f,e.full,max);
            if(d===Infinity)continue;
            // Fewest edits, then a command word before a title word, then the closest length.
            const rank=[d,e.kind==='cmd'?0:1,Math.abs(e.full.length-f.length)];
            if(!best||(rank[0]-best.rank[0]||rank[1]-best.rank[1]||rank[2]-best.rank[2])<0)best={...e,edits:d,rank};
        }
    }
    return best;
}
// The request with every word nothing understands replaced by its nearest word; null if none.
function navCorrect(raw){
    const v=navVocabIndex(),fix=new Map(),words=[];
    for(const t of new Set(navTokens(raw).slice(0,40))){
        if(fix.size>=8)break;
        if(t.length<2||/^[0-9]/.test(t)||NAV_MARKS[t]||navStopAny(t))continue;
        // D174: a title word is read as it is (its whole skeleton, or its key when that is 4+ letters).
        const keys=navKeysOf(t);if(keys.some(k=>k.length>=4&&v.titleKeys.has(k))||navFullOf(t).some(f=>v.titleKeys.has('='+f)))continue;
        const same=(navIsGreek(t)?[navSkelOf(t)]:navLetters(t)?navLatinVariants(t):[t]).map(f=>v.byFull.get(f)).find(Boolean);
        const near=same?{...same,edits:0}:navKnown(t,v)?null:navNearest(t,v);if(!near||navNorm(near.word)===t)continue;
        // A Latin word read as its Greek word with no edit is greeklish, not an error: no "Did you mean".
        fix.set(t,near.word);words.push([t,near.word,near.edits,near.edits===0&&navLetters(t)&&navIsGreek(navNorm(near.word))]);
    }
    if(!fix.size)return null;
    const text=String(raw).slice(0,500).replace(/[\p{L}\p{N}]+/gu,m=>fix.get(navNorm(m))??m);
    return {text,words};
}
// D221 (OPT-050): a loaded catalogue's indexes are built in idle time, in three pieces (course
// words, title words, the vocabulary), so that the first question does not wait for them. A
// newer catalogue stops the older one's pieces; the answers are the same with or without it.
let navWarmFor=null;
const navWarmSteps=()=>[()=>navCourseIndex(),()=>navTitleIndex(navCourseIndex()),()=>navVocabIndex()];
function navWarm(){
    const courses=(typeof data!=='undefined'&&data?.courses)||[];if(!courses.length||navWarmFor===courses)return;navWarmFor=courses;
    const idle=typeof requestIdleCallback==='function'?f=>requestIdleCallback(f,{timeout:4000}):f=>setTimeout(f,300);
    const steps=navWarmSteps(),next=()=>{if(navWarmFor!==((typeof data!=='undefined'&&data?.courses)||[]))return;const s=steps.shift();if(!s)return;try{s();}catch{}if(steps.length)idle(next);};
    idle(next);
}
// Next steps after an answer (D216): modules register (q, intent, answer, view) -> [{label, ask}].
const NAV_NEXT=[];
function navigatorNext(fn){NAV_NEXT.push(fn);}
// D222: one optional reader by meaning (an installed local model): {on() -> bool, answer(q) -> Promise<answer|null>}.
let NAV_SEMANTIC=null;
function navigatorSemantic(hook){NAV_SEMANTIC=hook;}
// The model proposes what the rules already answer: nothing to add.
function navSameTarget(a,b){return !!(a.feature&&a.feature===b.feature||a.guide&&a.guide===b.guide||a.course&&(b.items||[]).some(i=>i.label===a.course));}
function navCurrentView(){
    const tabs=typeof dockTabs==='function'?dockTabs():[];
    const t=tabs.find(v=>v.id===dockFocus&&v.kind!=='navigator')||groups.map(g=>tabs.find(v=>v.id===g.active&&v.kind!=='navigator')).find(Boolean);
    return t?.kind||null;
}

// ---------------------------------------------------------------- answering
function navChips(){return lang==='el'?['Βάλε τη γραμμική άλγεβρα στα αγαπημένα','Δείξε τα αγαπημένα μου','Παλιά θέματα σήματα και συστήματα','Οι λύσεις μου','Τι κατέβασα;','Πώς ανεβάζω μια λύση;','Κλείσε όλα τα παράθυρα','Ψάξε στις σημειώσεις μου']:['Add linear algebra to my favourites','Show my favourites','Past exams of signals and systems','My solutions','What did I download?','How do I upload a solution?','Close all windows','Search my notes'];}
// The best intent for a request; ties keep registry order. Returns {intent, q, answer}.
// C5. Keep handles, punctuation and spelling intact. Explicit message searches
// must never be corrected into a course command or handed to the optional model.
function navChatQuery(raw){
    const text=String(raw??'').trim().normalize('NFC');
    const m=/^(?:(?:search|find|ψ[αά]ξε|βρ[εέ][σς]|αναζ[ηή]τηση)\s+(?:(?:in|the|στο|στα|στον|το|τα)\s+)*(?:chat(?:\s+messages)?|messages|τσατ|μην[υύ]ματα)(?:\s+(?:for|about|για))?(?=\s|:|$)\s*:?|(?:chat|messages|τσατ|μην[υύ]ματα)\s*:)\s*/iu.exec(text);
    return m ? text.slice(m[0].length).trim() : null;
}

async function navChatResults(query){
    const el=lang==='el';
    if(!query)return {text:el?'Γράψε «ψάξε στο chat» και τις λέξεις που θυμάσαι.':'Type “search chat” followed by the words you remember.',items:[]};
    if([...query].length>100)return {text:el?'Χρησιμοποίησε έως 100 χαρακτήρες.':'Use up to 100 characters.',items:[]};
    const terms=chatSearchTerms(query);
    const {messages,more}=await api('/api/chat/search',{q:query,ch:null,limit:12});
    if(!messages.length)return {text:cw('searchNone'),items:[]};
    if(!chat.state)await chatLoad();
    const items=messages.map(m=>{
        const channel=chatChannel(m.ch),snippet=chatSnippet(m.text,terms,156);
        return {label:chatProfile(m.author).name+' · '+(channel?chatChannelName(channel):m.ch),
            detail:chatDayLabel(m.at)+' '+chatClock(m.at),snippet,marks:chatMarkRanges(snippet,terms),
            actions:[navAction(cw('open'),()=>chatGoto(m.ch,m.id))]};
    });
    return {text:more?cw('searchMore',{n:items.length}):cw('searchMessages'),items};
}

// USER D216: the request as written, then, if a word was not understood, the corrected request
// when its intent scores higher; then the next steps. `exact` answers the words as written.
function navigatorAnswer(raw,exact=false){
    const query=navChatQuery(raw);
    if(query!==null)return {intent:'chat_messages',q:navParse(raw),score:1,
        answer:{text:nw('searching'),items:[],pending:navChatResults(query)}};
    let r=navAnswerAs(raw);
    if(!exact){const fix=navCorrect(raw);if(fix){const c=navAnswerAs(fix.text);if(c.score>0&&c.score>=r.score){if(fix.words.some(w=>!w[3]))c.answer={...c.answer,corrected:{from:String(raw).slice(0,500),to:fix.text,words:fix.words}};r=c;}}}
    // D222: with a model chosen (web/navmodel.js), a request the rules did not understand is read by its meaning
    // (the model's answer replaces the fallback); a weak answer of the rules (a score under 0.78, or a search)
    // stays, and the model's nearest targets are added under it as "maybe you mean", never in its place.
    if(r.intent==='fallback'&&NAV_SEMANTIC?.on()){const old=r.answer,rest=()=>old.pending||old;r={...r,answer:{text:nw('searching'),items:[],pending:NAV_SEMANTIC.answer(r.q).then(a=>a||rest(),rest)}};}
    else if((r.score<0.78||r.intent==='search')&&NAV_SEMANTIC?.on())r={...r,answer:{...r.answer,suggest:NAV_SEMANTIC.answer(r.q).then(a=>a&&!navSameTarget(a,r.answer)?a:null,()=>null)}};
    if(NAV_NEXT.length){const view=navCurrentView(),next=[];for(const fn of NAV_NEXT)try{next.push(...fn(r.q,r.intent,r.answer,view));}catch{}
        if(next.length)r.answer={...r.answer,next:next.slice(0,3)};}
    return r;
}
function navAnswerAs(raw){
    const q=navParse(raw);
    let best=null,score=0;for(const i of NAV_INTENTS){const s=i.score(q);if(s>score){best=i;score=s;}}
    if(!best){
        const hits=typeof Discovery!=='undefined'?Discovery.search(data,q.raw,lang,'all').slice(0,6):[];
        const lexical=hits.length?{text:nw('none'),items:hits.map(h=>({label:h.title,detail:h.detail||'',actions:[navAction(nw('open'),()=>discoveryRoute(h))]}))}:{text:nw('nothing'),items:[],chips:navChips()};
        // T007 slice 2: words that no intent understood are searched in the local index
        // (documents, files, notes, public catalogue); the lexical answer stays the fallback.
        if(!q.content.length&&!q.year)return {intent:'fallback',q,answer:lexical,score:0};
        const pending=navSearch(q).then(a=>a.items?.length?a:{...lexical,chips:a.chips?.length&&a.chips[0].ask?a.chips:lexical.chips},()=>lexical);
        return {intent:'fallback',q,answer:{text:nw('searching'),items:[],pending},score:0};
    }
    return {intent:best.id,q,answer:best.answer(q),score};
}
function discoveryRoute(h){if(h.kind==='course')workspaceOpen('course',h.id);else if(h.kind==='exam'){const e=data.exams.find(x=>x.observation_id===h.id);if(e)dockOpen('course',e.course_id,{year:String(e.year),period:e.period||''});}else if(h.kind==='artifact'){const a=data.artifacts.find(x=>x.artifact_id===h.id);if(a)workspaceOpen('document',{snapshot:data.snapshot,path:a.path,blob:a.blob});}else if(h.kind==='guide')workspaceOpen('help');}

// ---------------------------------------------------------------- view
function navigatorPanel(panel,t){
    const s=t.navigator||(t.navigator={log:[],draft:''});
    // D443: the globe in place of the conversation or beside it (Settings ▸ Navigator; web/globe.js); a question asked from elsewhere shows the conversation
    const mode=typeof globeMode==='function'?globeMode():'off';let host=panel;
    if(mode!=='off'&&typeof globePanel==='function'){if(navPendingAsk&&mode==='instead')(t.globe||(t.globe={chat:false,ring:true})).chat=true;host=globePanel(panel,t,mode);if(!host){s.panel=null;return;}}
    s.panel=host;navigatorDraw(s);
    if(navPendingAsk){const q=navPendingAsk;navPendingAsk=null;navAskIn(s,q);}
}
// ---------------------------------------------------------------- D346: the Navigator in a pop-up
// USER 14:44: «ο Navigator να είναι και αναδυόμενο παράθυρο, να ρωτάμε εύκολα». The same Navigator (the same rules, the same answers, the same
// model), in a card beside the page: opened from the compass in the header or the round button at the corner, the cursor already in the
// question, Escape closes it. Its questions are its own; «↗» opens them as the Navigator's view.
const navPop={state:{log:[],draft:'',panel:null},box:null,fab:null,back:null,place:{mode:'float',x:null,y:null,w:27},drag:null,grip:null,frame:0,zoom:1};
function navPopWords(){return lang==='el'?{ask:'Ρώτα το Navigator',title:'Navigator',expand:'Άνοιγμα ως προβολή',close:'Κλείσιμο',left:'Στερέωση αριστερά, δίπλα στο περιεχόμενο',right:'Στερέωση δεξιά, δίπλα στο περιεχόμενο',float:'Αιωρούμενο: σύρε την κεφαλίδα όπου θέλεις',grip:'Αλλαγή πλάτους (βέλη αριστερά και δεξιά)',place:'Θέση του Navigator',settings:'Μέγεθος γραμμάτων',zoom:'Γράμματα του Navigator',smaller:'Μικρότερα (zoom out)',larger:'Μεγαλύτερα (zoom in)',reset:'Επαναφορά στο 100 %',app:'Γράμματα όλης της εφαρμογής'}:{ask:'Ask the Navigator',title:'Navigator',expand:'Open as a view',close:'Close',left:'Dock on the left, beside the content',right:'Dock on the right, beside the content',float:'Floating: drag the head anywhere',grip:'Change the width (left and right arrows)',place:'Where the Navigator sits',settings:'Text size',zoom:'Navigator text',smaller:'Smaller (zoom out)',larger:'Larger (zoom in)',reset:'Back to 100 %',app:'Text of the whole app'};}
// ---------------------------------------------------------------- D365: the pop-up moves, docks to the left or right of the content and follows the text size
// USER 20:26: «ο navigator να μπορεί να μετακινείται με κλικ και να μεταφέρεται, και επίσης να μπορεί να πηγαίνει δεξιά ή αριστερά και να
// ενσωματώνεται σε μέρος της εφαρμογής, καθολικά να αλλάζουν τα μεγέθη του font size». Three places: floating (the head is dragged anywhere in the
// window), docked left or docked right of the content (the content makes room, nothing is covered). Letting the head go near the content's edge docks
// it, dragging a docked one away floats it; three buttons in the head do the same without a pointer, and a grip changes the docked width (arrows too).
// The place is private to this browser (localStorage); the widths are in rem, so the Navigator follows Settings ▸ Text size like the rest.
const NAV_PLACE_KEY='desmou.navigator.place',NAV_REM={min:20,max:44,def:27},NAV_EDGE=80,NAV_DRAG=6,NAV_NARROW=720,NAV_CONTENT_REM=22; // the content keeps at least 22 rem beside a docked box
// A stored or proposed place made safe: one of three modes, the width inside its limits (rem), a floating place inside the window with its head reachable.
function navPlaceClean(raw,view){
    const r=raw&&typeof raw==='object'?raw:{},mode=r.mode==='left'||r.mode==='right'?r.mode:'float';
    const w=typeof r.w==='number'&&Number.isFinite(r.w)?Math.min(NAV_REM.max,Math.max(NAV_REM.min,r.w)):NAV_REM.def;
    let x=typeof r.x==='number'&&Number.isFinite(r.x)?r.x:null,y=typeof r.y==='number'&&Number.isFinite(r.y)?r.y:null;
    if(mode!=='float'||x===null||y===null){x=null;y=null;}
    else if(view){x=Math.round(Math.min(Math.max(0,x),Math.max(0,view.vw-Math.min(view.bw,view.vw))));y=Math.round(Math.min(Math.max(0,y),Math.max(0,view.vh-Math.min(view.bh,view.vh))));}
    return {mode,x,y,w:Math.round(w*10)/10};
}
// The edge a dragged head is let go at: within `edge` pixels of the content's left or right side (the nearer one when both).
function navZoneAt(x,left,right,edge){const l=x-left,r=right-x;if(l>edge&&r>edge)return '';return l<=r?'left':'right';}
// D385 (USER 07/12/2026 20:20, «στον navigator να υπάρχει ρυθμίσεις που αλλάζει το font size κλπ να μπορεί να κάνει zoom out»): the Navigator's own zoom,
// 80 % to 150 %, on the content only (CSS zoom, so what is written in rem follows too); private to this browser like its place. The size of the whole app
// stays Settings ▸ Text size, and the same choice is offered beside it.
const NAV_ZOOM_KEY='desmou.navigator.zoom',NAV_ZOOMS=[0.8,0.9,1,1.1,1.25,1.4,1.5];
function navZoomClean(z){return NAV_ZOOMS.includes(z)?z:1;}
function navZoomLoad(){try{return navZoomClean(JSON.parse(localStorage.getItem(NAV_ZOOM_KEY)||'1'));}catch{return 1;}}
function navZoomSave(z){try{localStorage.setItem(NAV_ZOOM_KEY,JSON.stringify(z));}catch{}}
// The next zoom in a direction (-1, +1) or 0 for 100 %: steps along NAV_ZOOMS, held at its ends.
function navZoomStep(z,dir){const i=NAV_ZOOMS.indexOf(navZoomClean(z));return dir===0?1:NAV_ZOOMS[Math.min(NAV_ZOOMS.length-1,Math.max(0,i+dir))];}
function navZoomApply(){
    const box=navPop.box;if(!box)return;
    box.style.setProperty('--k-nav-zoom',String(navPop.zoom));
    const out=box.querySelector('[data-nav-zoom-value]');if(out)out.textContent=Math.round(navPop.zoom*100)+' %';
    const less=box.querySelector('[data-nav-zoom="-1"]'),more=box.querySelector('[data-nav-zoom="1"]');
    if(less)less.disabled=navPop.zoom<=NAV_ZOOMS[0];if(more)more.disabled=navPop.zoom>=NAV_ZOOMS[NAV_ZOOMS.length-1];
    const app=box.querySelector('[data-nav-app-size]');if(app&&typeof settingsValue!=='undefined'&&settingsValue?.workspace)app.value=settingsValue.workspace.text_size||'normal';
}
function navZoomSet(dir){navPop.zoom=navZoomStep(navPop.zoom,dir);navZoomSave(navPop.zoom);navZoomApply();}
function navPlaceLoad(){try{return JSON.parse(localStorage.getItem(NAV_PLACE_KEY)||'null');}catch{return null;}}
function navPlaceSave(p){try{localStorage.setItem(NAV_PLACE_KEY,JSON.stringify({mode:p.mode,x:p.x,y:p.y,w:p.w}));}catch{}}
function navPopMain(){return document.querySelector('.layout>main');}
function navPopRem(){return parseFloat(getComputedStyle(document.documentElement).fontSize)||16;}
// The width the content has with no box beside it, in px (a docked box's margin is added back).
function navPopRoom(){const m=navPopMain();if(!m)return 0;const root=document.documentElement;return m.getBoundingClientRect().width+(root.dataset.navDock?(parseFloat(root.style.getPropertyValue('--k-nav-w'))||0)*navPopRem():0);} // the margin that is applied now, not the one about to be
// Is there room to dock? A narrow window, or a content that would be left narrower than NAV_CONTENT_REM, has none: the box floats (its place is kept for when there is).
function navPopWide(){return typeof window!=='undefined'&&window.innerWidth>=NAV_NARROW&&navPopRoom()-navPop.place.w*navPopRem()>=NAV_CONTENT_REM*navPopRem();}
// The widest a docked box may be, in rem: the content keeps its room.
function navPopMaxRem(){return Math.max(NAV_REM.min,Math.min(NAV_REM.max,navPopRoom()/navPopRem()-NAV_CONTENT_REM));}
// Put the box where the place says. Docked: beside the content (the page's <main> gives the room through html[data-nav-dock]; the box is fixed over
// that room, measured from <main>); floating: where it was let go, or at the corner.
function navPopApply(){
    const box=navPop.box;if(!box)return;
    const root=document.documentElement,p=navPop.place,docked=p.mode!=='float'&&navPopWide()&&!box.hidden,mode=docked?p.mode:'float',bs=box.style;
    box.dataset.place=mode;
    root.style.setProperty('--k-nav-w',p.w+'rem');
    if(docked)root.dataset.navDock=p.mode;else delete root.dataset.navDock;
    if(docked){
        const m=navPopMain(),r=m?m.getBoundingClientRect():null;
        if(r){bs.left=Math.round(p.mode==='left'?r.left-box.offsetWidth:r.right)+'px';bs.top=Math.round(r.top)+'px';bs.height=Math.round(r.height)+'px';bs.right='auto';bs.bottom='auto';}
    }else{
        bs.height='';
        if(p.x!==null&&p.y!==null){const c=navPlaceClean({mode:'float',x:p.x,y:p.y,w:p.w},{vw:innerWidth,vh:innerHeight,bw:box.offsetWidth,bh:box.offsetHeight});bs.left=c.x+'px';bs.top=c.y+'px';bs.right='auto';bs.bottom='auto';}
        else{bs.left='';bs.top='';bs.right='';bs.bottom='';}
    }
    for(const b of box.querySelectorAll('[data-nav-place]'))b.setAttribute('aria-pressed',String(b.dataset.navPlace===mode));
    const grip=box.querySelector('.navigator-pop-grip');if(grip){grip.hidden=!docked;grip.setAttribute('aria-valuenow',String(Math.round(p.w)));}
}
function navPopRefresh(){if(navPop.frame||typeof requestAnimationFrame!=='function')return;navPop.frame=requestAnimationFrame(()=>{navPop.frame=0;if(navPop.box&&!navPop.box.hidden)navPopApply();});}
function navPopSet(mode){navPop.place=navPlaceClean({mode,x:null,y:null,w:navPop.place.w});navPlaceSave(navPop.place);navPopApply();navPop.box?.querySelector(`[data-nav-place="${mode}"]`)?.focus();}
// The landing area of an edge while a head is dragged: where the box would stand (a dashed frame, drawn by html[data-nav-zone]::after).
function navPopZone(side){
    const root=document.documentElement;
    if(!side){delete root.dataset.navZone;return;}
    const m=navPopMain(),r=m?m.getBoundingClientRect():null;if(!r)return;
    const w=navPop.place.w*navPopRem();
    root.style.setProperty('--k-nav-zx',Math.round(side==='left'?r.left:r.right-w)+'px');root.style.setProperty('--k-nav-zy',Math.round(r.top)+'px');
    root.style.setProperty('--k-nav-zw',Math.round(w)+'px');root.style.setProperty('--k-nav-zh',Math.round(r.height)+'px');
    root.dataset.navZone=side;
}
function navPopDragStart(e){
    const box=navPop.box;
    if(!box||e.target.closest('button')||(e.pointerType==='mouse'&&e.button!==0))return;
    const r=box.getBoundingClientRect();
    navPop.drag={id:e.pointerId,sx:e.clientX,sy:e.clientY,dx:e.clientX-r.left,dy:e.clientY-r.top,moved:false,zone:''};
    try{e.currentTarget.setPointerCapture(e.pointerId);}catch{}
}
function navPopDragMove(e){
    const d=navPop.drag,box=navPop.box;if(!d||e.pointerId!==d.id)return;
    if(!d.moved){
        if(Math.hypot(e.clientX-d.sx,e.clientY-d.sy)<NAV_DRAG)return;
        d.moved=true;box.classList.add('navigator-pop-dragging');
        if(navPop.place.mode!=='float'){navPop.place={...navPop.place,mode:'float',x:0,y:0};navPopApply();d.dx=Math.min(d.dx,Math.max(24,box.offsetWidth-24));} // leaves the dock: the content takes its room back
    }
    const c=navPlaceClean({mode:'float',x:e.clientX-d.dx,y:e.clientY-d.dy,w:navPop.place.w},{vw:innerWidth,vh:innerHeight,bw:box.offsetWidth,bh:box.offsetHeight});
    navPop.place={...navPop.place,mode:'float',x:c.x,y:c.y};navPopApply();
    const m=navPopMain(),r=m?m.getBoundingClientRect():null;
    d.zone=r&&navPopWide()?navZoneAt(e.clientX,r.left,r.right,NAV_EDGE):'';navPopZone(d.zone);
}
function navPopDragEnd(e){
    const d=navPop.drag;if(!d||(e&&e.pointerId!==d.id))return;
    navPop.drag=null;navPop.box.classList.remove('navigator-pop-dragging');navPopZone('');
    if(!d.moved)return;
    if(d.zone&&e&&e.type!=='pointercancel'){navPop.place=navPlaceClean({mode:d.zone,w:navPop.place.w});navPlaceSave(navPop.place);navPopApply();}
    else navPlaceSave(navPop.place);
}
// The grip on the docked side that faces the content: drag it, or press the arrow keys, to change the width (kept in rem).
function navGripMove(e){
    const g=navPop.grip;if(!g||e.pointerId!==g.id)return;
    const r=navPop.box.getBoundingClientRect(),x=e.clientX+g.off,px=navPop.place.mode==='left'?x-r.left:r.right-x; // g.off: where in the grip it was taken, so the edge does not jump
    navPop.place=navPlaceClean({...navPop.place,w:Math.min(px/navPopRem(),navPopMaxRem())});navPopApply();
}
function navGripEnd(e){if(!navPop.grip||(e&&e.pointerId!==navPop.grip.id))return;navPop.grip=null;navPlaceSave(navPop.place);}
function navGripKey(e){
    const dir=e.key==='ArrowRight'?1:e.key==='ArrowLeft'?-1:0;if(!dir)return;
    e.preventDefault();const grow=navPop.place.mode==='left'?dir:-dir;
    navPop.place=navPlaceClean({...navPop.place,w:Math.min(navPop.place.w+grow,Math.max(navPop.place.w,navPopMaxRem()))});navPlaceSave(navPop.place);navPopApply();
}

function navPopMake(){
    const w=navPopWords(),box=node('div');box.id='navigator-pop';box.className='navigator-pop';box.setAttribute('role','dialog');box.setAttribute('aria-label',w.title);box.hidden=true;
    const head=node('div');head.className='navigator-pop-head';
    const ico=typeof shellIcon==='function'?shellIcon('compass'):node('span');head.append(ico,node('strong',w.title));
    const grow=node('span');grow.className='navigator-pop-grow';
    const expand=button('',()=>navPopExpand());expand.className='navigator-pop-btn';expand.dataset.navPopExpand='1';expand.setAttribute('aria-label',w.expand);expand.title=w.expand;if(typeof shellIcon==='function')expand.append(shellIcon('external'));
    const close=button('',()=>navigatorPopToggle(false));close.className='navigator-pop-btn';close.dataset.navPopClose='1';close.setAttribute('aria-label',w.close);close.title=w.close;if(typeof shellIcon==='function')close.append(shellIcon('close'));
    const placed=[['left','sidebar'],['float','float'],['right','dockright']].map(([mode,icon])=>{const b=button('',()=>navPopSet(mode));b.className='navigator-pop-btn navigator-pop-place';b.dataset.navPlace=mode;b.setAttribute('aria-label',w[mode]);b.setAttribute('aria-pressed','false');b.title=w[mode];if(typeof shellIcon==='function')b.append(shellIcon(icon));return b;});
    const group=node('span');group.className='navigator-pop-places';group.setAttribute('role','group');group.setAttribute('aria-label',w.place);group.append(...placed);
    const tune=button('',()=>{const row=box.querySelector('.navigator-pop-settings');row.hidden=!row.hidden;tune.setAttribute('aria-expanded',String(!row.hidden));if(!row.hidden){navZoomApply();row.querySelector('button:not(:disabled)')?.focus();}});
    tune.className='navigator-pop-btn';tune.dataset.navPopSettings='1';tune.setAttribute('aria-label',w.settings);tune.setAttribute('aria-expanded','false');tune.setAttribute('aria-controls','navigator-pop-settings');tune.title=w.settings;
    if(typeof shellIcon==='function')tune.append(shellIcon('sliders'));
    head.append(grow,group,tune,expand,close);
    // D385: the settings row (hidden until the sliders button opens it): the Navigator's zoom, and the whole app's text size
    const row=node('div');row.className='navigator-pop-settings';row.id='navigator-pop-settings';row.hidden=true;row.setAttribute('role','group');row.setAttribute('aria-label',w.settings);
    const zl=node('span',w.zoom);zl.className='navigator-pop-label';
    const step=(dir,text,label)=>{const b=button(text,()=>navZoomSet(dir));b.className='navigator-pop-step';b.dataset.navZoom=String(dir);b.setAttribute('aria-label',label);b.title=label;return b;};
    const value=node('output','100 %');value.className='navigator-pop-value';value.dataset.navZoomValue='1';value.setAttribute('aria-live','polite');
    const zoomRow=node('div');zoomRow.className='navigator-pop-setting';zoomRow.append(zl,step(-1,'A−',w.smaller),value,step(1,'A+',w.larger),step(0,'↺',w.reset));
    const al=node('label',w.app);al.className='navigator-pop-label';al.htmlFor='navigator-pop-app-size';
    const sel=node('select');sel.id='navigator-pop-app-size';sel.dataset.navAppSize='1';
    const sizes=typeof sw==='function'?[['small','ts_small'],['normal','ts_normal'],['large','ts_large'],['larger','ts_larger'],['largest','ts_largest']].map(([v,k])=>[v,sw(k)]):[['normal','100 %']];
    for(const [v,t] of sizes){const o=node('option',t);o.value=v;sel.append(o);}
    sel.addEventListener('change',()=>{if(typeof settingsWorkspaceSave==='function')settingsWorkspaceSave({text_size:sel.value});});
    const appRow=node('div');appRow.className='navigator-pop-setting';appRow.append(al,sel);
    row.append(zoomRow,appRow);
    head.addEventListener('pointerdown',navPopDragStart);head.addEventListener('pointermove',navPopDragMove);head.addEventListener('pointerup',navPopDragEnd);head.addEventListener('pointercancel',navPopDragEnd);
    const body=node('div');body.className='navigator-pop-body';
    const grip=node('div');grip.className='navigator-pop-grip';grip.setAttribute('role','separator');grip.setAttribute('aria-orientation','vertical');grip.setAttribute('aria-label',w.grip);grip.setAttribute('aria-valuemin',String(NAV_REM.min));grip.setAttribute('aria-valuemax',String(NAV_REM.max));grip.tabIndex=0;grip.hidden=true;
    grip.addEventListener('pointerdown',e=>{if(e.pointerType==='mouse'&&e.button!==0)return;const r=navPop.box.getBoundingClientRect();navPop.grip={id:e.pointerId,off:(navPop.place.mode==='left'?r.right:r.left)-e.clientX};try{grip.setPointerCapture(e.pointerId);}catch{}e.preventDefault();});
    grip.addEventListener('pointermove',navGripMove);grip.addEventListener('pointerup',navGripEnd);grip.addEventListener('pointercancel',navGripEnd);grip.addEventListener('keydown',navGripKey);
    box.append(head,row,body,grip);
    box.addEventListener('animationend',e=>{if(e.target===box)box.classList.remove('navigator-pop-in');});
    box.addEventListener('keydown',e=>{if(e.key==='Escape'){e.stopPropagation();navigatorPopToggle(false);$('k-nav')?.focus();}});
    document.body.append(box);
    navPop.box=box;navPop.state.panel=body;
    navPop.place=navPlaceClean(navPlaceLoad());
    navPop.zoom=navZoomLoad();navZoomApply();
    window.addEventListener('resize',navPopRefresh);
    if(typeof ResizeObserver==='function'){const m=navPopMain();if(m)new ResizeObserver(navPopRefresh).observe(m);} // the sidebar, the rail or the text size moved the content
    return box;
}
function navPopFab(){
    if(navPop.fab?.isConnected)return;
    const w=navPopWords(),b=button('',()=>navigatorPopToggle());b.id='k-nav-fab';b.className='k-fab';b.dataset.tip='k-nav';
    if(typeof shellIcon==='function')b.append(shellIcon('compass'));
    const label=node('span',w.ask);label.className='k-fab-label';b.append(label);b.setAttribute('aria-haspopup','dialog');b.setAttribute('aria-expanded','false');
    document.body.append(b);navPop.fab=b;
}
// Open (true), close (false) or toggle (nothing) the pop-up; returns whether it is open.
function navigatorPopToggle(open){
    if(typeof document==='undefined'||(typeof childNonce!=='undefined'&&childNonce))return false;
    const box=navPop.box||navPopMake(),on=open===undefined?box.hidden:!!open;
    box.hidden=!on;navPopApply();
    box.classList.remove('navigator-pop-in');
    if(on&&box.dataset.place==='float'){void box.offsetWidth;box.classList.add('navigator-pop-in');} // the opening animation, floating only; the class goes at its end
    for(const b of [$('k-nav'),navPop.fab])b?.setAttribute('aria-expanded',String(on));
    for(const b of [$('k-nav'),navPop.fab])b?.classList.toggle('k-on',on);
    if(navPop.fab)navPop.fab.hidden=on;
    if(on){navPop.state.panel=box.querySelector('.navigator-pop-body');navigatorDraw(navPop.state);box.querySelector('#navigator-input')?.focus();}
    else navPop.state.panel?.replaceChildren();
    return on;
}
function navPopExpand(){
    const log=navPop.state.log.slice();navigatorPopToggle(false);workspaceOpen('navigator');
    const t=dockTabs().find(v=>v.kind==='navigator');
    if(t&&log.length){const s=t.navigator||(t.navigator={log:[],draft:''});s.log=log;if(s.panel?.isConnected)navigatorDraw(s);}
}
// The round button at the corner: the Navigator is one touch away on every page (the main window only).
function navPopInstall(){if(typeof document!=='undefined'&&document.body&&!(typeof childNonce!=='undefined'&&childNonce))navPopFab();}
let navPendingAsk=null;
// Ask from anywhere (Ctrl+K, a chip, an answer): opens the Navigator view with the question.
function navAsk(text){
    const t=dockTabs().find(v=>v.kind==='navigator');
    if(t?.navigator?.panel?.isConnected){workspaceOpen('navigator');navAskIn(t.navigator,text);return;}
    navPendingAsk=text;
    if(t&&t.globe&&typeof dockUnmount==='function'){t.globe.chat=true;dockUnmount(t.id);} // D443: the globe shown in place of the conversation: draw the conversation
    workspaceOpen('navigator');
}
function navAskIn(s,text,exact=false){
    const raw=String(text||'').trim().slice(0,500);if(!raw)return;
    const r=navigatorAnswer(raw,exact);
    const entry={q:raw,intent:r.intent,answer:r.answer,status:''};
    s.log.push(entry);if(s.log.length>40)s.log.splice(0,s.log.length-40);
    const keep={why:r.answer.why,corrected:r.answer.corrected,next:r.answer.next};
    if(r.answer.suggest)r.answer.suggest.then(m=>{if(m){entry.answer={...entry.answer,suggestion:m};navigatorDraw(s);}}); // D222
    if(r.answer.pending)r.answer.pending.then(a=>{entry.answer={...a,why:a.why||keep.why,corrected:a.corrected||keep.corrected,next:a.next||keep.next};navigatorDraw(s);},()=>{entry.answer={text:nw('failed'),items:[]};navigatorDraw(s);});
    s.draft='';navigatorDraw(s,true);
}
function navigatorDraw(s,focusAnswer=false){
    const panel=s.panel;if(!panel?.isConnected)return;
    const root=node('div');root.className='navigator-root';
    const head=node('div');head.className='planner-head';head.append(node('h2',nw('title')));root.append(head); // D426: «local» and the model's controls moved to Settings ▸ Navigator
    if(!s.privateDialog&&typeof navModelBar==='function')head.append(navModelBar(s)); // D222: the optional model
    // USER D111 (D112): old questions can be hidden (▾/▸), removed one by one (✕) or all at once.
    if(s.log.length){const clear=button(nw('clear'),()=>{s.log=[];navigatorDraw(s);});clear.className='navigator-clear';clear.dataset.navClear='1';head.append(clear);}
    const log=node('div');log.className='navigator-log';log.setAttribute('role','log');log.setAttribute('aria-live','polite');
    for(const e of s.log){
        const you=node('p');you.className='navigator-q';you.append(node('strong',nw('you')+': '),document.createTextNode(e.q));
        const tools=node('span');tools.className='navigator-tools';
        const fold=button(e.folded?'▸':'▾',()=>{e.folded=!e.folded;navigatorDraw(s);});fold.setAttribute('aria-label',nw(e.folded?'unfold':'fold'));fold.setAttribute('aria-expanded',String(!e.folded));fold.dataset.navFold='1';
        const del=button('✕',()=>{const k=s.log.indexOf(e);if(k>=0)s.log.splice(k,1);navigatorDraw(s);});del.setAttribute('aria-label',nw('remove'));del.dataset.navRemove='1';
        tools.append(fold,del);you.append(tools);log.append(you);
        if(!e.folded)log.append(navAnswerNode(s,e));
    }
    if(!s.log.length){const intro=node('p',nw('cap'));intro.className='navigator-a';log.append(intro,navChipsNode(s,navChips()));}
    const form=node('form');form.className='navigator-form';
    const input=node('textarea');input.id=s.privateDialog?'chat-nav-input':'navigator-input';input.rows=2;input.maxLength=500;input.placeholder=nw('placeholder');input.setAttribute('aria-label',nw('placeholder'));input.value=s.draft||'';
    input.oninput=()=>s.draft=input.value;
    input.onkeydown=e=>{if(e.key==='Enter'&&!e.shiftKey&&!e.isComposing){e.preventDefault();navAskIn(s,input.value);}};
    const send=button(nw('send'),e=>{e.preventDefault();navAskIn(s,input.value);});send.type='submit';send.id=s.privateDialog?'chat-nav-send':'navigator-send';
    form.onsubmit=e=>{e.preventDefault();navAskIn(s,input.value);};
    form.append(input,send);root.append(log,form);
    panel.replaceChildren(root);
    log.scrollTop=log.scrollHeight;
    const first=focusAnswer&&log.lastElementChild?.querySelector('button.navigator-primary');
    (first||input).focus({preventScroll:true});
}
function navChipsNode(s,chips,cls=''){const box=node('div');box.className='navigator-chips'+(cls?' '+cls:'');for(const c of chips){const label=typeof c==='string'?c:c.label,ask=typeof c==='string'?c:c.ask;const b=button(label,()=>navAskIn(s,ask,!!c.exact));if(c.feature)b.dataset.navNext=c.feature;box.append(b);}return box;}
function navAnswerNode(s,e){
    const a=e.answer,box=node('div');box.className='navigator-a';box.dataset.intent=e.intent;
    if(a.feature)box.dataset.feature=a.feature;
    if(a.semantic)box.dataset.semantic=a.semantic.model;
    // D216: "Did you mean …?" — the answer is to the corrected request; one chip asks it as written.
    if(a.corrected){const c=node('p',nw('corrected',a.corrected.to));c.className='navigator-corrected';c.dataset.navCorrected='1';box.append(c,navChipsNode(s,[{label:nw('as_typed',a.corrected.from),ask:a.corrected.from,exact:true}],'navigator-as-typed'));}
    box.append(node('p',a.text||''));
    if(a.guide){const ol=node('ol');for(const st of a.guide.steps)ol.append(node('li',navText(st)));box.append(ol);}
    if(a.items?.length){const list=node('div');list.className='navigator-items';
        for(const it of a.items){const row=node('div');row.className='navigator-item';const label=node('span',it.label);row.append(label);if(it.detail)row.append(node('small',it.detail));if(it.snippet)row.append(navSnippet(it.snippet,it.marks));for(const x of it.actions||[])row.append(navButton(s,e,x));list.append(row);}
        box.append(list);}
    if(a.actions?.length){const acts=node('div');acts.className='navigator-actions';a.actions.forEach((x,i)=>acts.append(navButton(s,e,x,i===0)));box.append(acts);}
    if(a.chips)box.append(navChipsNode(s,a.chips));
    // D222: the model's "maybe you mean" under a weak answer of the rules (its own buttons, nothing runs by itself).
    if(a.suggestion){const sg=node('div');sg.className='navigator-suggestion';sg.dataset.navSuggestion=a.suggestion.semantic?.model||'';
        sg.append(node('small',a.suggestion.why||''));for(const it of a.suggestion.items||[]){const row=node('div');row.className='navigator-item';row.append(node('span',it.label));for(const x of it.actions||[])row.append(navButton(s,e,x));sg.append(row);}box.append(sg);}
    // D216: the next logical steps, from the request and the view in front of the person; they ask again.
    if(a.next?.length){const nx=node('div');nx.className='navigator-next';nx.append(node('small',nw('next_step')),navChipsNode(s,a.next));box.append(nx);}
    if(a.why){const why=node('small',a.why);why.className='navigator-why';box.append(why);}
    if(e.status){const st=node('p',e.status);st.className='navigator-status';st.setAttribute('role','status');box.append(st);}
    return box;
}
// The matched line of a document, the matched words in <mark> (text nodes only).
function navSnippet(text,marks){
    const box=node('span');box.className='navigator-snippet';let at=0;
    for(const [a,b] of (marks||[]).filter(m=>Array.isArray(m)&&m[0]>=0&&m[1]<=text.length&&m[0]<m[1]).sort((x,y)=>x[0]-y[0])){
        if(a<at)continue;if(a>at)box.append(document.createTextNode(text.slice(at,a)));box.append(node('mark',text.slice(a,b)));at=b;}
    if(at<text.length)box.append(document.createTextNode(text.slice(at)));
    return box;
}
function navButton(s,e,x,primary=false){
    // A change is only proposed: it runs on this click (or Enter on the focused button).
    // The run gets the button itself, for a tour to return the focus to (USER D257).
    const b=button(x.change?nw('doIt')+': '+x.label:x.label,async()=>{
        s.privateDialog?.close();
        try{const r=await x.run(b);e.status=r===false?nw('failed'):x.change?nw('done'):'';}catch{e.status=nw('failed');}
        if(e.status)navigatorDraw(s);
    });
    b.className=(x.change?'navigator-do':'navigator-go')+(primary?' navigator-primary':'');
    return b;
}

// ---------------------------------------------------------------- "Show me" spotlight
// USER D216: a guide lights up its steps one by one. A step may open its view first (`prepare`);
// its element is then waited for (a view can draw a moment later). Keyboard: the buttons of the
// bubble take the focus (Tab and Shift+Tab stay inside it), → / ← go to the next or previous
// step, Esc closes it and the focus returns to where it was. It never clicks anything itself.
let navSpot=null;
function navSpotlight(guide,index,opener){
    const back=navSpot?.opener||opener||(typeof document!=='undefined'?document.activeElement:null);
    navSpotClose(false);
    const step=guide.steps[index];if(!step)return;
    if(step.prepare)try{step.prepare();}catch{}
    const box=node('div');box.id='navigator-spot';box.setAttribute('role','dialog');box.setAttribute('aria-modal','false');box.setAttribute('aria-label',navText(guide.title));box.dataset.guide=guide.id;box.dataset.step=String(index+1);
    const ring=node('div');ring.className='navigator-ring';ring.hidden=true;
    const bubble=node('div');bubble.className='navigator-bubble';
    const count=node('strong',nw('step',index+1)+' / '+guide.steps.length),text=node('p',navText(step));text.setAttribute('aria-live','polite');
    bubble.append(count,text);
    const nav=node('div');nav.className='navigator-actions';
    if(index>0)nav.append(button(nw('back'),()=>navSpotlight(guide,index-1,back)));
    const next=index<guide.steps.length-1?button(nw('next'),()=>navSpotlight(guide,index+1,back)):null;if(next)nav.append(next);
    const close=button(nw('close'),()=>navSpotClose());nav.append(close);bubble.append(nav);
    box.append(ring,bubble);document.body.append(box);
    let target=null;
    const place=()=>{
        const r=target?.isConnected?target.getBoundingClientRect():null;
        ring.hidden=!r;
        if(r){Object.assign(ring.style,{left:r.left-6+'px',top:r.top-6+'px',width:r.width+12+'px',height:r.height+12+'px'});}
        const top=r?Math.min(innerHeight-180,r.bottom+14):innerHeight/3,left=r?Math.max(8,Math.min(innerWidth-340,r.left)):innerWidth/2-160;
        Object.assign(bubble.style,{left:left+'px',top:Math.max(8,top)+'px'});
    };
    const find=()=>step.target?[...document.querySelectorAll(step.target)].find(e=>e.getClientRects().length)||document.querySelector(step.target):null;
    let tries=0;
    const look=()=>{
        if(navSpot?.box!==box)return;
        if(typeof settingsMenuPeek==='function')settingsMenuPeek(step.target); // U2: a hidden menu button, shown for the tour
        target=find();
        if(target){target.scrollIntoView({block:'nearest',inline:'nearest'});place();box.dataset.found='1';return;}
        if(step.target&&++tries<12){navSpot.timer=setTimeout(look,80);return;}
        if(step.target){text.textContent=navText(step)+' '+nw('missing');box.dataset.found='0';}
        place();
    };
    const key=ev=>{
        if(navSpot?.box!==box)return;
        if(ev.key==='Escape'){ev.preventDefault();ev.stopPropagation();navSpotClose();return;}
        if(ev.key==='ArrowRight'&&index<guide.steps.length-1){ev.preventDefault();navSpotlight(guide,index+1,back);return;}
        if(ev.key==='ArrowLeft'&&index>0){ev.preventDefault();navSpotlight(guide,index-1,back);return;}
        if(ev.key==='Tab'){const bs=[...bubble.querySelectorAll('button')];const k=bs.indexOf(document.activeElement);ev.preventDefault();bs[(k<0?0:k+(ev.shiftKey?bs.length-1:1))%bs.length].focus();}
    };
    addEventListener('resize',place);addEventListener('keydown',key,true);
    navSpot={box,place,key,opener:back,timer:null};
    place();look();
    (next||close).focus({preventScroll:true});
}
// The focus goes back to the button that started the tour, or to the same button drawn again
// (a view redraws its buttons); not to an element that is gone or hidden.
function navSpotClose(restore=true){if(!navSpot)return;const s=navSpot;navSpot=null;clearTimeout(s.timer);removeEventListener('resize',s.place);removeEventListener('keydown',s.key,true);s.box.remove();if(typeof settingsMenuVisibility==='function')settingsMenuVisibility();
    if(!restore)return;const o=s.opener,shown=e=>e?.isConnected&&e.getClientRects().length;
    const again=o?.dataset?.featShow?[...document.querySelectorAll('[data-feat-show]')].find(e=>e.dataset.featShow===o.dataset.featShow&&shown(e)):null;
    (shown(o)?o:again)?.focus?.({preventScroll:true});}
