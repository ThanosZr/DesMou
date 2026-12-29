'use strict';
// Private workspace settings v1 (desmou/core/settings.py). Each open decision of T006-A
// iteration 09 is a setting with its alternatives (USER, 28/11/2026): R57 course list,
// R-18 crash-safe planner drafts, the PROPOSED D087/D081/D076 switches (defaults: current
// behaviour) and the R58 contribution route. Only the authenticated local API is called;
// nothing here sends data anywhere else.
const SETTINGS_DEFAULTS={"schema_version":1,"course_list":{"group":"none","year_basis":"study","filter":"all","favorites":[],"view":"map"},"planner":{"crash_safe_drafts":true},"experimental":{"attach_render":"full","static_cache":false,"native_omnibox":false},"contribution":{"route":"maintainer","relay_url":"","license":"CC-BY-SA-4.0"},"forum":{"url":"https://shmmy.ntua.gr/forum/","search":"","courses":{},"window":"app","keep_signin":false,"topics":{}},"workspace":{"grouping":"course","collapse_others":true,"font":"system","menu":[],"menu_hidden":[],"menu_only":false,"theme":"system","text_size":"normal","intro":true,"rail":"color","rail_chosen":false,"rail_place":"left","courses_panel":"popup","space":"all","hide":[],"scene":true,"globe":"off","scene_engine":"street","scene_quality":"auto","flight_music":true,"flight_loop":true,"flight_sound":false,"flight_effects":true,"flight_photo":"panorama","flight_hd":false},"infra":{"url":""},"imgtex":{"place":"float","after":"show"}}; // = desmou.core.settings.DEFAULTS (tests/test_settings.py)
const SETTINGS_LICENSES=['CC-BY-SA-4.0','CC-BY-4.0','CC0-1.0'];
const SETTINGS_RELAY=/^https:\/\/(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}(?::[0-9]{1,5})?(?:\/[A-Za-z0-9._~-]+)*\/?$/;
const settingsWords={en:{open:'Settings',title:'Workspace settings',local:'Private · stored only on this device',courses:'Course list',group:'Grouping',g_none:'Default (semesters, folded)',g_semester:'By semester',g_year:'By year',basis:'“Year” means',b_study:'Year of study (semesters 1–2 → year 1)',b_exam:'Academic year / exam year (as recorded by the source)',filter:'Show',f_all:'All courses',f_favorites:'Favourites only',f_material:'Courses with exams or files',favHint:'Mark a favourite with ☆ beside a course in the list or the map, or on its page; «★ Favourites» above the list shows only them.',planner:'Planner',drafts:'Keep unsaved planner changes after a crash or restart (this device only)',experimental:'Experimental (PROPOSED, without the Windows/macOS CI before/after)',attach:'Separate window attach',a_full:'Full render (current)',a_targeted:'Render only the new window',cache:'Cacheable static files (next start)',omnibox:'Native omnibox popup in Chromium (next start)',contribution:'Contribution',route:'Route of a reviewed package',r_maintainer:'Approved maintainer',r_relay:'Relay without a GitHub account',relay:'Relay address (https, after deployment)',license:'License you offer for submissions',contribHint:'Nothing is sent from here; the submit action comes with T006-D/T009, with a preview and consent.',forum:'Forum (links only)',forumUrl:'Forum address (https)',forumSearch:'Search address with {q} for the words (optional, same host)',forumHint:'DesMou does not read, index or post to the Forum. Course discussion links are set in the Forum view.',forumWindow:'Forum links open in',w_browser:'Your browser',w_app:'The DesMou Forum window (default): its own profile, downloads go to the Inbox',forumKeep:'Keep the Forum sign-in in the Forum window (stored on this device; otherwise a temporary profile, removed when the window closes)',forumInvalid:'The Forum address must be https without credentials; the search address must contain {q} once and be on the same host.',forumDropped:'Saved; {n} course link(s) on another host were removed.',save:'Save',defaults:'Defaults',close:'Close',saved:'Saved locally',conflict:'Settings changed elsewhere; reloaded. Review and save again.',error:'Settings could not be saved.',invalid:'The relay route needs an https address.',unsupported:'Stored settings are from a newer version; defaults shown.',favorite:'Favourite course',favoriteOf:'Favourite: {n}',favoriteAdd:'Add to favourites',favoriteRemove:'Remove from favourites',menuMore:'Menu buttons',menuHiddenN:'{n} hidden',menuMoreN:'▾ {n} hidden',menuAll:'All buttons',menuOnly:'Only the chosen',menuOnlyN:'Only the chosen ({n} hidden)',menuPick:'Choose buttons…',menuOrder:'↺ Original order',menuPickTitle:'Buttons of the menu',menuPickHint:'Tick the buttons to show. A hidden button stays reachable from Ctrl+K and the Navigator; at least one button stays.',menuPickDone:'Done',group_unknown:'Unknown',year_n:'Year {n}',semester_n:'Semester {n}',exam_year:'Latest exams {n}',recovered:'{n} unsaved planner change(s) recovered after a restart.',discard:'Discard recovered'},el:{open:'Ρυθμίσεις',title:'Ρυθμίσεις χώρου εργασίας',local:'Ιδιωτικό · αποθήκευση μόνο στη συσκευή',courses:'Λίστα μαθημάτων',group:'Ομαδοποίηση',g_none:'Προεπιλογή (εξάμηνα, διπλωμένα)',g_semester:'Ανά εξάμηνο',g_year:'Ανά έτος',basis:'Το «έτος» σημαίνει',b_study:'Έτος σπουδών (εξάμηνα 1–2 → 1ο έτος)',b_exam:'Ακαδημαϊκό έτος / έτος εξέτασης (όπως το καταγράφει η πηγή)',filter:'Εμφάνιση',f_all:'Όλα τα μαθήματα',f_favorites:'Μόνο αγαπημένα',f_material:'Μαθήματα με εξετάσεις ή αρχεία',favHint:'Ορίστε αγαπημένο με το ☆ δίπλα σε ένα μάθημα στη λίστα ή στον χάρτη, ή στη σελίδα του· το «★ Αγαπημένα» πάνω από τη λίστα δείχνει μόνο αυτά.',planner:'Planner',drafts:'Διατήρηση μη αποθηκευμένων αλλαγών του planner μετά από κατάρρευση ή επανεκκίνηση (μόνο σε αυτή τη συσκευή)',experimental:'Πειραματικά (PROPOSED, χωρίς το CI before/after σε Windows/macOS)',attach:'Σύνδεση ξεχωριστού παραθύρου',a_full:'Πλήρης απόδοση (τρέχουσα)',a_targeted:'Απόδοση μόνο του νέου παραθύρου',cache:'Cacheable στατικά αρχεία (από την επόμενη εκκίνηση)',omnibox:'Native omnibox popup του Chromium (από την επόμενη εκκίνηση)',contribution:'Συνεισφορά',route:'Διαδρομή ελεγμένου πακέτου',r_maintainer:'Εγκεκριμένος maintainer',r_relay:'Relay χωρίς λογαριασμό GitHub',relay:'Διεύθυνση relay (https, μετά το deploy)',license:'Άδεια που προσφέρετε για τις υποβολές',contribHint:'Τίποτα δεν αποστέλλεται από εδώ· η υποβολή έρχεται με το T006-D/T009, με προεπισκόπηση και συναίνεση.',forum:'Forum (μόνο σύνδεσμοι)',forumUrl:'Διεύθυνση Forum (https)',forumSearch:'Διεύθυνση αναζήτησης με {q} για τις λέξεις (προαιρετικά, ίδιο host)',forumHint:'Το DesMou δεν διαβάζει, δεν ευρετηριάζει και δεν δημοσιεύει στο Forum. Οι σύνδεσμοι συζήτησης ανά μάθημα ορίζονται στο view Forum.',forumWindow:'Οι σύνδεσμοι του Forum ανοίγουν',w_browser:'Στον browser σου',w_app:'Στο παράθυρο Forum του DesMou (προεπιλογή): δικό του profile, οι λήψεις πηγαίνουν στα Εισερχόμενα',forumKeep:'Διατήρηση της σύνδεσης στο Forum στο παράθυρο Forum (αποθηκεύεται σε αυτή τη συσκευή· αλλιώς προσωρινό profile που διαγράφεται όταν κλείσει το παράθυρο)',forumInvalid:'Η διεύθυνση Forum πρέπει να είναι https χωρίς διαπιστευτήρια· η διεύθυνση αναζήτησης πρέπει να έχει μία φορά το {q} και να είναι στο ίδιο host.',forumDropped:'Αποθηκεύτηκε· αφαιρέθηκαν {n} σύνδεσμοι μαθημάτων άλλου host.',save:'Αποθήκευση',defaults:'Προεπιλογές',close:'Κλείσιμο',saved:'Αποθηκεύτηκε τοπικά',conflict:'Οι ρυθμίσεις άλλαξαν αλλού· επαναφορτώθηκαν. Ελέγξτε και αποθηκεύστε ξανά.',error:'Οι ρυθμίσεις δεν αποθηκεύτηκαν.',invalid:'Η διαδρομή relay χρειάζεται διεύθυνση https.',unsupported:'Οι αποθηκευμένες ρυθμίσεις είναι νεότερης έκδοσης· εμφανίζονται οι προεπιλογές.',favorite:'Αγαπημένο μάθημα',favoriteOf:'Αγαπημένο: {n}',favoriteAdd:'Προσθήκη στα αγαπημένα',favoriteRemove:'Αφαίρεση από τα αγαπημένα',menuMore:'Κουμπιά του μενού',menuHiddenN:'{n} κρυμμένα',menuMoreN:'▾ {n} κρυμμένα',menuAll:'Όλα τα κουμπιά',menuOnly:'Μόνο τα επιλεγμένα',menuOnlyN:'Μόνο τα επιλεγμένα ({n} κρυμμένα)',menuPick:'Επιλογή κουμπιών…',menuOrder:'↺ Αρχική σειρά',menuPickTitle:'Κουμπιά του μενού',menuPickHint:'Τσέκαρε τα κουμπιά που θα φαίνονται. Ένα κρυμμένο κουμπί μένει διαθέσιμο από το Ctrl+K και τον Navigator· ένα κουμπί μένει πάντα.',menuPickDone:'Τέλος',group_unknown:'Άγνωστο',year_n:'{n}ο έτος',semester_n:'{n}ο εξάμηνο',exam_year:'Τελευταία εξέταση {n}',recovered:'Ανακτήθηκαν {n} μη αποθηκευμένες αλλαγές του planner μετά από επανεκκίνηση.',discard:'Απόρριψη ανακτημένων'}};
const sw=(k,n)=>{const s=(settingsWords[typeof lang==='string'&&lang==='el'?'el':'en'][k])||k;return n===undefined?s:s.replace('{n}',()=>String(n));};
// USER D247/D249: how the open views are grouped (the same choice as in the View menu).
Object.assign(settingsWords.en,{workspace:'Open views',grouping:'Group the open views',gr_course:'By course: each course’s views together, under the course in the sidebar',gr_kind:'By kind: courses, files, writing, community, tools',gr_manual:'By hand: as before, with your own tab groups at the top',fold:'Fold the other courses’ tabs while one course is in use',font:'Font of DesMou',textsize:'Text size of DesMou (the whole interface, the Navigator too)',ts_small:'Small (90 %)',ts_normal:'Normal (100 %)',ts_large:'Large (112 %)',ts_larger:'Larger (125 %)',ts_largest:'Largest (150 %)',ft_system:'The system’s own (Segoe UI on Windows)',ft_classic:'Calibri (as before)',ft_legible:'Verdana: wide and very legible',theme:'Theme',th_system:'The system’s (light or dark, as the computer is set)',th_light:'Light',th_dim:'Dim (slate, in between)',th_dark:'Dark (graphite)',th_black:'Black (OLED)',menu:'Left menu: drag a button to another place, or Alt+↑ / Alt+↓ on it.',menuReset:'↺ Its own order',menuMoved:'Menu order saved.',infra:'DesMou’s infrastructure (the School’s machine)',infraUrl:'Address of the infrastructure (https; empty: none)',infraHint:'What needs a server (grade statistics first) runs on DesMou’s infrastructure at the School. Only this address is contacted, by DesMou itself, with nothing of yours; without it those features say «Infrastructure not found» and everything else works.',infraCheck:'Check',infraInvalid:'The infrastructure’s address must be https (or http to this computer), without credentials, a query or a fragment.',inf_none:'Infrastructure not found: no address set.',inf_bad:'Infrastructure not found: the address is not valid.',inf_unreachable:'Infrastructure not found at {u}: it does not answer.',inf_invalid:'Infrastructure not found at {u}: it does not answer as DesMou’s infrastructure.',inf_found:'Infrastructure found: {n} {v} · services: {s}',inf_checking:'Checking…'});
Object.assign(settingsWords.el,{workspace:'Ανοιχτές προβολές',grouping:'Ομαδοποίηση των ανοιχτών προβολών',gr_course:'Ανά μάθημα: οι προβολές κάθε μαθήματος μαζί, κάτω από το μάθημα στην πλαϊνή στήλη',gr_kind:'Ανά είδος: μαθήματα, αρχεία, γραφή, κοινότητα, εργαλεία',gr_manual:'Χειροκίνητα: όπως πριν, με τις δικές σου ομάδες καρτελών πάνω',fold:'Σύμπτυξη των καρτελών των άλλων μαθημάτων όσο δουλεύεις σε ένα',font:'Γραμματοσειρά του DesMou',textsize:'Μέγεθος γραμμάτων του DesMou (όλη η εφαρμογή, και το Navigator)',ts_small:'Μικρό (90 %)',ts_normal:'Κανονικό (100 %)',ts_large:'Μεγάλο (112 %)',ts_larger:'Μεγαλύτερο (125 %)',ts_largest:'Πολύ μεγάλο (150 %)',ft_system:'Του συστήματος (Segoe UI στα Windows)',ft_classic:'Calibri (όπως πριν)',ft_legible:'Verdana: φαρδιά και πολύ ευανάγνωστη',theme:'Θέμα',th_system:'Του συστήματος (φωτεινό ή σκοτεινό, όπως ο υπολογιστής)',th_light:'Φωτεινό',th_dim:'Ενδιάμεσο (γκρι της σχιστόλιθου, ανάμεσα)',th_dark:'Σκοτεινό (γραφίτης)',th_black:'Μαύρο (OLED)',menu:'Αριστερό μενού: σύρε ένα κουμπί σε άλλη θέση, ή Alt+↑ / Alt+↓ πάνω του.',menuReset:'↺ Αρχική σειρά',menuMoved:'Η σειρά του μενού αποθηκεύτηκε.',infra:'Υποδομή του DesMou (μηχάνημα της Σχολής)',infraUrl:'Διεύθυνση της υποδομής (https· κενό: καμία)',infraHint:'Ό,τι χρειάζεται server (πρώτα τα στατιστικά βαθμολογιών) τρέχει στην υποδομή του DesMou στη Σχολή. Επικοινωνεί μόνο με αυτή τη διεύθυνση, το ίδιο το DesMou, χωρίς τίποτα δικό σου· χωρίς αυτήν οι λειτουργίες αυτές λένε «Δεν βρέθηκε υποδομή» και όλα τα άλλα δουλεύουν.',infraCheck:'Έλεγχος',infraInvalid:'Η διεύθυνση της υποδομής πρέπει να είναι https (ή http σε αυτόν τον υπολογιστή), χωρίς διαπιστευτήρια, query ή fragment.',inf_none:'Δεν βρέθηκε υποδομή: δεν έχει οριστεί διεύθυνση.',inf_bad:'Δεν βρέθηκε υποδομή: η διεύθυνση δεν είναι έγκυρη.',inf_unreachable:'Δεν βρέθηκε υποδομή στο {u}: δεν απαντά.',inf_invalid:'Δεν βρέθηκε υποδομή στο {u}: δεν απαντά ως υποδομή του DesMou.',inf_found:'Βρέθηκε υποδομή: {n} {v} · υπηρεσίες: {s}',inf_checking:'Έλεγχος…'});
// D384: the startup picture can be turned off; the page is served with data-intro="off" (desmou/api/server.py), so it applies the next time DesMou opens.
Object.assign(settingsWords.en,{intro:'Show the startup picture when DesMou opens (applies the next time it opens)'});
// D436 (USER 22:29): the live Ocean Drive scene runs only if chosen here and its pictures are installed; heavy for the graphics card (its first build took 44 s on an RTX 5060 under Windows).
// D446 (P1): which engine draws the scene while the new one is built, and its tier (plan §3)
Object.assign(settingsWords.en,{sceneEngine:'Entry and Home background',se_firefly:'Firefly · Photo (default)',se_street:'Ibiza · 30 s film (default)',se_miami:'Miami · Ocean Drive 3D',se_poster:'Ibiza · Poster',se_film:'Photo film',se_still:'Still photograph',se_classic:'Classic scene',se_new:'Procedural scene (deprecated)',seNeeds:'The procedural scene needs {x}.',seNeedCore:'the engine core (installed when you save)',seNeedFiles:'the Ocean Drive assets (download below)',seReady:'Procedural scene assets installed.',sceneQuality:'Deprecated scene quality',sq_auto:'Automatic (by the graphics card)'});
Object.assign(settingsWords.el,{sceneEngine:'Εικόνα εισόδου και αρχικής',se_firefly:'Πυγολαμπίδα · Φωτογραφία (προεπιλογή)',se_street:'Ίμπιζα · Βίντεο 30″ (προεπιλογή)',se_miami:'Μαϊάμι · Ocean Drive 3D',se_poster:'Ίμπιζα · Αφίσα',se_film:'Βίντεο από φωτογραφίες',se_still:'Στατική φωτογραφία',se_classic:'Κλασική σκηνή',se_new:'Διαδικαστική σκηνή (παρωχημένη)',seNeeds:'Για τη διαδικαστική σκηνή χρειάζονται {x}.',seNeedCore:'ο πυρήνας της μηχανής (μπαίνει με την Αποθήκευση)',seNeedFiles:'τα αρχεία του Ocean Drive (λήψη παρακάτω)',seReady:'Τα αρχεία της διαδικαστικής σκηνής είναι εγκατεστημένα.',sceneQuality:'Ποιότητα παλιάς σκηνής',sq_auto:'Αυτόματη (από την κάρτα γραφικών)'});
Object.assign(settingsWords.en,{scene:'Live Ocean Drive scene (3D, heavy for the graphics card; only with the pictures below installed; applies the next time DesMou opens)'});
// D385: the left menu's symbols, in one colour as before or each in its own soft colour.
Object.assign(settingsWords.en,{rail:'Left menu symbols',rl_mono:'One colour (as before)',rl_color:'Each in its own soft colour'});
Object.assign(settingsWords.el,{rail:'Εικονίδια του αριστερού μενού',rl_mono:'Μονόχρωμα (όπως πριν)',rl_color:'Το καθένα με το δικό του απαλό χρώμα'});
// S2 (D412 (3), D420): where the menu stands: the column at the left, or a bar at the top that stays while a view scrolls (also by dragging its ⠿, and from its ▾).
Object.assign(settingsWords.en,{railPlace:'Place of the menu',rp_left:'Left (a column)',rp_top:'Top (a bar under the header, it stays while you scroll)',rl_color:'Each in its own soft colour (default)'});
Object.assign(settingsWords.el,{railPlace:'Θέση του μενού',rp_left:'Αριστερά (στήλη)',rp_top:'Επάνω (μπάρα κάτω από την κεφαλίδα, μένει όσο κυλάς)',rl_color:'Το καθένα με το δικό του απαλό χρώμα (προεπιλογή)'});
Object.assign(settingsWords.el,{intro:'Εικόνα εκκίνησης: να φαίνεται όταν ανοίγει το DesMou (ισχύει την επόμενη φορά που θα ανοίξει)'});
Object.assign(settingsWords.el,{scene:'Ζωντανή σκηνή Ocean Drive (3D, βαριά για την κάρτα γραφικών· μόνο με τις εικόνες από κάτω εγκατεστημένες· ισχύει την επόμενη φορά που θα ανοίξει το DesMou)'});
// D429, D432: the Ocean Drive scene's CC0 pictures, fetched on a press (desmou/scene_assets.py)
Object.assign(settingsWords.en,{sceneGet:'Download Ocean Drive textures and models ({mb} MB)',sceneInfo:'CC0 photos and models (HDRIs, textures, palms, cars, a street lamp): fetched once from GitHub ({h}) on this press, each checked by its SHA-256, and kept on this computer; nothing of yours is sent. Without them the scene is drawn by code alone.',sceneRunning:'Downloading… {d} of {n} files',sceneDone:'Installed: {n} CC0 files, each checked. The scene uses them from its next start.',sceneFailed:'The download failed and nothing was changed. Try again.'});
Object.assign(settingsWords.el,{sceneGet:'Λήψη υφών και μοντέλων Ocean Drive ({mb} MB)',sceneInfo:'Φωτογραφίες και μοντέλα CC0 (HDRI, υφές, φοίνικες, αυτοκίνητα, φανοστάτης): κατεβαίνουν μία φορά από το GitHub ({h}) με αυτό το πάτημα, ελέγχεται το SHA-256 του καθενός, και μένουν σε αυτόν τον υπολογιστή· τίποτα δικό σου δεν στέλνεται. Χωρίς αυτές η σκηνή σχεδιάζεται μόνο με κώδικα.',sceneRunning:'Λήψη… {d} από {n} αρχεία',sceneDone:'Εγκαταστάθηκαν: {n} αρχεία CC0, ελεγμένα. Η σκηνή τα χρησιμοποιεί από την επόμενη εκκίνησή της.',sceneFailed:'Η λήψη απέτυχε και δεν άλλαξε τίποτα. Δοκίμασε ξανά.'});
// USER D250: the font of the whole interface, in the main window and every DesMou window.
// D2 (USER D285 (2), D308): the theme of every DesMou window: the system's light or dark (the
// default; web/theme.css follows prefers-color-scheme), or light or dark chosen. Nothing is kept in
// the browser's storage (a separate window's storage stays empty, windows_e2e).
const SETTINGS_TEXT_SIZES=['small','normal','large','larger','largest']; // D365: the size of the text of the whole interface, applied as data-size (web/app.css)
const SETTINGS_THEMES=['system','light','dim','dark','black'];
function settingsThemeApply(){const t=SETTINGS_THEMES.includes(settingsValue?.workspace?.theme)?settingsValue.workspace.theme:'system';for(const doc of (typeof windowsDocs==='function'?windowsDocs():[document]))if(doc?.documentElement)doc.documentElement.dataset.theme=t;}
// D3 (USER D274, D285 (2), D308), D346 (USER, 06/12/2026): the DesMou shell (web/shell.css, web/social.css) is the only
// layout: the classic one is gone, and so is the setting. The attribute stays as the hook of the stylesheets and is
// put on every DesMou window (the page's own markup carries it from the first paint).
function settingsShellApply(){for(const doc of (typeof windowsDocs==='function'?windowsDocs():[document]))if(doc?.documentElement)doc.documentElement.dataset.shell='new';
    // The rail shows only each button's symbol: its words stay its accessible name and become its tooltip.
    document.querySelectorAll?.('aside nav>button').forEach(b=>{if(!b.title)b.title=b.textContent.trim();});
    if(typeof appTitle==='function')document.title=appTitle();
    if(typeof shellApply==='function')shellApply();} // D3b–D3e
