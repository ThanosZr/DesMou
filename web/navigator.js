'use strict';
// R53 app-native Navigator (USER, iteration 10): local and offline. It understands short
// Greek or English requests with rules (accent- and case-free stems, a bounded topic lexicon
// EN/EL -> course words), finds courses, exams, files, the user's private planner records and
// guides, and proposes actions. Nothing runs without the user's click or Enter on the
// proposal ("Κάνε το"), nothing leaves the device and nothing is generated: every answer is
// built from data already in this workspace and says why it matched. New features register
// their own intents and guides (navigatorRegister / navigatorGuide).
const NAV_WORDS={en:{title:'Navigator',local:'Local · offline · nothing leaves this device',placeholder:'Ask anything: “add linear algebra to my favourites”, “past exams of signals 2024”, “how do I upload a solution?”',send:'Ask',you:'You',why:'Why: ',doIt:'Do it',show:'Show me',open:'Open',preview:'Preview',which:'Which one do you mean?',none:'I did not find this. Closest results:',nothing:'Nothing matched. Try one of these:',done:'Done.',failed:'That did not work; nothing was changed.',next:'Next',back:'Back',close:'Close',step:'Step {n}',missing:'This element is not on screen right now.',cap:'I can open courses and exams, find files and your own notes, manage favourites, windows and settings, and show you step by step where to click.',fav_add:'Add “{n}” to favourites',fav_remove:'Remove “{n}” from favourites',fav_already:'“{n}” is already a favourite.',fav_not:'“{n}” is not a favourite.',fav_list:'Your favourite courses:',fav_empty:'No favourite courses yet. Ask e.g. “add linear algebra to favourites”, or press ☆ on a course page.',fav_only:'Show only favourites in the course list',course_open:'Open course',course_suggest:'Courses that match:',exams:'Exams of “{n}”',exams_none:'No exam dates of “{n}” in the local cache{y}.',exam_open:'Open with year {n}',files:'Files of “{n}”',files_none:'No files of “{n}” in the local cache{y}.',notes:'In your private planner:',notes_none:'Nothing in your private planner matches.',planner_open:'Open in planner',view_open:'Open {n}',windows_back:'Return every separate window and view to its default position',detach:'Open “{n}” in a separate window',close_view:'Close “{n}”',lang_set:'Switch the language to {n}',group_set:'Group the course list: {n}',forum_course:'Forum discussions of “{n}”',forum_open:'Open the Forum',forum_none:'No Forum address yet: set it in Settings → Forum.',forum_nolink:'No discussion link for this course yet: add it in the Forum view (or a search address in Settings → Forum).',search:'Search results:',year:' for {n}',g_none:'no grouping',g_semester:'by semester',g_year_study:'by year of study',g_year_exam:'by newest exam year',v_planner:'the planner',v_help:'Help',v_home:'Home',v_settings:'Settings',v_forum:'the Forum view',v_inbox:'the Inbox',v_navigator:'the Navigator',v_docs:'Documents',doc_new:'New solution draft (Markdown) for “{n}”',doc_new_tex:'New LaTeX solution for “{n}”'},
el:{title:'Navigator',local:'Τοπικό · offline · τίποτα δεν φεύγει από τη συσκευή',placeholder:'Ρώτα ό,τι θες: «βάλε τη γραμμική άλγεβρα στα αγαπημένα», «παλιά θέματα σήματα 2024», «πώς ανεβάζω μια λύση;»',send:'Ρώτα',you:'Εσύ',why:'Γιατί: ',doIt:'Κάνε το',show:'Δείξε μου',open:'Άνοιγμα',preview:'Προεπισκόπηση',which:'Ποιο εννοείς;',none:'Δεν το βρήκα ακριβώς. Πλησιέστερα αποτελέσματα:',nothing:'Δεν βρέθηκε κάτι. Δοκίμασε κάποιο από αυτά:',done:'Έγινε.',failed:'Δεν έγινε· δεν άλλαξε τίποτα.',next:'Επόμενο',back:'Πίσω',close:'Κλείσιμο',step:'Βήμα {n}',missing:'Αυτό το στοιχείο δεν φαίνεται τώρα στην οθόνη.',cap:'Μπορώ να ανοίγω μαθήματα και εξετάσεις, να βρίσκω αρχεία και τις σημειώσεις σου, να διαχειρίζομαι αγαπημένα, παράθυρα και ρυθμίσεις και να σου δείχνω βήμα-βήμα πού να πατήσεις.',fav_add:'Προσθήκη «{n}» στα αγαπημένα',fav_remove:'Αφαίρεση «{n}» από τα αγαπημένα',fav_already:'Το «{n}» είναι ήδη στα αγαπημένα.',fav_not:'Το «{n}» δεν είναι στα αγαπημένα.',fav_list:'Τα αγαπημένα σου μαθήματα:',fav_empty:'Δεν έχεις ακόμη αγαπημένα μαθήματα. Πες π.χ. «βάλε τη γραμμική άλγεβρα στα αγαπημένα» ή πάτα ☆ στη σελίδα ενός μαθήματος.',fav_only:'Εμφάνιση μόνο των αγαπημένων στη λίστα μαθημάτων',course_open:'Άνοιγμα μαθήματος',course_suggest:'Μαθήματα που ταιριάζουν:',exams:'Εξετάσεις «{n}»',exams_none:'Δεν υπάρχουν ημερομηνίες εξετάσεων του «{n}» στην τοπική cache{y}.',exam_open:'Άνοιγμα με έτος {n}',files:'Αρχεία «{n}»',files_none:'Δεν υπάρχουν αρχεία του «{n}» στην τοπική cache{y}.',notes:'Στον ιδιωτικό σου planner:',notes_none:'Τίποτα στον ιδιωτικό σου planner δεν ταιριάζει.',planner_open:'Άνοιγμα στον planner',view_open:'Άνοιγμα: {n}',windows_back:'Επιστροφή όλων των ξεχωριστών παραθύρων και views στη θέση τους',detach:'Άνοιγμα «{n}» σε ξεχωριστό παράθυρο',close_view:'Κλείσιμο «{n}»',lang_set:'Αλλαγή γλώσσας σε {n}',group_set:'Ομαδοποίηση λίστας μαθημάτων: {n}',forum_course:'Συζητήσεις στο Forum για «{n}»',forum_open:'Άνοιγμα του Forum',forum_none:'Δεν έχει οριστεί διεύθυνση Forum: Ρυθμίσεις → Forum.',forum_nolink:'Δεν υπάρχει ακόμη σύνδεσμος συζήτησης για αυτό το μάθημα: πρόσθεσέ τον στο view Forum (ή διεύθυνση αναζήτησης στις Ρυθμίσεις → Forum).',search:'Αποτελέσματα αναζήτησης:',year:' για το {n}',g_none:'χωρίς ομαδοποίηση',g_semester:'ανά εξάμηνο',g_year_study:'ανά έτος σπουδών',g_year_exam:'ανά πιο πρόσφατο έτος εξέτασης',v_planner:'planner',v_help:'Βοήθεια',v_home:'Αρχική',v_settings:'Ρυθμίσεις',v_forum:'Forum',v_inbox:'τα Εισερχόμενα',v_navigator:'Navigator',v_docs:'τα Έγγραφα',doc_new:'Νέο πρόχειρο λύσης (Markdown) για «{n}»',doc_new_tex:'Νέα λύση LaTeX για «{n}»'}};
const nw=(k,n,y)=>{const s=(NAV_WORDS[typeof lang==='string'&&lang==='el'?'el':'en'][k])||k;return s.replace('{n}',n===undefined?'':String(n)).replace('{y}',y===undefined?'':String(y));};