function settingsFontApply(){const f=settingsValue?.workspace?.font||'system';for(const doc of (typeof windowsDocs==='function'?windowsDocs():[document]))if(doc?.documentElement)doc.documentElement.dataset.font=f;const z=SETTINGS_TEXT_SIZES.includes(settingsValue?.workspace?.text_size)?settingsValue.workspace.text_size:'normal';for(const doc of (typeof windowsDocs==='function'?windowsDocs():[document]))if(doc?.documentElement)doc.documentElement.dataset.size=z;
    const r=settingsValue?.workspace?.rail==='mono'?'mono':'color',place=settingsValue?.workspace?.rail_place==='top'?'top':'left'; // D385; S2: the colour by default (D414 (b)), the place (D412 (3))
    // D571. An older response can arrive while a newer space is queued.
    // Keep that choice on screen without changing the saved snapshot.
    const w=settingsValue?.workspace||{},wanted=settingsWorkspacePending?.space??w.space;
    const pinned=w.courses_panel==='pinned',space=['courses','community'].includes(wanted)?wanted:null,hide=Array.isArray(w.hide)?w.hide.join(' '):''; // D426, S2b
    for(const doc of (typeof windowsDocs==='function'?windowsDocs():[document]))if(doc?.documentElement){const h=doc.documentElement;h.dataset.rail=r;h.dataset.railPlace=place;
        if(pinned)h.dataset.courses='pinned';else delete h.dataset.courses;
        if(typeof spaceSet!=='function'){if(space)h.dataset.space=space;else delete h.dataset.space;}
        if(hide)h.dataset.hide=hide;else delete h.dataset.hide;}
    if(typeof spaceSet==='function')spaceSet(space||'all',{save:false,quiet:true}); // S2b: the docks follow too
    if(typeof shellCoursesDraw==='function')shellCoursesDraw();}