// ---------------------------------------------------------------- text
const NAV_STOP=new Set('και η ο το τα της την τον των του στο στη στην στον στα στις στους σε για με απο από μου σου μας ενα ενας μια μιας ειναι θα να τι που πως πού πώς ποιο ποια ποιος οτι αν οχι ναι the a an of to in on for and or my me i is are do does with from at by it this that please what which how where can you'.split(' ').map(navNorm));
function navNorm(s){return String(s??'').normalize('NFD').replace(/\p{M}/gu,'').toLowerCase().replace(/ς/g,'σ').replace(/[^\p{L}\p{N}]+/gu,' ').trim();}
function navTokens(s){return navNorm(s).split(' ').filter(Boolean);}
// A query token matches a cue stem when it starts with it ("αγαπημ" ~ αγαπημένα/αγαπημένο).
const navCue=c=>c.replace(/ς/g,'σ');
const navHas=(q,cues)=>cues.some(c=>(c=navCue(c)).includes(' ')?(' '+q.norm+' ').includes(' '+c):q.tokens.some(t=>t.startsWith(c)));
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
const NAV_FUNCTION_WORDS=['βαλ','προσθ','αφαιρ','βγαλ','αγαπημ','favo','favou','add','remove','show','open','close','ανοιξ','κλεισ','δειξ','θελ','want','θεμα','εξετα','exam','past','παλι','αρχει','file','pdf','λυσ','solution','σημειωσ','note','forum','φορουμ','συζητ','discuss','παραθυρ','window','οθον','screen','νεο','new','ξεχωρ','separate','μαθημ','course','planner','ρυθμισ','setting','πως','how','where','ψαξ','βρ','find','search','παρακαλ','please','ολα','all','μονο','only','λιστ','list','γλωσσ','language','ομαδοπ','group'];