const settingsDroppedOf=new WeakMap();let settingsMessageN=0,settingsValue=JSON.parse(JSON.stringify(SETTINGS_DEFAULTS)),settingsRevision=null,settingsStatus='default',settingsLoaded=false,settingsBusy=false,settingsMessage='';

// ---------------------------------------------------------------- R57 course list (pure)
const settingsCourseIndexes=new WeakMap();
function settingsCourseIndex(snapshot){
    // course id -> {years:Set of exam years, material:bool}; derived once per catalogue object.
    if(!snapshot)return new Map();
    let index=settingsCourseIndexes.get(snapshot);if(index)return index;
    index=new Map();
    for(const rows of [snapshot.exams||[],snapshot.folders||[],snapshot.artifacts||[]])for(const r of rows){
        if(typeof r?.course_id!=='string')continue;
        let e=index.get(r.course_id);if(!e)index.set(r.course_id,e={years:new Set(),material:false});
        e.material=true;if(Number.isInteger(r.year))e.years.add(r.year);
    }
    settingsCourseIndexes.set(snapshot,index);return index;
}
// Groups of the already searched rows: [{key, kind, courses}] in display order. key null =
// one ungrouped list; kind is 'semester' | 'year' | 'exam_year' | 'unknown'. A course with
// several semesters appears under each of them; by exam year a course appears once, under
// its newest exam year (under every year it would repeat up to one entry per year).
function settingsCourseGroups(rows,snapshot,cfg){
    // The per-course index is built only when a choice needs it (not for the default list).
    const favorites=new Set(cfg.favorites),needs=cfg.filter==='material'||(cfg.group==='year'&&cfg.year_basis==='exam');
    const index=needs?settingsCourseIndex(snapshot):new Map();
    const shown=rows.filter(c=>cfg.filter==='favorites'?favorites.has(c.id):cfg.filter==='material'?!!index.get(c.id)?.material:true);
    if(cfg.group==='none')return [{key:null,kind:null,courses:shown}];
    const groups=new Map(),unknown=[];
    const add=(key,c)=>{let g=groups.get(key);if(!g)groups.set(key,g=[]);if(g.at(-1)!==c)g.push(c);};
    for(const c of shown){
        let keys;
        if(cfg.group==='semester')keys=[...new Set((c.semesters||[]).filter(Number.isInteger))];
        else if(cfg.year_basis==='study')keys=[...new Set((c.semesters||[]).filter(Number.isInteger).map(s=>Math.ceil(s/2)))];
        else{const years=index.get(c.id)?.years;keys=years?.size?[Math.max(...years)]:[];}
        if(!keys.length)unknown.push(c);else for(const k of keys)add(k,c);
    }
    const kind=cfg.group==='semester'?'semester':cfg.year_basis==='study'?'year':'exam_year';
    const order=[...groups.keys()].sort((a,b)=>kind==='exam_year'?b-a:a-b);
    const out=order.map(k=>({key:k,kind,courses:groups.get(k)}));
    if(unknown.length)out.push({key:'?',kind:'unknown',courses:unknown});
    return out;
}
function settingsGroupLabel(g){return g.kind==='unknown'?sw('group_unknown'):sw(g.kind==='semester'?'semester_n':g.kind==='year'?'year_n':'exam_year',g.key);}
function settingsIsFavorite(id){return settingsValue.course_list.favorites.includes(id);}
function settingsFavoriteButton(id,title){
    const b=button('',async()=>{
        // A list redrawn by the save replaces this button: a keyboard user's focus moves to the
        // same course's new star in the same list (or the list's first star), never to the page.
        const doc=b.ownerDocument,had=doc.activeElement===b,home=b.closest('[data-star-home]');
        await settingsToggleFavorite(id,b);
        if(typeof cmDrawPanels==='function')cmDrawPanels();
        if(had&&home&&!b.isConnected&&(doc.activeElement===doc.body||!doc.activeElement))
            (home.querySelector(`[data-favorite-course="${CSS.escape(id)}"]`)||home.querySelector('[data-favorite-course]'))?.focus();
    });
    b.className='course-favorite';b.dataset.favoriteCourse=id;if(title)b.dataset.courseTitle=title;settingsFavoriteDraw(b,settingsIsFavorite(id));return b;
}
function settingsFavoriteDraw(b,on){
    b.textContent=on?'★':'☆';b.setAttribute('aria-pressed',String(on));
    b.setAttribute('aria-label',settingsStarLabel(b.dataset.courseTitle));b.title=sw(on?'favoriteRemove':'favoriteAdd');
}
// USER D271, U1 (D272): the accessible name of a star; in a row it names its course.
function settingsStarLabel(title){return title?sw('favoriteOf',title):sw('favorite');}
// U1 (D272): a course row of the list or the map: the course's own button, then its star
// (☆ shown on hover and keyboard focus, ★ always; the same setting as the course page's star).
function settingsCourseRow(c,courseButton,extra){
    const row=node('div');row.className='course-row'+(extra?' '+extra:'');
    const star=settingsFavoriteButton(c.id,c.title);star.classList.add('row-star');
    row.append(courseButton,star);return row;
}
async function settingsToggleFavorite(id,b){
    if(settingsBusy||!settingsLoaded)return false;
    const next=settingsCopy(),list=next.course_list.favorites,on=!list.includes(id);
    if(on){if(list.length>=1000)return false;list.push(id);}else list.splice(list.indexOf(id),1);
    if(b)settingsFavoriteDraw(b,on);
    const ok=await settingsSave(next);
    if(!ok&&b)settingsFavoriteDraw(b,settingsIsFavorite(id));
    for(const doc of (typeof windowsDocs==='function'?windowsDocs():[document]))doc.querySelectorAll?.('[data-favorite-course]').forEach(x=>{if(x!==b&&x.dataset.favoriteCourse===id)settingsFavoriteDraw(x,settingsIsFavorite(id));});
    return ok;
}