// The parsed request every intent reads: tokens, a 4-digit year, course candidates.
function navParse(raw){
    const norm=navNorm(raw),tokens=norm.split(' ').filter(Boolean);
    const q={raw:String(raw??'').slice(0,500),norm,tokens};
    const y=norm.match(/(?:^| )((?:19|20)[0-9]{2})(?= |$)/);q.year=y?Number(y[1]):null;
    // Course words of the request: tokens that are neither stop words nor request words, plus topic expansions.
    const content=tokens.filter(t=>!NAV_STOP.has(t)&&!NAV_FUNCTION_WORDS.some(f=>/^[a-z]{1,3}$/.test(f)?t===f:t.startsWith(navCue(f)))&&!/^[0-9]+$/.test(t));
    const expanded=[...content];const topics=[];
    for(const [from,to] of NAV_TOPICS)if(navHas(q,[from])){expanded.push(...navCue(to).split(' '));topics.push(from);}
    q.content=content;q.topics=topics;
    q.courses=navCourses(expanded,norm);
    // "this / that course" (or nothing named) means the course view the user is looking at.
    if(!q.courses.length&&navHas(q,['αυτο','αυτη','εκειν','τρεχον','this','that','current','here','εδω'])){const c=navCurrentCourse();if(c){q.courses=[{course:c,score:1,hit:1}];q.current=true;}}
    return q;
}
const navTitleCache=new WeakMap();
function navCourseIndex(){
    const courses=(typeof data!=='undefined'&&data?.courses)||[];
    let index=navTitleCache.get(courses);if(index)return index;
    index=courses.map(c=>{const names=[c.title,...(c.titles||[])];const words=[...new Set(names.flatMap(n=>navTokens(n)).filter(t=>!NAV_STOP.has(t)&&t.length>1))];return {c,words,stems:words.map(navStem),title:navNorm(c.title)};});
    navTitleCache.set(courses,index);return index;
}
// Score = share of the course's title words found in the request (prefix stems, so Greek
// endings do not matter) + a bonus for the whole title as a phrase. Returns the best few.
function navCourses(words,norm){
    if(!words.length)return [];
    const stems=[...new Set(words.map(navStem))];
    const out=[];
    for(const e of navCourseIndex()){
        let hit=0;for(const s of e.stems)if(stems.some(w=>w.startsWith(s)||s.startsWith(w)&&w.length>=4))hit++;
        if(!hit)continue;
        const phrase=e.title.length>3&&(' '+norm+' ').includes(' '+e.title+' ');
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
function navCourseItem(c,more=[]){return {label:c.title,detail:(c.semesters||[]).length?(lang==='el'?'Εξάμηνο ':'Semester ')+c.semesters.join(' / '):'',actions:[navAction(nw('course_open'),()=>workspaceOpen('course',c.id)),...more]};}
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
const NAV_VIEWS=[['planner',['planner','προγραμματισμ','πλανο','ημερολογ','calendar']],['help',['βοηθει','help']],['home',['αρχικ','home']],['settings',['ρυθμισ','setting','επιλογ']],['inbox',['inbox','εισερχομεν','ληψει','downloads']],['forum',['forum','φορουμ']],['navigator',['navigator','bot']],['docs',['εγγραφ','προχειρ','latex','markdown','διπλωματικ','documents','drafts','thesis']]];
function navView(q){for(const [kind,cues] of NAV_VIEWS)if(navHas(q,cues))return kind;return null;}
function navOpenView(kind){if(kind==='settings'){settingsOpen();return;}workspaceOpen(kind);}

// How-to questions come first: "πώς βάζω αγαπημένο" is a guide, not an action.
navigatorRegister({id:'howto',score:q=>navHas(q,NAV_CUE.how)&&navGuideFor(q)?0.95:0,answer:q=>{const g=navGuideFor(q);return {text:navText(g.title),guide:g,items:[],actions:[navAction(nw('show'),()=>navSpotlight(g,0)),...(g.action?[navAction(navText(g.action.label),g.action.run,!!g.action.change)]:[])]};}});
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
navigatorRegister({id:'language',score:q=>navHas(q,NAV_CUE.change)&&(navHas(q,NAV_CUE.lang)||navHas(q,['στα αγγλικα','στα ελληνικα','to english','to greek','in english','in greek']))?0.86:0,answer:q=>{
    const to=navHas(q,['αγγλικ','english'])?'en':navHas(q,['ελληνικ','greek'])?'el':(lang==='el'?'en':'el');
    return {text:nw('lang_set',to==='el'?'Ελληνικά':'English'),items:[],actions:[navAction(nw('lang_set',to==='el'?'Ελληνικά':'English'),()=>{$('lang').value=to;lang=to;translate();},true)]};}});
navigatorRegister({id:'group',score:q=>navHas(q,NAV_CUE.group)?0.8:0,answer:q=>{
    const semester=navHas(q,['εξαμην','semester']),none=navHas(q,['χωρισ','καμια','none','no group','ungroup']),exam=navHas(q,['ακαδημ','εξετασ','exam year','academic','προσφατ','recent']);
    const v={group:none?'none':semester?'semester':'year',year_basis:exam?'exam':'study'};
    const label=nw(v.group==='none'?'g_none':v.group==='semester'?'g_semester':v.year_basis==='exam'?'g_year_exam':'g_year_study');
    return {text:nw('group_set',label),items:[],actions:[navAction(nw('group_set',label),()=>settingsSet(s=>{s.course_list.group=v.group;s.course_list.year_basis=v.year_basis;}),true)]};}});
navigatorRegister({id:'close_windows',score:q=>navHas(q,NAV_CUE.close)&&(navHas(q,NAV_CUE.window)||navHas(q,['ολα','all','everything']))&&!q.courses.length?0.84:0,answer:()=>({text:nw('windows_back'),items:[],actions:[navAction(nw('windows_back'),()=>dockResetPositions(),true)]})});
navigatorRegister({id:'detach',score:q=>navHas(q,NAV_CUE.detach)&&(q.courses.length||navView(q))?0.87:0,answer:q=>{
    const make=c=>[navAction(nw('detach',c.title),()=>navDetach('course',c.id),true)];
    const cands=navBest(q);if(cands.length>1)return navWhich(cands,make);
    if(cands.length)return {text:nw('detach',cands[0].title),items:[],actions:make(cands[0]),why:navWhy(q)};
    const kind=navView(q);return {text:nw('detach',nw('v_'+kind)),items:[],actions:[navAction(nw('detach',nw('v_'+kind)),()=>navDetach(kind),true)]};}});
navigatorRegister({id:'close_view',score:q=>navHas(q,NAV_CUE.close)&&q.courses.length&&!navHas(q,NAV_CUE.window)?0.8:0,answer:q=>{
    const open=navBest(q).filter(c=>dockTabs().some(t=>t.kind==='course'&&t.course===c.id));
    if(!open.length)return {text:nw('none'),items:navBest(q).map(c=>navCourseItem(c))};
    return {text:nw('close_view',open[0].title),items:[],actions:open.map(c=>navAction(nw('close_view',c.title),()=>{const t=dockTabs().find(v=>v.kind==='course'&&v.course===c.id);if(t)dockClose(dockGroupOf(t.id),t);},true))};}});
navigatorRegister({id:'forum',score:q=>navHas(q,NAV_CUE.forum)?0.83:0,answer:q=>{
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
navigatorRegister({id:'mine',score:q=>navHas(q,NAV_CUE.mine)&&(navHas(q,NAV_CUE.search)||navHas(q,['σημειωσ','note','εργασι','task']))?0.79:0,answer:q=>({text:nw('notes'),items:[],pending:navMine(q),why:navWhy(q)})});
// T007 (D099): a new private solution draft for a course, proposed; it is created only on "Do it".
NAV_CUE.draft=['προχειρ','draft','latex','markdown'];NAV_CUE.create=['νεο','νεα','new','φτιαξ','create','ξεκιν','start','γραψ','write'];
navigatorRegister({id:'doc_new',score:q=>q.courses.length&&navHas(q,NAV_CUE.create)&&(navHas(q,NAV_CUE.draft)||navHas(q,['λυσ','solution']))?0.9:0,answer:q=>{
    const tex=navHas(q,['latex']),cands=navBest(q),key=tex?'doc_new_tex':'doc_new';
    const make=c=>{const ex=q.year&&typeof docsExamOptions==='function'?docsExamOptions(c.id).find(e=>e.year===String(q.year)):null;
        return [navAction(nw(key,c.title),()=>docsCreate(tex?'latex':'markdown','solution',{title:'',course:c.id,exam:ex?ex.year+'\n'+ex.period:'',problem:''}),true)];};
    if(cands.length>1)return navWhich(cands,make);const c=cands[0];
    return {text:nw(key,c.title),items:[navCourseItem(c)],actions:make(c),why:navWhy(q)};}});
navigatorRegister({id:'open_view',score:q=>navView(q)&&!q.courses.length?(navHas(q,NAV_CUE.open)?0.78:0.5):0,answer:q=>{const kind=navView(q);return {text:nw('view_open',nw('v_'+kind)),items:[],actions:[navAction(nw('view_open',nw('v_'+kind)),()=>navOpenView(kind))]};}});
navigatorRegister({id:'hello',score:q=>navHas(q,NAV_CUE.hello)&&!q.courses.length?0.6:0,answer:()=>({text:nw('cap'),items:[],chips:navChips()})});
// A course or topic alone: suggest it with its next steps (open, exams, favourite, forum).
navigatorRegister({id:'course',score:q=>q.courses.length?0.7:0,answer:q=>{
    const cands=q.courses.filter(x=>x.score>=q.courses[0].score-0.3).slice(0,5).map(x=>x.course),best=navBest(q);
    const open=navHas(q,NAV_CUE.open)&&best.length===1?[navAction(nw('course_open')+': '+best[0].title,()=>workspaceOpen('course',best[0].id))]:[];
    return {text:nw('course_suggest'),actions:open,items:cands.map(c=>navCourseItem(c,[...(settingsIsFavorite(c.id)?[]:[navAction(nw('fav_add',c.title),()=>settingsToggleFavorite(c.id),true)]),navAction(nw('exams',c.title),()=>navAsk(c.title+' '+(lang==='el'?'θέματα':'exams')))])),why:navWhy(q)};}});
function navDocItem(a){const ref={snapshot:data.snapshot,path:a.path,blob:a.blob};return {label:a.path.split('/').at(-1),detail:[a.year,a.raw_period].filter(Boolean).join(' · '),actions:a.path.toLowerCase().endsWith('.pdf')&&ref.snapshot?[navAction(nw('preview'),()=>workspaceOpen('document',ref))]:[]};}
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
function navGuideFor(q){let best=null,score=0;for(const g of NAV_GUIDES){const s=g.cues.filter(c=>navHas(q,[c])).length;if(s>score){best=g;score=s;}}return best;}
const NAV_STEP=(en,el,target,prepare)=>({en,el,target,prepare});
navigatorGuide({id:'upload',cues:['ανεβ','υποβολ','υποβαλ','upload','submit','στειλ','send','συνεισφ','contribut','λυση','λυσει','solution'],title:{en:'Submitting a solution',el:'Υποβολή λύσης'},steps:[
    NAV_STEP('Sending a solution from DesMou is not active yet (it comes with T006-D/T008, with a preview of exactly what is sent and your consent).','Η αποστολή λύσης από το DesMou δεν είναι ακόμη ενεργή (έρχεται στο T006-D/T008, με προεπισκόπηση του τι ακριβώς αποστέλλεται και τη συναίνεσή σου).'),
    NAV_STEP('Meanwhile keep your solution in the private planner: Planner → Notes. It stays on this device.','Μέχρι τότε κράτα τη λύση σου στον ιδιωτικό planner: Planner → Σημειώσεις. Μένει μόνο σε αυτή τη συσκευή.','#planner'),
    NAV_STEP('Choose the route your solution will take later: Settings → Contribution (an approved maintainer, or the relay without a GitHub account).','Διάλεξε από τώρα τη διαδρομή που θα πάρει: Ρυθμίσεις → Συνεισφορά (εγκεκριμένος maintainer ή relay χωρίς λογαριασμό GitHub).','#settings-open'),
    NAV_STEP('The Git workflow for solutions (branch, review, two independent checks) is explained in Search → guide “Contribute a solution through Git”.','Η ροή Git για λύσεις (branch, έλεγχος, δύο ανεξάρτητοι έλεγχοι) εξηγείται στην Αναζήτηση → οδηγός «Συνεισφορά λύσης μέσω Git».','#discovery-launch')],
    action:{label:{en:'Open the planner notes',el:'Άνοιγμα σημειώσεων planner'},run:()=>navPlannerShow('note','')}});
navigatorGuide({id:'favorites',cues:['αγαπημ','favo','αστερ','star'],title:{en:'Favourite courses',el:'Αγαπημένα μαθήματα'},steps:[
    NAV_STEP('Open the course from the list on the left (or ask me: “open linear algebra”).','Άνοιξε το μάθημα από τη λίστα αριστερά (ή πες μου: «άνοιξε τη γραμμική άλγεβρα»).','#courses'),
    NAV_STEP('On the course page press ☆; it becomes ★ and the course gets ★ in the list.','Στη σελίδα του μαθήματος πάτα ☆· γίνεται ★ και το μάθημα παίρνει ★ στη λίστα.','.course-favorite'),
    NAV_STEP('To see only favourites: Settings → Course list → Show → Favourites only (or ask me “show my favourites”).','Για να βλέπεις μόνο τα αγαπημένα: Ρυθμίσεις → Λίστα μαθημάτων → Εμφάνιση → Μόνο αγαπημένα (ή πες μου «δείξε τα αγαπημένα μου»).','#settings-open'),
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
    NAV_STEP('The search box on the left filters the course list.','Το πεδίο αναζήτησης αριστερά φιλτράρει τη λίστα μαθημάτων.','#query')]});

// ---------------------------------------------------------------- answering
function navChips(){return lang==='el'?['Βάλε τη γραμμική άλγεβρα στα αγαπημένα','Δείξε τα αγαπημένα μου','Παλιά θέματα σήματα και συστήματα','Πώς ανεβάζω μια λύση;','Κλείσε όλα τα παράθυρα','Ψάξε στις σημειώσεις μου']:['Add linear algebra to my favourites','Show my favourites','Past exams of signals and systems','How do I upload a solution?','Close all windows','Search my notes'];}
// The best intent for a request; ties keep registry order. Returns {intent, q, answer}.
function navigatorAnswer(raw){
    const q=navParse(raw);
    let best=null,score=0;for(const i of NAV_INTENTS){const s=i.score(q);if(s>score){best=i;score=s;}}
    if(!best){
        const hits=typeof Discovery!=='undefined'?Discovery.search(data,q.raw,lang,'all').slice(0,6):[];
        return {intent:'fallback',q,answer:hits.length?{text:nw('none'),items:hits.map(h=>({label:h.title,detail:h.detail||'',actions:[navAction(nw('open'),()=>discoveryRoute(h))]}))}:{text:nw('nothing'),items:[],chips:navChips()}};
    }
    return {intent:best.id,q,answer:best.answer(q)};
}
function discoveryRoute(h){if(h.kind==='course')workspaceOpen('course',h.id);else if(h.kind==='exam'){const e=data.exams.find(x=>x.observation_id===h.id);if(e)dockOpen('course',e.course_id,{year:String(e.year),period:e.period||''});}else if(h.kind==='artifact'){const a=data.artifacts.find(x=>x.artifact_id===h.id);if(a)workspaceOpen('document',{snapshot:data.snapshot,path:a.path,blob:a.blob});}else if(h.kind==='guide')workspaceOpen('help');}

// ---------------------------------------------------------------- view
function navigatorPanel(panel,t){
    const s=t.navigator||(t.navigator={log:[],draft:''});s.panel=panel;navigatorDraw(s);
    if(navPendingAsk){const q=navPendingAsk;navPendingAsk=null;navAskIn(s,q);}
}
let navPendingAsk=null;
// Ask from anywhere (Ctrl+K, a chip, an answer): opens the Navigator view with the question.
function navAsk(text){
    const t=dockTabs().find(v=>v.kind==='navigator');
    if(t?.navigator?.panel?.isConnected){workspaceOpen('navigator');navAskIn(t.navigator,text);return;}
    navPendingAsk=text;workspaceOpen('navigator');
}
function navAskIn(s,text){
    const raw=String(text||'').trim().slice(0,500);if(!raw)return;
    const r=navigatorAnswer(raw);
    const entry={q:raw,intent:r.intent,answer:r.answer,status:''};
    s.log.push(entry);if(s.log.length>40)s.log.splice(0,s.log.length-40);
    if(r.answer.pending)r.answer.pending.then(a=>{entry.answer={...a,why:r.answer.why};navigatorDraw(s);});
    s.draft='';navigatorDraw(s,true);
}
function navigatorDraw(s,focusAnswer=false){
    const panel=s.panel;if(!panel?.isConnected)return;
    const root=node('div');root.className='navigator-root';
    const head=node('div');head.className='planner-head';head.append(node('h2',nw('title')),node('p',nw('local')));root.append(head);
    const log=node('div');log.className='navigator-log';log.setAttribute('role','log');log.setAttribute('aria-live','polite');
    for(const e of s.log){
        const you=node('p');you.className='navigator-q';you.append(node('strong',nw('you')+': '),document.createTextNode(e.q));log.append(you);
        log.append(navAnswerNode(s,e));
    }
    if(!s.log.length){const intro=node('p',nw('cap'));intro.className='navigator-a';log.append(intro,navChipsNode(s,navChips()));}
    const form=node('form');form.className='navigator-form';
    const input=node('textarea');input.id='navigator-input';input.rows=2;input.maxLength=500;input.placeholder=nw('placeholder');input.setAttribute('aria-label',nw('placeholder'));input.value=s.draft||'';
    input.oninput=()=>s.draft=input.value;
    input.onkeydown=e=>{if(e.key==='Enter'&&!e.shiftKey){e.preventDefault();navAskIn(s,input.value);}};
    const send=button(nw('send'),e=>{e.preventDefault();navAskIn(s,input.value);});send.type='submit';send.id='navigator-send';
    form.onsubmit=e=>{e.preventDefault();navAskIn(s,input.value);};
    form.append(input,send);root.append(log,form);
    panel.replaceChildren(root);
    log.scrollTop=log.scrollHeight;
    const first=focusAnswer&&log.lastElementChild?.querySelector('button.navigator-primary');
    (first||input).focus({preventScroll:true});
}
function navChipsNode(s,chips){const box=node('div');box.className='navigator-chips';for(const c of chips)box.append(button(c,()=>navAskIn(s,c)));return box;}
function navAnswerNode(s,e){
    const a=e.answer,box=node('div');box.className='navigator-a';box.dataset.intent=e.intent;
    box.append(node('p',a.text||''));
    if(a.guide){const ol=node('ol');for(const st of a.guide.steps)ol.append(node('li',navText(st)));box.append(ol);}
    if(a.items?.length){const list=node('div');list.className='navigator-items';
        for(const it of a.items){const row=node('div');row.className='navigator-item';const label=node('span',it.label);row.append(label);if(it.detail)row.append(node('small',it.detail));for(const x of it.actions||[])row.append(navButton(s,e,x));list.append(row);}
        box.append(list);}
    if(a.actions?.length){const acts=node('div');acts.className='navigator-actions';a.actions.forEach((x,i)=>acts.append(navButton(s,e,x,i===0)));box.append(acts);}
    if(a.chips)box.append(navChipsNode(s,a.chips));
    if(a.why){const why=node('small',a.why);why.className='navigator-why';box.append(why);}
    if(e.status){const st=node('p',e.status);st.className='navigator-status';st.setAttribute('role','status');box.append(st);}
    return box;
}
function navButton(s,e,x,primary=false){
    // A change is only proposed: it runs on this click (or Enter on the focused button).
    const b=button(x.change?nw('doIt')+': '+x.label:x.label,async()=>{
        try{const r=await x.run();e.status=r===false?nw('failed'):x.change?nw('done'):'';}catch{e.status=nw('failed');}
        if(e.status)navigatorDraw(s);
    });
    b.className=(x.change?'navigator-do':'navigator-go')+(primary?' navigator-primary':'');
    return b;
}

// ---------------------------------------------------------------- "Show me" spotlight
let navSpot=null;
function navSpotlight(guide,index){
    navSpotClose();
    const step=guide.steps[index];if(!step)return;
    if(step.prepare)try{step.prepare();}catch{}
    const target=step.target?document.querySelector(step.target):null;
    const box=node('div');box.id='navigator-spot';box.setAttribute('role','dialog');box.setAttribute('aria-label',navText(guide.title));
    const ring=node('div');ring.className='navigator-ring';
    const bubble=node('div');bubble.className='navigator-bubble';
    bubble.append(node('strong',nw('step',index+1)+' / '+guide.steps.length),node('p',navText(step)+(step.target&&!target?' '+nw('missing'):'')));
    const nav=node('div');nav.className='navigator-actions';
    if(index>0)nav.append(button(nw('back'),()=>navSpotlight(guide,index-1)));
    if(index<guide.steps.length-1)nav.append(button(nw('next'),()=>navSpotlight(guide,index+1)));
    nav.append(button(nw('close'),navSpotClose));bubble.append(nav);
    box.append(ring,bubble);document.body.append(box);
    const place=()=>{
        const r=target?.isConnected?target.getBoundingClientRect():null;
        ring.hidden=!r;
        if(r){Object.assign(ring.style,{left:r.left-6+'px',top:r.top-6+'px',width:r.width+12+'px',height:r.height+12+'px'});}
        const top=r?Math.min(innerHeight-180,r.bottom+14):innerHeight/3,left=r?Math.max(8,Math.min(innerWidth-340,r.left)):innerWidth/2-160;
        Object.assign(bubble.style,{left:left+'px',top:Math.max(8,top)+'px'});
    };
    if(target)target.scrollIntoView({block:'nearest',inline:'nearest'});
    place();
    const key=ev=>{if(ev.key==='Escape'){ev.preventDefault();navSpotClose();}};
    addEventListener('resize',place);addEventListener('keydown',key,true);
    navSpot={box,place,key};
    bubble.querySelector('button')?.focus({preventScroll:true});
}
function navSpotClose(){if(!navSpot)return;removeEventListener('resize',navSpot.place);removeEventListener('keydown',navSpot.key,true);navSpot.box.remove();navSpot=null;}