// ---------------------------------------------------------------- load / save
function settingsCopy(){return JSON.parse(JSON.stringify(settingsValue));}
function settingsValid(v){
    if((v.contribution.route==='relay'&&!SETTINGS_RELAY.test(v.contribution.relay_url))||!(v.contribution.relay_url===''||SETTINGS_RELAY.test(v.contribution.relay_url)))return false;
    const f=v.forum,host=f.url?forumHost(f.url):null;
    if(f.url&&!host)return false;
    if(f.search&&!(host&&f.search.split('{q}').length===2&&forumHost(f.search.replace('{q}','q'))===host))return false;
    if(!settingsInfraValid(v.infra?.url??''))return false;
    return Object.values(f.courses).every(x=>host&&forumHost(x)===host);
}
// Track G (USER D322): an infrastructure's address as desmou.core.infra.valid_base accepts it: https to a named host
// (or this computer), or http to this computer with a port; no credentials, query or fragment. '' = none.
function settingsInfraValid(u){
    if(u==='')return true;
    if(typeof u!=='string'||u.length>300||/[\s?#@]/.test(u))return false;
    let p;try{p=new URL(u);}catch{return false;}
    const h=p.hostname.replace(/^\[|\]$/g,''),loop=['127.0.0.1','localhost','::1'].includes(h);
    if(!/^(?:\/(?:[A-Za-z0-9._~-]+\/?)*)?$/.test(p.pathname)||/(^|\/)\.\.?(\/|$)/.test(u.slice(u.indexOf('//')+2)))return false;
    if(p.protocol==='https:')return loop||/^(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}$/.test(h);
    return p.protocol==='http:'&&loop&&!!p.port;
}
function settingsInvalidKey(v){return !settingsInfraValid(v.infra?.url??'')?'infraInvalid':v.forum.url&&!settingsValidForum(v)?'forumInvalid':'invalid';}
function settingsValidForum(v){const f=v.forum,host=forumHost(f.url);return !!host&&(!f.search||(f.search.split('{q}').length===2&&forumHost(f.search.replace('{q}','q'))===host));}
function settingsApply(previous){
    oceanApplyPresentation(settingsValue.workspace);
    if(typeof browse==='function'&&$('courses'))browse();
    if(previous&&previous.planner.crash_safe_drafts&&!settingsValue.planner.crash_safe_drafts)plannerDraftsClear();
    plannerDraftsSchedule();
    if(typeof forumDrawAll==='function')forumDrawAll();if(typeof forumTabsDraw==='function')forumTabsDraw();if(typeof threadsBoxesDraw==='function')threadsBoxesDraw(); // D426
    if(typeof inboxDrawAll==='function'&&inboxPanels.size)inboxDrawAll();
    if(typeof dockGroupingApplied==='function')dockGroupingApplied(previous); // USER D249
    settingsFontApply(); // USER D250
    settingsThemeApply(); // D2
    settingsShellApply(); // D3
    settingsMenuApply(); // USER D250
    if(previous&&(previous.infra?.url||'')!==(settingsValue.infra?.url||''))settingsInfraCheck(true); // track G (D322)
    if(typeof globeApplied==='function')globeApplied(previous); // D443: the first choice of the globe installs the engine's core
    // D451: choosing the new scene engine installs the engine's core as the globe does (the same pinned packages, D440); the scene's
    // pictures stay their own press (146 MB)
    const w=settingsValue?.workspace||{};
    if(w.scene===true&&w.scene_engine==='deprecated-procedural'&&typeof globeCoreInstall==='function'&&typeof globeCoreReady==='function'&&!globeCoreReady())
        globeCoreInstall().then(()=>settingsSceneDraw(),()=>{});
}
async function settingsLoad(){
    try{const r=await api('/api/settings');const previous=settingsValue;settingsValue=r.value;settingsRevision=r.revision;settingsStatus=r.status;settingsLoaded=true;settingsApply(previous);}
    catch{settingsMessage='error';}
    if($('settings-dialog')?.open)settingsFill();
}
async function settingsSave(next){
    if(settingsBusy)return false;
    if(!settingsValid(next)){settingsMessage=settingsInvalidKey(next);settingsStatusDraw();return false;}
    settingsBusy=true;settingsMessage='';settingsStatusDraw();
    try{
        const r=await api('/api/settings',{expected:settingsRevision,value:next});
        const previous=settingsValue;settingsValue=next;settingsRevision=r.revision;settingsStatus='saved';settingsMessageN=settingsDroppedOf.get(next)||0;settingsMessage=settingsMessageN?'forumDropped':'saved';settingsApply(previous);return true;
    }catch(e){
        settingsMessage=e.status===409?'conflict':e.status===400?'invalid':'error';
        if(e.status===409){settingsBusy=false;await settingsLoad();settingsMessage='conflict';}
        return false;
    }finally{settingsBusy=false;settingsStatusDraw();}
}

// ---------------------------------------------------------------- D429, D432: the Ocean Drive scene's CC0 pictures, on a press
let settingsSceneState=null,settingsSceneTimer=0;
function settingsSceneRow(){
    const row=node('div');row.className='settings-infra-row';row.id='settings-scene-download';
    const get=button('',e=>{e.preventDefault();settingsSceneInstall();});get.id='settings-scene-get';get.type='button';
    const state=node('p');state.id='settings-scene-state';state.className='settings-hint';state.setAttribute('role','status');
    // D451: what the new engine still lacks (the owner, 11/12/2026 14:41: he chose nothing and saw the current one, without a word why)
    const needs=node('p');needs.id='settings-scene-needs';needs.className='settings-hint';needs.setAttribute('role','status');
    if(!settingsSceneRow.bound){settingsSceneRow.bound=true;document.addEventListener('change',e=>{if(e.target?.id==='settings-scene-engine')settingsSceneDraw();});}
    row.append(needs,get,state);return row;
}
function settingsSceneDraw(){
    const b=$('settings-scene-get'),p=$('settings-scene-state');if(!b||!p)return;
    const needs=$('settings-scene-needs'),engine=$('settings-scene-engine')?.value||'street',core=typeof globeCore!=='undefined'?globeCore?.groups?.core:null;
    $('settings-scene-download').hidden = !['classic-scene', 'deprecated-procedural'].includes(engine);
    $('settings-scene-quality').hidden = $('settings-scene-quality-label').hidden = engine !== 'deprecated-procedural';
    if(needs){const lack=[...(core&&!core.installed?[sw('seNeedCore')]:[]),...(settingsSceneState&&!settingsSceneState.installed?[sw('seNeedFiles')]:[])];
        needs.hidden=engine!=='deprecated-procedural';needs.textContent=lack.length?sw('seNeeds').replace('{x}',lack.join(', ')):sw('seReady');}
    const st=settingsSceneState,job=st?.job,mb=st?(st.bytes/1e6).toFixed(1).replace('.',typeof lang==='string'&&lang==='el'?',':'.'):'…';
    b.textContent=sw('sceneGet').replace('{mb}',mb);
    b.hidden=!!st?.installed;b.disabled=!st||job?.state==='running';
    p.textContent=!st?'':st.installed?sw('sceneDone').replace('{n}',st.files):job?.state==='running'?sw('sceneRunning').replace('{d}',job.done).replace('{n}',job.total)
        :(job?.state==='failed'?sw('sceneFailed')+' ':'')+sw('sceneInfo').replace('{h}',(st.hosts||[]).join(', '));
}
async function settingsSceneCheck(){
    if(typeof api!=='function')return;
    try{settingsSceneState=await api('/api/scene-assets');}catch{settingsSceneState=null;}
    settingsSceneDraw();
    clearTimeout(settingsSceneTimer);
    if(settingsSceneState?.job?.state==='running')settingsSceneTimer=setTimeout(settingsSceneCheck,700);
}
async function settingsSceneInstall(){
    if(typeof api!=='function'||!settingsSceneState||settingsSceneState.installed)return;
    try{await api('/api/scene-assets/install',{});}catch{/* the state says what happened */}
    settingsSceneCheck();
}
// ---------------------------------------------------------------- track G (USER D322): the infrastructure, found or not
let settingsInfraState=null,settingsInfraBusy=false;
function settingsInfraRow(){
    const row=node('div');row.className='settings-infra-row';
    const check=button('',e=>{e.preventDefault();settingsInfraCheck(true);});check.id='settings-infra-check';check.type='button';
    const state=node('p');state.id='settings-infra-state';state.setAttribute('role','status');
    row.append(check,state);return row;
}
// The words for an infrastructure's state, shared with the pages that need it (shell.js: «Δεν βρέθηκε υποδομή»).
function settingsInfraText(st){
    if(!st)return '';
    if(st.state==='found')return sw('inf_found').replace('{n}',st.name||'').replace('{v}',st.version||'').replace('{s}',Object.keys(st.services||{}).join(', ')||'—');
    const key={'not-configured':'inf_none','invalid-address':'inf_bad',unreachable:'inf_unreachable',invalid:'inf_invalid'}[st.state]||'inf_unreachable';
    return sw(key).replace('{u}',st.url||'');
}
function settingsInfraDraw(){const p=$('settings-infra-state');if(p)p.textContent=settingsInfraBusy?sw('inf_checking'):settingsInfraText(settingsInfraState);}
async function settingsInfraCheck(fresh){
    if(settingsInfraBusy||typeof api!=='function')return settingsInfraState;
    settingsInfraBusy=true;settingsInfraDraw();
    try{settingsInfraState=await (fresh?api('/api/infra/check',{}):api('/api/infra'));}catch{settingsInfraState={state:'unreachable',url:''};}
    finally{settingsInfraBusy=false;settingsInfraDraw();}
    if(typeof shellInfraChanged==='function')shellInfraChanged();
    return settingsInfraState;
}

// ---------------------------------------------------------------- dialog
function settingsBoot(){
    const launcher=button('',settingsOpen);launcher.id='settings-open';document.querySelector('.toolbar').append(launcher);
    const dialog=node('dialog');dialog.id='settings-dialog';dialog.setAttribute('aria-labelledby','settings-title');
    const form=node('form');form.method='dialog';form.id='settings-form';form.onsubmit=e=>{e.preventDefault();settingsSave(settingsRead());};
    const heading=node('h2');heading.id='settings-title';const local=node('p');local.id='settings-local';
    const fieldset=(id,...children)=>{const f=node('fieldset');f.id=id;f.append(node('legend'),...children);return f;};
    const choice=(id)=>{const label=node('label'),s=node('select');s.id=id;label.htmlFor=id;label.id=id+'-label';return [label,s];};
    const check=(id)=>{const label=node('label'),c=node('input');c.type='checkbox';c.id=id;label.prepend(c);label.append(node('span'));label.id=id+'-label';return label;};
    const hint=id=>{const p=node('p');p.id=id;p.className='settings-hint';return p;};
    const text=(id,type,placeholder)=>{const label=node('label'),i=node('input');i.id=id;i.type=type;i.maxLength=500;i.placeholder=placeholder;i.autocomplete='off';i.spellcheck=false;label.htmlFor=id;label.id=id+'-label';return [label,i];};
    const menuReset=button('',e=>{e.preventDefault();settingsMenuSave([]);});menuReset.id='settings-menu-reset';menuReset.type='button';
    const relay=node('input');relay.id='settings-relay';relay.type='url';relay.maxLength=300;relay.placeholder='https://desmou-submit.example.workers.dev';relay.autocomplete='off';relay.spellcheck=false;
    const relayLabel=node('label');relayLabel.htmlFor='settings-relay';relayLabel.id='settings-relay-label';
    form.append(heading,local,
        fieldset('settings-courses',...choice('settings-group'),...choice('settings-basis'),...choice('settings-filter'),hint('settings-fav-hint')),
        fieldset('settings-workspace',...choice('settings-grouping'),check('settings-fold'),...choice('settings-font'),...choice('settings-textsize'),...choice('settings-theme'),...choice('settings-rail'),...choice('settings-rail-place'),check('settings-intro'),...choice('settings-scene-engine'),...choice('settings-scene-quality'),settingsSceneRow(),...(typeof globeHarnessRow==='function'?[globeHarnessRow()]:[]),hint('settings-menu-hint'),menuReset),
        fieldset('settings-display',...choice('settings-space'),...choice('settings-courses-panel'),settingsDisplayChecks(),hint('settings-display-hint')), // D426, S2b
        fieldset('settings-navigator',...(typeof navModelSetting==='function'?[navModelSetting()]:[]),...(typeof globeSetting==='function'?[globeSetting()]:[])), // D426: the Navigator's model; D443: its globe
        fieldset('settings-planner',check('settings-drafts')),
        fieldset('settings-experimental',...choice('settings-attach'),check('settings-cache'),check('settings-omnibox')),
        fieldset('settings-contribution',...choice('settings-route'),relayLabel,relay,...choice('settings-license'),hint('settings-contrib-hint')),
        fieldset('settings-forum',...text('settings-forum-url','url','https://forum.example.org'),...text('settings-forum-search','url','https://forum.example.org/search?q={q}'),...choice('settings-forum-window'),check('settings-forum-keep'),hint('settings-forum-hint')),
        fieldset('settings-chat',...(typeof chatNotifySetting==='function'?[chatNotifySetting()]:[]),...(typeof feedRingSetting==='function'?[feedRingSetting()]:[])),
        fieldset('settings-infra',...text('settings-infra-url','url','https://desmou.example.org'),hint('settings-infra-hint'),settingsInfraRow()),
        fieldset('settings-imgtex',...choice('settings-imgtex-place'),...choice('settings-imgtex-after'),hint('settings-imgtex-hint')),
        fieldset('settings-testdump',hint('settings-dump-hint'),settingsDumpRow()));
    const status=node('p');status.id='settings-status';status.setAttribute('role','status');
    const actions=node('div');actions.className='settings-actions';
    const save=button('',e=>{e.preventDefault();settingsSave(settingsRead());});save.id='settings-save';
    const defaults=button('',e=>{e.preventDefault();const d=JSON.parse(JSON.stringify(SETTINGS_DEFAULTS));d.course_list.favorites=[...settingsValue.course_list.favorites];settingsFill(d);});defaults.id='settings-defaults';
    const close=button('',e=>{e.preventDefault();dialog.close();});close.id='settings-close';
    for(const b of [save,defaults,close])b.type='button';
    actions.append(save,defaults,close);form.append(status,actions);dialog.append(form);document.body.append(dialog);
    $('settings-route').onchange=()=>settingsRelayState();
    settingsLabels();
    settingsMenuBoot();
}
// ---------------------------------------------------------------- D394 (USER 08/12/2026): «test dump to be deleted», one PDF per course
Object.assign(settingsWords.en,{testdump:'Test data',dumpHint:'Adds one random PDF titled «test dump to be deleted» to the private files of every course, so you can see how files look. Nothing leaves this device; the second button deletes them all (your own files stay).',dumpMake:'Add a test PDF to every course',dumpRemove:'Delete all test PDFs',dumpMade:'{n} test PDF(s) added; {m} course(s) already had one.',dumpRemoved:'{n} test PDF(s) deleted.',dumpError:'Could not do that.',dumpNoCourses:'The course list is not loaded yet.',dumpBusy:'Working…'});
Object.assign(settingsWords.el,{testdump:'Δεδομένα δοκιμής',dumpHint:'Βάζει από ένα τυχαίο PDF με τίτλο «test dump to be deleted» στα ιδιωτικά αρχεία κάθε μαθήματος, για να βλέπεις πώς φαίνονται τα αρχεία. Τίποτα δεν φεύγει από τη συσκευή· το δεύτερο κουμπί τα σβήνει όλα (τα δικά σου αρχεία μένουν).',dumpMake:'Πρόσθεσε test PDF σε κάθε μάθημα',dumpRemove:'Διαγραφή όλων των test PDF',dumpMade:'Προστέθηκαν {n} test PDF· {m} μαθήματα είχαν ήδη.',dumpRemoved:'Διαγράφηκαν {n} test PDF.',dumpError:'Δεν έγινε.',dumpNoCourses:'Η λίστα μαθημάτων δεν έχει φορτώσει ακόμη.',dumpBusy:'Σε εξέλιξη…'});
// ---------------------------------------------------------------- D396 (I4 of D370, USER D307): where the box «Εικόνα → εξίσωση» opens, and what follows a reading
Object.assign(settingsWords.en,{imgtex:'Image → equation',imgPlace:'The box opens',ip_float:'Floating beside the page (default)',ip_tab:'As a tab',ip_window:'In a window of its own',imgAfter:'After a reading',ia_show:'Show it only (default)',ia_insert:'Also put it at the caret of the open solution',imgHint:'Wherever it opens, you can still drag it to another place or out into a window. «Insert» at the caret needs an open solution; without one the reading is only shown.'});
Object.assign(settingsWords.el,{imgtex:'Εικόνα → εξίσωση',imgPlace:'Το κουτί ανοίγει',ip_float:'Πλωτό δίπλα στη σελίδα (προεπιλογή)',ip_tab:'Ως καρτέλα',ip_window:'Σε δικό του παράθυρο',imgAfter:'Μετά από μια ανάγνωση',ia_show:'Μόνο να τη δείχνει (προεπιλογή)',ia_insert:'Και να τη βάζει στη θέση του κέρσορα της ανοιχτής λύσης',imgHint:'Όπου κι αν ανοίξει, μπορείς να το σύρεις αλλού ή έξω σε παράθυρο. Η εισαγωγή στον κέρσορα θέλει ανοιχτή λύση· χωρίς αυτήν η ανάγνωση μόνο εμφανίζεται.'});
let settingsDumpBusy=false;
function settingsDumpRow(){
    const row=node('div');row.className='settings-infra-row';
    const make=button('',e=>{e.preventDefault();settingsDump(true);});make.id='settings-dump-make';make.type='button';
    const remove=button('',e=>{e.preventDefault();settingsDump(false);});remove.id='settings-dump-remove';remove.type='button';
    const state=node('p');state.id='settings-dump-state';state.setAttribute('role','status');
    row.append(make,remove,state);return row;
}
async function settingsDump(make){
    const state=$('settings-dump-state');if(!state||settingsDumpBusy)return;
    const ids=(typeof data!=='undefined'&&data?.courses||[]).map(c=>c.id).filter(id=>typeof id==='string');
    if(make&&!ids.length){state.textContent=sw('dumpNoCourses');return;}
    settingsDumpBusy=true;state.textContent=sw('dumpBusy');
    try{
        if(make){const r=await api('/api/inbox/test-dump',{courses:ids.slice(0,500)});state.textContent=sw('dumpMade').replace('{n}',r.created).replace('{m}',r.existing);}
        else{const r=await api('/api/inbox/test-dump-remove',{});state.textContent=sw('dumpRemoved').replace('{n}',r.removed);}
        if(typeof inboxRefresh==='function')await inboxRefresh();
    }catch{state.textContent=sw('dumpError');}
    finally{settingsDumpBusy=false;}
}
function settingsOptions(id,values,current){const s=$(id);if(!s)return;s.replaceChildren(...values.map(([v,l])=>{const o=node('option',l);o.value=v;return o;}));s.value=current;}
function settingsLabels(){
    if(!$('settings-dialog'))return;
    $('settings-open').textContent='⚙ '+sw('open');
    $('settings-title').textContent=sw('title');$('settings-local').textContent=sw('local');
    for(const [id,key] of [['settings-courses','courses'],['settings-planner','planner'],['settings-experimental','experimental'],['settings-contribution','contribution'],['settings-forum','forum'],['settings-workspace','workspace'],['settings-infra','infra'],['settings-imgtex','imgtex'],['settings-testdump','testdump']])$(id).querySelector('legend').textContent=sw(key);
    $('settings-imgtex-place-label').textContent=sw('imgPlace');$('settings-imgtex-after-label').textContent=sw('imgAfter');$('settings-imgtex-hint').textContent=sw('imgHint');
    $('settings-dump-hint').textContent=sw('dumpHint');$('settings-dump-make').textContent=sw('dumpMake');$('settings-dump-remove').textContent=sw('dumpRemove');
    for(const [id,key] of [['settings-group','group'],['settings-basis','basis'],['settings-filter','filter'],['settings-attach','attach'],['settings-route','route'],['settings-license','license'],['settings-forum-window','forumWindow'],['settings-grouping','grouping'],['settings-font','font'],['settings-textsize','textsize'],['settings-theme','theme'],['settings-rail','rail'],['settings-rail-place','railPlace'],['settings-scene-engine','sceneEngine'],['settings-scene-quality','sceneQuality']])$(id+'-label').textContent=sw(key);
    for(const [id,key] of [['settings-drafts','drafts'],['settings-cache','cache'],['settings-omnibox','omnibox'],['settings-forum-keep','forumKeep'],['settings-fold','fold'],['settings-intro','intro']])$(id+'-label').querySelector('span').textContent=' '+sw(key);
    $('settings-relay-label').textContent=sw('relay');$('settings-forum-url-label').textContent=sw('forumUrl');$('settings-forum-search-label').textContent=sw('forumSearch');$('settings-forum-hint').textContent=sw('forumHint');$('settings-menu-hint').textContent=sw('menu');$('settings-menu-reset').textContent=sw('menuReset');$('settings-fav-hint').textContent=sw('favHint');$('settings-contrib-hint').textContent=sw('contribHint');$('settings-infra-url-label').textContent=sw('infraUrl');$('settings-infra-hint').textContent=sw('infraHint');$('settings-infra-check').textContent=sw('infraCheck');settingsInfraDraw();
    settingsDisplayLabels();$('settings-save').textContent=sw('save');$('settings-defaults').textContent=sw('defaults');$('settings-close').textContent=sw('close');
    settingsFill($('settings-dialog').open?settingsRead():settingsValue);
    settingsStatusDraw();
    settingsMenuMoreDraw(); // U2
    if(typeof chatNotifyDraw==='function')chatNotifyDraw(); // D357
    if(typeof feedRingDraw==='function')feedRingDraw(); // plan D (D360)
    if(typeof navModelSettingDraw==='function')navModelSettingDraw(); // D426
    settingsSceneDraw(); // D432
    if(typeof globeSettingDraw==='function')globeSettingDraw(); // D443
    if(typeof globeHarnessDraw==='function')globeHarnessDraw(); // D443: P0.6
    if($('menu-pick')?.open)settingsMenuPickDraw();
}
// D426 (USER 10/12/2026 14:35, «τις επιλογές του χρήστη σχετικά με το τι θα εμφανίζεται») and S2b: Settings ▸ «Τι εμφανίζεται»: the space, the course
// list hidden or pinned, and the parts of the screens the person keeps or hides (workspace.hide = the unticked ones; desmou/core/settings.py DISPLAY_PARTS).
const SETTINGS_DISPLAY=[['home.hero','sh_hero'],['home.favorites','sh_favs'],['home.news','sh_news'],['side.open','sh_open'],['side.filters','sh_filters'],['side.counts','sh_counts'],
    ['course.threads','sh_threads'],['course.forum','sh_forum'],['course.solutions','sh_solutions'],['status.bar','sh_status']];
Object.assign(settingsWords.en,{display:'What is shown',sp:'Space',sp_all:'Everything (as before)',sp_courses:'Courses',sp_community:'Community',cp:'Course list',cp_popup:'Hidden, opened by its «Show» tab',cp_pinned:'Always beside the menu',
    displayHint:'Unticked parts are hidden on this computer only; nothing is deleted. Alt+1, Alt+2, Alt+3 switch the space.',
    sh_hero:'Home: the picture',sh_favs:'Home: favourites',sh_news:'Home: what is new',sh_open:'Course list: open views',sh_filters:'Course list: filters',sh_counts:'Course list: counts',
    sh_threads:'Course page: related discussions',sh_forum:'Course page: the Forum tab',sh_solutions:'Course page: the Solutions tab',sh_status:'The status line at the bottom'});
Object.assign(settingsWords.el,{display:'Τι εμφανίζεται',sp:'Χώρος',sp_all:'Όλα μαζί (όπως πριν)',sp_courses:'Μαθήματα',sp_community:'Κοινότητα',cp:'Λίστα μαθημάτων',cp_popup:'Κρυφή, ανοίγει από το «Εμφάνιση»',cp_pinned:'Πάντα δίπλα στο μενού',
    displayHint:'Ό,τι δεν είναι επιλεγμένο κρύβεται μόνο σε αυτόν τον υπολογιστή· τίποτα δεν διαγράφεται. Alt+1, Alt+2, Alt+3 αλλάζουν χώρο.',
    sh_hero:'Αρχική: η εικόνα',sh_favs:'Αρχική: τα αγαπημένα',sh_news:'Αρχική: τι νέο',sh_open:'Λίστα μαθημάτων: ανοιχτές προβολές',sh_filters:'Λίστα μαθημάτων: φίλτρα',sh_counts:'Λίστα μαθημάτων: μετρήσεις',
    sh_threads:'Σελίδα μαθήματος: σχετικές συζητήσεις',sh_forum:'Σελίδα μαθήματος: η καρτέλα Forum',sh_solutions:'Σελίδα μαθήματος: η καρτέλα Λύσεις',sh_status:'Η γραμμή κατάστασης κάτω'});
function settingsDisplayChecks(){const box=node('div');box.className='settings-display';for(const [id] of SETTINGS_DISPLAY){const label=node('label'),c=node('input');c.type='checkbox';c.id='settings-show-'+id.replace('.','-');label.id=c.id+'-label';label.append(c,node('span'));box.append(label);}return box;}
function settingsDisplayLabels(){if(!$('settings-display'))return;$('settings-display').querySelector('legend').textContent=sw('display');$('settings-space-label').textContent=sw('sp');$('settings-courses-panel-label').textContent=sw('cp');$('settings-display-hint').textContent=sw('displayHint');
    for(const [id,key] of SETTINGS_DISPLAY){const l=$('settings-show-'+id.replace('.','-')+'-label');if(l)l.querySelector('span').textContent=' '+sw(key);}}
function settingsFill(v=settingsValue){
    if(!$('settings-dialog'))return;
    settingsOptions('settings-group',[['none',sw('g_none')],['semester',sw('g_semester')],['year',sw('g_year')]],v.course_list.group);
    settingsOptions('settings-basis',[['study',sw('b_study')],['exam',sw('b_exam')]],v.course_list.year_basis);
    settingsOptions('settings-filter',[['all',sw('f_all')],['favorites',sw('f_favorites')],['material',sw('f_material')]],v.course_list.filter);
    $('settings-drafts').checked=v.planner.crash_safe_drafts;
    settingsOptions('settings-attach',[['full',sw('a_full')],['targeted',sw('a_targeted')]],v.experimental.attach_render);
    $('settings-cache').checked=v.experimental.static_cache;$('settings-omnibox').checked=v.experimental.native_omnibox;
    settingsOptions('settings-route',[['maintainer',sw('r_maintainer')],['relay',sw('r_relay')]],v.contribution.route);
    $('settings-relay').value=v.contribution.relay_url;
    settingsOptions('settings-license',SETTINGS_LICENSES.map(x=>[x,x]),v.contribution.license);
    $('settings-forum-url').value=v.forum.url;$('settings-forum-search').value=v.forum.search;
    settingsOptions('settings-forum-window',[['browser',sw('w_browser')],['app',sw('w_app')]],v.forum.window);$('settings-forum-keep').checked=v.forum.keep_signin;
    settingsOptions('settings-grouping',[['course',sw('gr_course')],['kind',sw('gr_kind')],['manual',sw('gr_manual')]],v.workspace.grouping);$('settings-fold').checked=v.workspace.collapse_others;
    settingsOptions('settings-font',[['system',sw('ft_system')],['classic',sw('ft_classic')],['legible',sw('ft_legible')]],v.workspace.font);
    settingsOptions('settings-textsize',[['small',sw('ts_small')],['normal',sw('ts_normal')],['large',sw('ts_large')],['larger',sw('ts_larger')],['largest',sw('ts_largest')]],v.workspace.text_size);
    settingsOptions('settings-theme',[['system',sw('th_system')],['light',sw('th_light')],['dim',sw('th_dim')],['dark',sw('th_dark')],['black',sw('th_black')]],v.workspace.theme||'system');
    $('settings-intro').checked=v.workspace.intro!==false; // D384
    const sceneModes=legacyIbiza() ? [['street','street'],['miami-3d','miami'],['ibiza-poster','poster'],['classic-scene','classic'],['photo-film','film'],['still','still'],['deprecated-procedural','new']]
      : [['ibiza-poster','firefly'],['miami-3d','miami'],['classic-scene','classic'],['deprecated-procedural','new']];
    settingsOptions('settings-scene-engine',sceneModes.map(([id,label])=>[id,sw('se_'+label)]),oceanSceneSelection(v.workspace));
    settingsOptions('settings-scene-quality',[['auto',sw('sq_auto')],['low','Low'],['medium','Medium'],['high','High'],['ultra','Ultra']],v.workspace.scene_quality||'auto');
    if(typeof globeSettingDraw==='function')globeSettingDraw(v.workspace.globe||'off'); // D443
    settingsOptions('settings-rail',[['color',sw('rl_color')],['mono',sw('rl_mono')]],v.workspace.rail==='mono'?'mono':'color'); // D385; colour first, the default since S2
    settingsOptions('settings-rail-place',[['left',sw('rp_left')],['top',sw('rp_top')]],v.workspace.rail_place==='top'?'top':'left'); // S2 (D412 (3))
    settingsOptions('settings-space',[['all',sw('sp_all')],['courses',sw('sp_courses')],['community',sw('sp_community')]],['courses','community'].includes(v.workspace.space)?v.workspace.space:'all'); // S2b
    settingsOptions('settings-courses-panel',[['popup',sw('cp_popup')],['pinned',sw('cp_pinned')]],v.workspace.courses_panel==='pinned'?'pinned':'popup'); // D426
    for(const [id] of SETTINGS_DISPLAY){const c=$('settings-show-'+id.replace('.','-'));if(c)c.checked=!(v.workspace.hide||[]).includes(id);} // D426
    settingsOptions('settings-imgtex-place',[['float',sw('ip_float')],['tab',sw('ip_tab')],['window',sw('ip_window')]],['tab','window'].includes(v.imgtex?.place)?v.imgtex.place:'float'); // D396
    settingsOptions('settings-imgtex-after',[['show',sw('ia_show')],['insert',sw('ia_insert')]],v.imgtex?.after==='insert'?'insert':'show');
    $('settings-infra-url').value=v.infra?.url||'';
    settingsRelayState();
}
function settingsRelayState(){const on=$('settings-route')?.value==='relay';$('settings-relay').required=on;}
function settingsRead(){
    const v=settingsCopy();
    v.course_list.group=$('settings-group').value;v.course_list.year_basis=$('settings-basis').value;v.course_list.filter=$('settings-filter').value;
    v.planner.crash_safe_drafts=$('settings-drafts').checked;
    v.experimental.attach_render=$('settings-attach').value;v.experimental.static_cache=$('settings-cache').checked;v.experimental.native_omnibox=$('settings-omnibox').checked;
    v.contribution.route=$('settings-route').value;v.contribution.relay_url=$('settings-relay').value.trim();v.contribution.license=$('settings-license').value;
    v.forum.url=$('settings-forum-url').value.trim();v.forum.search=$('settings-forum-search').value.trim();
    v.forum.window=$('settings-forum-window').value;v.forum.keep_signin=$('settings-forum-keep').checked;
    v.workspace.grouping=$('settings-grouping').value;v.workspace.collapse_others=$('settings-fold').checked;v.workspace.font=$('settings-font').value;v.workspace.text_size=$('settings-textsize').value;v.workspace.theme=$('settings-theme').value;v.workspace.intro=$('settings-intro').checked;v.workspace.scene_engine=$('settings-scene-engine').value;v.workspace.scene=['street','miami-3d','classic-scene','deprecated-procedural'].includes(v.workspace.scene_engine);v.workspace.scene_quality=$('settings-scene-quality')?.value||'auto';v.workspace.globe=$('settings-globe')?.value||v.workspace.globe||'off';v.workspace.rail=$('settings-rail').value;
    v.workspace.rail_chosen=settingsValue.workspace.rail_chosen===true||v.workspace.rail!==settingsValue.workspace.rail;v.workspace.rail_place=$('settings-rail-place').value==='top'?'top':'left'; // S2: a picked colour is a choice that stays
    v.workspace.space=['courses','community'].includes($('settings-space')?.value)?$('settings-space').value:'all';v.workspace.courses_panel=$('settings-courses-panel')?.value==='pinned'?'pinned':'popup'; // S2b, D426
    v.workspace.hide=SETTINGS_DISPLAY.map(([id])=>id).filter(id=>$('settings-show-'+id.replace('.','-'))&&!$('settings-show-'+id.replace('.','-')).checked); // D426
    v.infra={url:$('settings-infra-url').value.trim()}; // track G (D322)
    v.imgtex={place:$('settings-imgtex-place').value,after:$('settings-imgtex-after').value}; // D396
    // Course links on another host than the (new) Forum address are dropped, and said so.
    const host=forumHost(v.forum.url);let dropped=0;
    for(const [id,link] of Object.entries(v.forum.courses))if(!host||forumHost(link)!==host){delete v.forum.courses[id];dropped++;}
    settingsDroppedOf.set(v,dropped);
    return v;
}
function settingsStatusDraw(){const s=$('settings-status');if(s)s.textContent=settingsMessage?sw(settingsMessage,settingsMessageN):settingsStatus==='unsupported'?sw('unsupported'):'';}
function settingsOpen(focus){const d=$('settings-dialog');if(!d)return;settingsMessage='';settingsFill();settingsSceneCheck();if(typeof globeCoreCheck==='function')globeCoreCheck();if(typeof navModelSettingDraw==='function')navModelSettingDraw();if(typeof chatNotifyDraw==='function')chatNotifyDraw();if(typeof feedRingDraw==='function')feedRingDraw();settingsStatusDraw();if(!d.open)d.showModal();($(typeof focus==='string'&&focus)||$('settings-group')).focus();}

// ---------------------------------------------------------------- R-18 crash-safe drafts
// Unsaved planner forms (the same test as plannerHasUnsaved) are written to the private
// store at most every 2 s while they change, and removed when nothing is unsaved. They are
// offered again in the first planner view that loads after a restart.
const PLANNER_DRAFT_MS=2000;
let plannerDraftTimer=0,plannerDraftLast='{}',plannerDraftWriting=false,plannerDraftAgain=false,plannerDraftsRestored=false;
function plannerDraftsCollect(){
    const forms={};
    for(const t of (typeof dockTabs==='function'?dockTabs():[]))if(t.kind==='planner'&&t.planner)
        for(const [k,v] of t.planner.forms)if(!['choices','favoriteFilter'].includes(k)&&t.planner.baselines.get(k)!==JSON.stringify(v))forms[k]=v;
    return forms;
}
function plannerDraftsSchedule(){
    const on=settingsLoaded&&settingsValue.planner.crash_safe_drafts&&!childNonce;
    if(on&&!plannerDraftTimer)plannerDraftTimer=setInterval(plannerDraftsTick,PLANNER_DRAFT_MS);
    if(!on&&plannerDraftTimer){clearInterval(plannerDraftTimer);plannerDraftTimer=0;}
}
// Also called right after a planner save, so a saved form does not come back as a draft.
async function plannerDraftsTick(){
    if(!settingsLoaded||!settingsValue.planner.crash_safe_drafts||childNonce||!connected)return;
    if(plannerDraftWriting){plannerDraftAgain=true;return;}
    const forms=plannerDraftsCollect(),raw=JSON.stringify(forms);
    if(raw===plannerDraftLast)return;
    plannerDraftWriting=true;
    try{await api('/api/planner-drafts',{forms:Object.keys(forms).length?forms:null});plannerDraftLast=raw;}catch{}
    finally{plannerDraftWriting=false;if(plannerDraftAgain){plannerDraftAgain=false;plannerDraftsTick();}}
}
async function plannerDraftsClear(){plannerDraftLast='{}';try{await api('/api/planner-drafts',{forms:null});}catch{}}
// Called by plannerLoad after the first successful read of the private planner.
async function plannerDraftsRestore(p){
    if(plannerDraftsRestored||childNonce)return;
    plannerDraftsRestored=true;
    let stored;try{stored=(await api('/api/planner-drafts')).forms;}catch{return;}
    const keys=[];
    for(const [key,draft] of Object.entries(stored||{})){
        const [kind,id]=key.split(':');
        const row=id==='new'?null:(p.record?.records[kind]||[]).find(r=>r.entity_id===id);
        if(id!=='new'&&!row)continue; // the record was deleted meanwhile
        if(row&&JSON.stringify(row.value)===JSON.stringify(draft))continue; // saved after all
        p.forms.set(key,draft);p.baselines.set(key,'"recovered"');keys.push(key);
        if(id!=='new'&&!p.editing[kind])p.editing[kind]=id;
    }
    plannerDraftLast=JSON.stringify(plannerDraftsCollect());
    if(keys.length){p.recovered=keys;if(p.panel?.isConnected)plannerDraw(p);}
}
function plannerDraftsNotice(root,p){
    p.recovered=p.recovered?.filter(k=>p.forms.has(k));
    if(!p.recovered?.length)return;
    const box=node('p');box.className='planner-recovered';box.setAttribute('role','status');
    box.append(node('span',sw('recovered',p.recovered.length)+' '),button(sw('discard'),()=>{for(const k of p.recovered){p.forms.delete(k);p.baselines.delete(k);}p.recovered=null;plannerDraw(p);plannerDraftsTick();}));
    root.append(box);
}

// ---------------------------------------------------------------- D087 targeted attach render
// Opt-in (PROPOSED): when a separate window attaches, render only its group; the main
// window was already re-rendered when the view left it. A saved window reopened from its
// frame, or a missing view, falls back to the full render.
function settingsAttachRender(host){
    if(settingsValue.experimental.attach_render!=='targeted'||dockFrames.has(host.g))return render();
    const g=dockGroup(host.g),t=g&&dockVisible(g).find(v=>v.id===g.active);
    if(!t||!host.section)return render();
    host.section.dataset.group=g.id;
    dockRenderGroup(g,host.section,t);
    windowsRenderTitles();
    windowMenuUpdate();
}

// ---------------------------------------------------------------- USER D250: the left menu's order
// The person moves a button of the left menu by dragging it onto another one (it takes that
// place) or with Alt+↑ / Alt+↓ while it has the focus; the order is a private setting, the
// buttons keep their names and actions, and buttons DesMou adds later follow in its own order.
const SETTINGS_MENU_IDS=['home','help','features','reload','sync','cancel','planner','navigator','forum','discord','web','chat','feed','inbox','docs','organize','github','profile']; // = desmou.core.settings.MENU_IDS
function settingsMenuOrder(saved){
    const known=SETTINGS_MENU_IDS.filter(id=>$(id)),own=(Array.isArray(saved)?saved:[]).filter(id=>known.includes(id));
    return [...own,...known.filter(id=>!own.includes(id))];
}
function settingsMenuShow(order){
    const nav=document.querySelector('aside nav');if(!nav)return;
    const now=[...nav.querySelectorAll(':scope > button')].map(b=>b.id).filter(id=>order.includes(id));
    if(now.join()===order.filter(id=>$(id)?.parentElement===nav).join())return; // nothing moves, the focus stays
    const focused=document.activeElement;
    for(const id of order){const b=$(id);if(b&&b.parentElement===nav)nav.append(b);}
    if(focused&&nav.contains(focused)&&document.activeElement!==focused)focused.focus(); // moving a node drops its focus
}
function settingsMenuApply(){settingsMenuShow(settingsMenuOrder(settingsValue?.workspace?.menu));settingsMenuVisibility();}
// The order on the screen (it runs ahead of the save, and goes back if the save fails).
function settingsMenuShown(){const nav=document.querySelector('aside nav');return nav?[...nav.querySelectorAll(':scope > button')].map(b=>b.id).filter(id=>SETTINGS_MENU_IDS.includes(id)):[];}
let settingsMenuPending=null,settingsMenuSaving=false;
async function settingsMenuSave(order){
    if(!settingsLoaded){settingsMenuApply();return false;}
    // A move made while the previous one is still being saved is saved right after it.
    if(settingsMenuSaving||settingsBusy){settingsMenuPending=order;if(!settingsMenuSaving)setTimeout(()=>{const o=settingsMenuPending;settingsMenuPending=null;if(o)settingsMenuSave(o);},150);return false;}
    settingsMenuSaving=true;
    let ok=false;
    try{
        const next=settingsCopy(),plain=SETTINGS_MENU_IDS.filter(id=>$(id));
        next.workspace.menu=order.join()===plain.join()?[]:order; // DesMou's own order is stored as []
        ok=await settingsSave(next);
    }finally{settingsMenuSaving=false;}
    const pending=settingsMenuPending;settingsMenuPending=null;
    if(pending)return settingsMenuSave(pending);
    if(!ok)settingsMenuApply();
    return ok;
}
// Moves `id` to the place of `target` (before it when coming from below, after it from above).
function settingsMenuMove(id,target){
    const order=settingsMenuShown(),from=order.indexOf(id),to=order.indexOf(target);
    if(from<0||to<0||from===to)return null;
    order.splice(from,1);order.splice(to,0,id);
    return order;
}
// ---------------------------------------------------------------- USER D271, U2 (D272): the left menu's buttons shown or hidden
// A discreet ▾ under the menu: «All buttons», «Only the chosen», «Choose buttons…» (a checklist in
// the menu's order) and «↺ Original order». The choice is private, like the order; a hidden button
// keeps its place and its action, is listed by Ctrl+K and is shown for a moment by the Navigator;
// at least one button always stays.
function settingsMenuHiddenNow(w,present){
    if(!w||!w.menu_only)return [];
    const hide=(Array.isArray(w.menu_hidden)?w.menu_hidden:[]).filter(id=>present.includes(id));
    return hide.length>=present.length?[]:hide; // never an empty menu
}
function settingsMenuPresent(){return SETTINGS_MENU_IDS.filter(id=>$(id));}
function settingsMenuVisibility(){
    const present=settingsMenuPresent(),hide=new Set(settingsMenuHiddenNow(settingsValue?.workspace,present));
    for(const id of present){
        const b=$(id),off=hide.has(id);
        b.classList.remove('menu-peek');
        if(off){if(document.activeElement===b)$('menu-more')?.focus();b.hidden=true;b.dataset.menuHidden='1';}
        else{b.hidden=false;delete b.dataset.menuHidden;}
    }
    settingsMenuMoreDraw();
}
// The Navigator's «show me» on a hidden button: shown, marked, until the tour closes.
function settingsMenuPeek(selector){
    if(!selector)return;
    let list;try{list=document.querySelectorAll(selector);}catch{return;}
    for(const b of list)if(b.dataset?.menuHidden&&b.hidden){b.hidden=false;b.classList.add('menu-peek');}
}
function settingsMenuFold(text){return String(text||'').normalize('NFD').replace(/[̀-ͯ]/g,'').toLowerCase().trim();}
// The hidden buttons whose words contain the query (all of them for an empty one), for Ctrl+K.
function settingsMenuHiddenButtons(query){
    const q=settingsMenuFold(query);
    return settingsMenuHiddenNow(settingsValue?.workspace,settingsMenuPresent()).map(id=>({id,label:settingsMenuLabel(id)})).filter(m=>!q||settingsMenuFold(m.label).includes(q));
}
function settingsMenuLabel(id){return ($(id)?.textContent||id).trim();}
function settingsMenuMoreBoot(nav){
    if($('menu-more'))return;
    const wrap=node('div');wrap.className='menu-more-wrap';
    const more=button('',()=>settingsMenuPop(!$('menu-more-pop')));more.id='menu-more';more.type='button';
    more.setAttribute('aria-haspopup','menu');more.setAttribute('aria-expanded','false');
    more.addEventListener('keydown',e=>{if(e.key==='ArrowDown'&&!$('menu-more-pop')){e.preventDefault();settingsMenuPop(true);}});
    wrap.append(more);nav.after(wrap);settingsMenuMoreDraw();
}
function settingsMenuMoreDraw(){
    const more=$('menu-more');if(!more)return;
    const n=settingsMenuHiddenNow(settingsValue?.workspace,settingsMenuPresent()).length,label=sw('menuMore')+(n?' · '+sw('menuHiddenN',n):'');
    more.textContent=n?sw('menuMoreN',n):'▾';more.setAttribute('aria-label',label);more.title=label;
}
// Saves workspace fields; a change made while another save runs follows it.
let settingsWorkspacePending=null;
async function settingsWorkspaceSave(patch){
    if(!settingsLoaded)return false;
    // A newer choice must not overtake a space still awaiting its timer.
    if(settingsBusy||settingsMenuSaving||(patch.space&&settingsWorkspacePending?.space)){
        const first=!settingsWorkspacePending;settingsWorkspacePending={...(settingsWorkspacePending||{}),...patch};
        if(first)setTimeout(()=>{const p=settingsWorkspacePending;settingsWorkspacePending=null;if(p)settingsWorkspaceSave(p);},150);
        return false;
    }
    const next=settingsCopy();Object.assign(next.workspace,patch);
    if(next.workspace.menu_hidden.length>=SETTINGS_MENU_IDS.length)return false;
    const ok=await settingsSave(next);
    if(!ok)settingsMenuApply();
    return ok;
}
function settingsMenuPop(open){
    $('menu-more-pop')?.remove();removeEventListener('pointerdown',settingsMenuOutside,true);
    const more=$('menu-more');if(!more)return;
    more.setAttribute('aria-expanded',String(!!open));
    if(!open)return;
    const w=settingsValue.workspace,hiddenN=(w.menu_hidden||[]).length,pop=node('div');
    pop.id='menu-more-pop';pop.setAttribute('role','menu');pop.setAttribute('aria-label',sw('menuMore'));
    const item=(role,label,run,checked,disabled)=>{
        const b=button(label,()=>{settingsMenuPop(false);more.focus();run();});b.type='button';b.setAttribute('role',role);b.tabIndex=-1;
        if(checked!==undefined)b.setAttribute('aria-checked',String(!!checked));
        if(disabled){b.disabled=true;b.setAttribute('aria-disabled','true');}
        return b;
    };
    const line=node('hr');line.setAttribute('role','separator');
    pop.append(
        item('menuitemradio',sw('menuAll'),()=>settingsWorkspaceSave({menu_only:false}),!w.menu_only),
        item('menuitemradio',hiddenN?sw('menuOnlyN',hiddenN):sw('menuOnly'),()=>hiddenN?settingsWorkspaceSave({menu_only:true}):settingsMenuPick(),!!w.menu_only),
        line,
        item('menuitem',sw('menuPick'),()=>settingsMenuPick()),
        item('menuitem',sw('menuOrder'),()=>settingsMenuSave([]),undefined,!(w.menu||[]).length));
    if(typeof railSet==='function'){ // S2a (D412 (3)): the same as dragging the rail by its ⠿, by keyboard
        const line2=node('hr');line2.setAttribute('role','separator');
        pop.append(line2,item('menuitemradio',hvw('toLeft'),()=>railSet('left'),w.rail_place!=='top'),item('menuitemradio',hvw('toTop'),()=>railSet('top'),w.rail_place==='top'));
    }
    pop.addEventListener('keydown',e=>{
        const items=[...pop.querySelectorAll('button:not(:disabled)')],k=items.indexOf(document.activeElement);
        if(e.key==='ArrowDown'||e.key==='ArrowUp'){e.preventDefault();items[(k+(e.key==='ArrowDown'?1:items.length-1))%items.length]?.focus();}
        else if(e.key==='Home'||e.key==='End'){e.preventDefault();items[e.key==='Home'?0:items.length-1]?.focus();}
        else if(e.key==='Escape'){e.preventDefault();e.stopPropagation();settingsMenuPop(false);more.focus();}
        else if(e.key==='Tab')settingsMenuPop(false);
    });
    more.parentElement.append(pop);
    addEventListener('pointerdown',settingsMenuOutside,true);
    (pop.querySelector('[aria-checked="true"]:not(:disabled)')||pop.querySelector('button:not(:disabled)'))?.focus();
}
function settingsMenuOutside(e){const wrap=$('menu-more')?.parentElement;if(wrap&&!wrap.contains(e.target))settingsMenuPop(false);}
function settingsMenuPick(){
    let d=$('menu-pick');
    if(!d){d=node('dialog');d.id='menu-pick';d.setAttribute('aria-labelledby','menu-pick-title');d.addEventListener('close',()=>$('menu-more')?.focus());document.body.append(d);}
    settingsMenuPickDraw();
    if(!d.open)d.showModal();
    d.querySelector('input:not(:disabled)')?.focus();
}
function settingsMenuPickDraw(){
    const d=$('menu-pick');if(!d)return;
    const w=settingsValue.workspace,order=settingsMenuShown(),hidden=new Set(w.menu_only?(w.menu_hidden||[]):[]),shownN=order.filter(id=>!hidden.has(id)).length;
    const h=node('h2',sw('menuPickTitle'));h.id='menu-pick-title';
    const hint=node('p',sw('menuPickHint'));hint.className='settings-hint';
    const list=node('ul');list.className='menu-pick-list';
    for(const id of order){
        const li=node('li'),label=node('label'),c=node('input');c.type='checkbox';c.checked=!hidden.has(id);c.dataset.menuPick=id;
        if(c.checked&&shownN===1)c.disabled=true; // the last button shown stays
        c.addEventListener('change',async()=>{
            const now=settingsValue.workspace,next=new Set(now.menu_only?(now.menu_hidden||[]):[]);
            if(c.checked)next.delete(id);else next.add(id);
            await settingsWorkspaceSave({menu_hidden:SETTINGS_MENU_IDS.filter(x=>next.has(x)),menu_only:true});
            settingsMenuPickDraw();d.querySelector(`[data-menu-pick="${CSS.escape(id)}"]`)?.focus();
        });
        label.append(c,node('span',settingsMenuLabel(id)));li.append(label);list.append(li);
    }
    const done=button(sw('menuPickDone'),()=>d.close());done.type='button';done.id='menu-pick-done';
    d.replaceChildren(h,hint,list,done);
}

function settingsMenuBoot(){
    const nav=document.querySelector('aside nav');if(!nav||nav.dataset.menuBoot)return;
    nav.dataset.menuBoot='1';
    settingsMenuMoreBoot(nav); // U2 (D272)
    // USER D257: dragged with pointer events, not the browser's drag and drop, which Firefox does
    // not start on a <button>; the same in every engine, and with a pen or a finger.
    const mark=(b,on)=>b?.classList.toggle('menu-drop',on);
    const over=(e)=>{const t=document.elementFromPoint(e.clientX,e.clientY)?.closest?.('aside nav > button');return t&&SETTINGS_MENU_IDS.includes(t.id)?t:null;};
    let drag=null;
    const end=(e,drop)=>{
        const d=drag;if(!d)return;drag=null;
        removeEventListener('pointermove',move,true);removeEventListener('pointerup',up,true);removeEventListener('pointercancel',cancel,true);
        d.b.classList.remove('menu-dragging');nav.querySelectorAll('.menu-drop').forEach(x=>mark(x,false));
        if(!d.live)return;
        // A drag is not a click: the click that may follow it is not passed on.
        const stop=(c)=>{c.preventDefault();c.stopImmediatePropagation();};
        nav.addEventListener('click',stop,{capture:true,once:true});setTimeout(()=>nav.removeEventListener('click',stop,{capture:true}),0);
        const t=drop?over(e):null;
        if(t&&t!==d.b){const order=settingsMenuMove(d.b.id,t.id);if(order){settingsMenuShow(order);settingsMenuSave(order);}}
    };
    const move=(e)=>{
        const d=drag;if(!d||e.pointerId!==d.pointer)return;
        if(!d.live){if(Math.hypot(e.clientX-d.x,e.clientY-d.y)<6)return;d.live=true;d.b.classList.add('menu-dragging');}
        e.preventDefault();
        const t=over(e);nav.querySelectorAll('.menu-drop').forEach(x=>{if(x!==t)mark(x,false);});
        if(t&&t!==d.b)mark(t,true);
    };
    const up=(e)=>{if(drag&&e.pointerId===drag.pointer)end(e,true);};
    const cancel=(e)=>{if(drag&&e.pointerId===drag.pointer)end(e,false);};
    for(const b of nav.querySelectorAll(':scope > button')){
        if(!SETTINGS_MENU_IDS.includes(b.id))continue;
        b.addEventListener('pointerdown',e=>{
            if(e.button!==0||drag)return;
            drag={b,pointer:e.pointerId,x:e.clientX,y:e.clientY,live:false};
            addEventListener('pointermove',move,true);addEventListener('pointerup',up,true);addEventListener('pointercancel',cancel,true);
        });
        b.addEventListener('keydown',e=>{
            if(!e.altKey||e.ctrlKey||e.metaKey||(e.key!=='ArrowUp'&&e.key!=='ArrowDown'))return;
            e.preventDefault();
            const order=settingsMenuShown().filter(id=>!$(id).hidden),i=order.indexOf(b.id),j=i+(e.key==='ArrowUp'?-1:1); // U2: past hidden buttons
            if(i<0||j<0||j>=order.length)return;
            const next=settingsMenuMove(b.id,order[j]);if(!next)return;
            settingsMenuShow(next);b.focus();settingsMenuSave(next);
        });
    }
}
