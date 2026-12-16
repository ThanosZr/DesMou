'use strict';
// USER D186 (29/11/2026): the DesMou chat, Discord-like. A server rail (this chat, and the ΣΗΜΜΥ
// Discord beside it, D187/D190), a channel list with categories that are there from the start (a
// general category with three rooms, D185, and one channel per followed course under its
// semester) and that people build: create, rename, describe, reorder (drag and drop or
// Alt+↑/↓) and delete; messages grouped by author and day, Markdown and LaTeX, replies,
// reactions, edits; a pseudonym made on first use (nothing to set up, D185). The log lives in
// desmou/api/chat.py. USER D200 / D202: peer-to-peer with DesMou copies on the same network, turned on
// by the person (signed events, desmou/community/lan.py); otherwise nothing leaves this computer.
// D211: a channel or a category is changed (rename, topic, move, delete) only by the pseudonym that
// made it, so its tools appear only there; the general rooms and course channels belong to nobody.
const chatWords={en:{
  title:'Chat',server:'ΣΗΜΜΥ · DesMou',local:'On this computer',localNote:'Local chat: your messages stay on this computer until you connect with fellow students on the same network (no server, no account).',
  localNoteDiscord:'Live with everyone now:',dismiss:'Got it',discord:'ΣΗΜΜΥ Discord',discordHint:'ΣΗΜΜΥ Discord (its own window, your Discord account)',discordOpened:'The Discord window is open.',discordBrowser:'Discord opened in your browser.',discordError:'Discord could not be opened.',
  home:'DesMou chat',browse:'Browse channels',createChannel:'Create channel',createCategory:'Create category',profile:'Your pseudonym',menu:'Server menu',
  cat_general:'General',semester:'Semester {n}',otherCourses:'Other courses',ch_general:'general',ch_questions:'questions',ch_offtopic:'off-topic',
  top_general:'Everything: introductions, ideas, whatever is on your mind.',top_questions:'Questions about the School, the courses in general and DesMou.',top_offtopic:'Anything that is not about studying.',
  top_course:'Questions and discussion on “{n}”.',addChannel:'Create a channel in {n}',channelSettings:'Edit channel',categorySettings:'Edit category',collapse:'Collapse or expand {n}',
  welcome:'Welcome to #{n}!',welcomeText:'This is the start of the #{n} channel.',welcomeCourse:'Questions and discussion on the course “{n}”. Be kind; give the exercise and what you tried.',openCourse:'Open the course',
  today:'Today',yesterday:'Yesterday',newMessages:'NEW',edited:'(edited)',older:'Load older messages',loading:'Loading…',
  message:'Message #{n}',send:'Send',hint:'Enter to send · Shift+Enter new line · Markdown and $LaTeX$ · ↑ edits your last message',
  threadOne:'1 answer',threadMany:'{n} answers',threadBack:'The whole channel',threadOf:'Thread of {n}',
  replyTo:'Replying to {n}',editing:'Editing your message',cancel:'Cancel',reply:'Reply',like:'Like',edit:'Edit',del:'Delete',react:'Add a reaction',
  deleteAsk:'Delete this message?',yes:'Delete',no:'Keep',replyDeleted:'The original message was deleted.',jump:'Jump to the message',
  name:'Channel name',category:'Category',topic:'Topic (optional)',topicPh:'What is this channel about?',create:'Create',save:'Save',close:'Close',
  categoryName:'Category name',deleteChannel:'Delete channel',deleteChannelAsk:'Delete #{n}? Its messages are no longer shown.',deleteCategory:'Delete category',
  deleteCategoryAsk:'Delete the category {n}? Its channels move to {g}.',confirmDelete:'Yes, delete',limitChannels:'One pseudonym may have up to {n} channels. Delete one of yours to make another.',limitCategories:'One pseudonym may have up to {n} categories. Delete one of yours to make another.',madeBy:'Made by {n}; only they change this channel.',
  slugHint:'Channel names are lower case, with dashes: #{n}',search:'Search courses',follow:'Follow',following:'Following',favourite:'favourite',
  browseText:'One channel per course. Followed courses show in your list, under their semester; your favourite courses are followed by themselves.',noMatch:'No course matches.',
  profileText:'No account and nothing to set up: this pseudonym was made on this computer. When the chat connects to others, a pseudonym is not anonymity.',
  pseudonym:'Pseudonym',colour:'Colour',you:'you',tooLong:'At most {n} characters.',error:'That did not work.',conflict:'That changed meanwhile; the list is up to date now.',full:'The chat log is full.',
  moveUp:'Alt+↑ / Alt+↓ moves it',channels:'Channels',toggleSide:'Show or hide the channels',reactionBy:'{e} · {n}'},
el:{
  title:'Chat',server:'ΣΗΜΜΥ · DesMou',local:'Σε αυτόν τον υπολογιστή',localNote:'Τοπικό chat: τα μηνύματά σου μένουν σε αυτόν τον υπολογιστή μέχρι να συνδεθείς με συμφοιτητές στο ίδιο δίκτυο (χωρίς server, χωρίς λογαριασμό).',
  localNoteDiscord:'Ζωντανά με όλους τώρα:',dismiss:'Εντάξει',discord:'Discord ΣΗΜΜΥ',discordHint:'Discord ΣΗΜΜΥ (δικό του παράθυρο, ο λογαριασμός σου στο Discord)',discordOpened:'Το παράθυρο Discord είναι ανοιχτό.',discordBrowser:'Το Discord άνοιξε στον browser σου.',discordError:'Δεν άνοιξε το Discord.',
  home:'Chat του DesMou',browse:'Περιήγηση στα κανάλια',createChannel:'Δημιουργία καναλιού',createCategory:'Δημιουργία κατηγορίας',profile:'Το ψευδώνυμό σου',menu:'Μενού του server',
  cat_general:'Γενικά',semester:'Εξάμηνο {n}',otherCourses:'Άλλα μαθήματα',ch_general:'γενικά',ch_questions:'ερωτήσεις',ch_offtopic:'εκτός-θέματος',
  top_general:'Για όλα: γνωριμίες, ιδέες, ό,τι σκέφτεσαι.',top_questions:'Ερωτήσεις για τη Σχολή, τα μαθήματα γενικά και το DesMou.',top_offtopic:'Ό,τι δεν αφορά τη μελέτη.',
  top_course:'Ερωτήσεις και συζήτηση για «{n}».',addChannel:'Δημιουργία καναλιού στην κατηγορία {n}',channelSettings:'Επεξεργασία καναλιού',categorySettings:'Επεξεργασία κατηγορίας',collapse:'Σύμπτυξη ή ανάπτυξη: {n}',
  welcome:'Καλώς ήρθες στο #{n}!',welcomeText:'Αυτή είναι η αρχή του καναλιού #{n}.',welcomeCourse:'Ερωτήσεις και συζήτηση για το μάθημα «{n}». Με ευγένεια· γράψε την άσκηση και τι δοκίμασες.',openCourse:'Άνοιγμα του μαθήματος',
  today:'Σήμερα',yesterday:'Χθες',newMessages:'ΝΕΑ',edited:'(επεξεργάστηκε)',older:'Φόρτωση παλαιότερων μηνυμάτων',loading:'Φόρτωση…',
  message:'Μήνυμα στο #{n}',send:'Αποστολή',hint:'Enter αποστολή · Shift+Enter νέα γραμμή · Markdown και $LaTeX$ · ↑ επεξεργασία του τελευταίου σου μηνύματος',
  threadOne:'1 απάντηση',threadMany:'{n} απαντήσεις',threadBack:'Όλο το κανάλι',threadOf:'Νήμα του {n}',
  replyTo:'Απάντηση σε {n}',editing:'Επεξεργασία του μηνύματός σου',cancel:'Ακύρωση',reply:'Απάντηση',like:'Μου αρέσει',edit:'Επεξεργασία',del:'Διαγραφή',react:'Προσθήκη αντίδρασης',
  deleteAsk:'Διαγραφή αυτού του μηνύματος;',yes:'Διαγραφή',no:'Όχι',replyDeleted:'Το αρχικό μήνυμα διαγράφηκε.',jump:'Μετάβαση στο μήνυμα',
  name:'Όνομα καναλιού',category:'Κατηγορία',topic:'Θέμα (προαιρετικό)',topicPh:'Τι αφορά αυτό το κανάλι;',create:'Δημιουργία',save:'Αποθήκευση',close:'Κλείσιμο',
  categoryName:'Όνομα κατηγορίας',deleteChannel:'Διαγραφή καναλιού',deleteChannelAsk:'Διαγραφή του #{n}; Τα μηνύματά του δεν θα εμφανίζονται πια.',deleteCategory:'Διαγραφή κατηγορίας',
  deleteCategoryAsk:'Διαγραφή της κατηγορίας {n}; Τα κανάλια της πηγαίνουν στα {g}.',confirmDelete:'Ναι, διαγραφή',limitChannels:'Ένα ψευδώνυμο έχει έως {n} κανάλια. Διάγραψε ένα δικό σου για να φτιάξεις άλλο.',limitCategories:'Ένα ψευδώνυμο έχει έως {n} κατηγορίες. Διάγραψε μία δική σου για να φτιάξεις άλλη.',madeBy:'Το έφτιαξε το {n}· μόνο εκείνο το αλλάζει.',
  slugHint:'Τα ονόματα καναλιών είναι πεζά, με παύλες: #{n}',search:'Αναζήτηση μαθήματος',follow:'Ακολούθησε',following:'Ακολουθείς',favourite:'αγαπημένο',
  browseText:'Ένα κανάλι ανά μάθημα. Τα μαθήματα που ακολουθείς εμφανίζονται στη λίστα σου, κάτω από το εξάμηνό τους· τα αγαπημένα σου μαθήματα τα ακολουθείς αυτόματα.',noMatch:'Κανένα μάθημα δεν ταιριάζει.',
  profileText:'Χωρίς λογαριασμό και χωρίς ρυθμίσεις: αυτό το ψευδώνυμο φτιάχτηκε σε αυτόν τον υπολογιστή. Όταν το chat συνδεθεί με άλλους, ένα ψευδώνυμο δεν είναι ανωνυμία.',
  pseudonym:'Ψευδώνυμο',colour:'Χρώμα',you:'εσύ',tooLong:'Έως {n} χαρακτήρες.',error:'Δεν έγινε.',conflict:'Κάτι άλλαξε στο μεταξύ· η λίστα είναι πια ενημερωμένη.',full:'Το αρχείο του chat γέμισε.',
  moveUp:'Alt+↑ / Alt+↓ για μετακίνηση',channels:'Κανάλια',toggleSide:'Εμφάνιση ή απόκρυψη των καναλιών',reactionBy:'{e} · {n}'}};
// D202: the local-network chat, Block, the signing key.
Object.assign(chatWords.en,{lanConnect:'📡 Connect on this network',lanOn:'Network · {n}',lanTitle:'Fellow students on this network',
  lanAsk:'DesMou copies on this network (home, hotspot, lab) exchange the chat directly: no server, no account. Only your signed chat messages and your pseudonym are shared, nothing else of yours. Everyone on the network sees that this computer runs DesMou and its address, and whoever can see the network\'s traffic can read the chat. Windows may ask to allow DesMou on private networks: choose Allow. University Wi-Fi often blocks such connections.',
  lanYes:'Connect',lanOff:'Disconnect',lanPeers:'Fellow students found now: {n}',lanSynced:'Last exchange: {t}',lanNever:'No exchange yet',lanReceived:'Messages and changes received: {n}',
  lanError:'Finding others is blocked on this computer (the port is taken or a firewall blocks it); copies that find you still exchange with you.',lanSub:'On this network',
  block:'Block',blockAsk:'Hide everything from {name} and stop exchanging it? You can undo this in your pseudonym\'s window.',blocked:'Blocked pseudonyms',unblock:'Unblock',noneBlocked:'None.',
  fingerprint:'Your signing key',fingerprintNote:'It signs your messages: nobody can write, edit or delete in your name. Names are not unique; the tag and the key tell people apart.'});
Object.assign(chatWords.el,{lanConnect:'📡 Σύνδεση στο δίκτυο',lanOn:'Δίκτυο · {n}',lanTitle:'Συμφοιτητές σε αυτό το δίκτυο',
  lanAsk:'Τα αντίγραφα του DesMou σε αυτό το δίκτυο (σπίτι, hotspot, εργαστήριο) ανταλλάσσουν το chat απευθείας: χωρίς server, χωρίς λογαριασμό. Μοιράζονται μόνο τα υπογεγραμμένα μηνύματά σου στο chat και το ψευδώνυμό σου, τίποτε άλλο δικό σου. Όλοι στο δίκτυο βλέπουν ότι αυτός ο υπολογιστής τρέχει DesMou και τη διεύθυνσή του, και όποιος βλέπει την κίνηση του δικτύου μπορεί να διαβάσει το chat. Τα Windows μπορεί να ρωτήσουν αν επιτρέπεις το DesMou σε ιδιωτικά δίκτυα: διάλεξε «Αποδοχή». Το Wi-Fi του Πανεπιστημίου συχνά μπλοκάρει τέτοιες συνδέσεις.',
  lanYes:'Σύνδεση',lanOff:'Αποσύνδεση',lanPeers:'Συμφοιτητές που βρέθηκαν τώρα: {n}',lanSynced:'Τελευταία ανταλλαγή: {t}',lanNever:'Καμία ανταλλαγή ακόμη',lanReceived:'Μηνύματα και αλλαγές που ήρθαν: {n}',
  lanError:'Η αναζήτηση άλλων μπλοκάρεται σε αυτόν τον υπολογιστή (η θύρα είναι πιασμένη ή την κόβει firewall)· όσα αντίγραφα σε βρίσκουν ανταλλάσσουν κανονικά μαζί σου.',lanSub:'Στο δίκτυο',
  block:'Αποκλεισμός',blockAsk:'Να κρυφτούν όλα από το {name} και να σταματήσει η ανταλλαγή τους; Αναιρείται από το παράθυρο του ψευδωνύμου σου.',blocked:'Αποκλεισμένα ψευδώνυμα',unblock:'Άρση αποκλεισμού',noneBlocked:'Κανένα.',
  fingerprint:'Το κλειδί υπογραφής σου',fingerprintNote:'Υπογράφει τα μηνύματά σου: κανείς δεν μπορεί να γράψει, να διορθώσει ή να σβήσει στο όνομά σου. Τα ονόματα δεν είναι μοναδικά· το tag και το κλειδί ξεχωρίζουν τους ανθρώπους.'});
// D204: the chat through the owner's relay on the internet (offered only when DesMou has its address).
Object.assign(chatWords.en,{relayConnect:'🌐 Connect through the internet',relayOn:'Internet',relayTitle:'Fellow students anywhere (the DesMou relay)',
  relayAsk:'Your signed chat messages and your pseudonym go to the DesMou relay on the internet ({host}), which keeps them for everyone who connects, wherever they are. It is a public chat: everyone connected, and the relay\'s operator, can read it, and the operator sees your address. Nothing else of yours is sent.',
  relaySent:'Sent: {n}',relayErr_busy:'The relay is busy or at its daily limit; DesMou tries again by itself.',relayErr_offline:'No connection to the relay right now; DesMou tries again by itself.',
  relayErr_refused:'The relay refused the exchange.',relayErr_protocol:'The relay answered something unexpected; nothing of it was kept.',relaySub:'Through the internet'});
Object.assign(chatWords.el,{relayConnect:'🌐 Σύνδεση μέσω internet',relayOn:'Internet',relayTitle:'Συμφοιτητές από οπουδήποτε (το relay του DesMou)',
  relayAsk:'Τα υπογεγραμμένα μηνύματά σου στο chat και το ψευδώνυμό σου πηγαίνουν στο relay του DesMou στο internet ({host}), που τα κρατά για όλους όσοι συνδέονται, όπου κι αν βρίσκονται. Είναι δημόσιο chat: μπορούν να το διαβάσουν όλοι οι συνδεδεμένοι και ο διαχειριστής του relay, που βλέπει και τη διεύθυνσή σου. Τίποτε άλλο δικό σου δεν στέλνεται.',
  relaySent:'Στάλθηκαν: {n}',relayErr_busy:'Το relay είναι απασχολημένο ή έφτασε το ημερήσιο όριο· το DesMou ξαναδοκιμάζει μόνο του.',relayErr_offline:'Δεν υπάρχει σύνδεση με το relay τώρα· το DesMou ξαναδοκιμάζει μόνο του.',
  relayErr_refused:'Το relay αρνήθηκε την ανταλλαγή.',relayErr_protocol:'Το relay απάντησε κάτι απρόσμενο· δεν κρατήθηκε τίποτα.',relaySub:'Μέσω internet'});
// D340 (D6): threads, one per exam session, opened from the course page beside it.
Object.assign(chatWords.en,{threadTopic:'The thread of one exam session: its subjects, solutions and dates. It is not in the channel list; the course page, its cards and the map of connections lead here.',
  welcomeThread:'This is the start of the thread of {n}. Say which subject you mean and what you tried.',toCourseChannel:'§ The course’s channel',toCoursePage:'↩ Back to the course page'});
Object.assign(chatWords.el,{threadTopic:'Το νήμα μιας εξεταστικής: θέματα, λύσεις και ημερομηνίες. Δεν είναι στη λίστα καναλιών· εδώ οδηγούν η σελίδα του μαθήματος, οι κάρτες και ο χάρτης συνδέσεων.',
  welcomeThread:'Αυτή είναι η αρχή του νήματος: {n}. Γράψε για ποιο θέμα μιλάς και τι δοκίμασες.',toCourseChannel:'§ Το κανάλι του μαθήματος',toCoursePage:'↩ Πίσω στη σελίδα του μαθήματος'});
/* D347: pins, moderators, mentions and the saved messages */
Object.assign(chatWords.en,{pin:'Pin to the channel',unpin:'Unpin',pinned:'Pinned',pinsTitle:'Pinned messages',nPinned:'{n} pinned',pinsNone:'Nothing is pinned here.',
  pinsNote:'Only the creator of a channel and the moderators pin.',save:'Save',unsave:'Remove from saved',saved:'Saved',savedTitle:'Saved messages',
  savedEmpty:'Nothing saved yet. Press the bookmark under a message to keep it here.',savedPrivate:'Only you see this list; it stays on this computer.',
  modTag:'mod',modTitle:'Moderator: pins in every channel',mentionPeople:'People',mentionsN:'{n} mentions',open:'Open',inChannel:'in {n}',like:'Like'});
Object.assign(chatWords.el,{pin:'Καρφίτσωμα στο κανάλι',unpin:'Ξεκαρφίτσωμα',pinned:'Καρφιτσωμένο',pinsTitle:'Καρφιτσωμένα μηνύματα',nPinned:'{n} καρφιτσωμένα',pinsNone:'Τίποτα δεν είναι καρφιτσωμένο εδώ.',
  pinsNote:'Καρφιτσώνει μόνο ο δημιουργός του καναλιού και οι διαχειριστές.',save:'Αποθήκευση',unsave:'Αφαίρεση από τα αποθηκευμένα',saved:'Αποθηκευμένα',savedTitle:'Αποθηκευμένα μηνύματα',
  savedEmpty:'Τίποτα αποθηκευμένο ακόμα. Πάτα το σελιδοδείκτη κάτω από ένα μήνυμα για να το κρατήσεις εδώ.',savedPrivate:'Μόνο εσύ βλέπεις αυτή τη λίστα· μένει σε αυτόν τον υπολογιστή.',
  modTag:'διαχ.',modTitle:'Διαχειριστής: καρφιτσώνει σε κάθε κανάλι',mentionPeople:'Άνθρωποι',mentionsN:'{n} αναφορές',open:'Άνοιγμα',inChannel:'στο {n}',like:'Μου αρέσει'});
Object.assign(chatWords.en,{search:'Search the chat',searchPlaceholder:'Words in a message or in a name…',searchHint:'Type words: a message must hold all of them, in its text or in its author\u2019s name. Accents and capitals do not matter.',
  searchNone:'No message found.',searchMore:'The {n} newest are shown: add a word to narrow it down.',searchHere:'Only this channel',searchMessages:'Chat messages',searchType:'Type words to search the chat\u2019s messages.'});
Object.assign(chatWords.el,{search:'Αναζήτηση στο chat',searchPlaceholder:'Λέξεις σε μήνυμα ή σε όνομα…',searchHint:'Γράψε λέξεις: το μήνυμα πρέπει να τις έχει όλες, στο κείμενο ή στο όνομα του συντάκτη. Οι τόνοι και τα κεφαλαία δεν μετράνε.',
  searchNone:'Δεν βρέθηκε μήνυμα.',searchMore:'Φαίνονται τα {n} νεότερα: πρόσθεσε μια λέξη για να στενέψει.',searchHere:'Μόνο αυτό το κανάλι',searchMessages:'Μηνύματα chat',searchType:'Γράψε λέξεις για να ψάξεις στα μηνύματα του chat.'});
Object.assign(chatWords.en,{notifyLegend:'Chat notices',notifyLabel:'Show a desktop notice for a reply to my message or for my @name',
  notifyHint:'Only while DesMou is open, from the messages already on this computer: nothing is sent anywhere. The window asks for permission once.',
  notifyDenied:'The window did not allow notices. Allow them for DesMou in the window\u2019s site settings, then switch this on again.',notifyUnsupported:'This window cannot show desktop notices.',
  noticeReply:'{n} replied to you',noticeMention:'{n} mentioned you',noticeMore:'{n} more for you in the chat'});
Object.assign(chatWords.el,{notifyLegend:'Ειδοποιήσεις chat',notifyLabel:'Ειδοποίηση στην επιφάνεια εργασίας για απάντηση σε μήνυμά μου ή για το @όνομά μου',
  notifyHint:'Μόνο όσο είναι ανοιχτό το DesMou, από τα μηνύματα που ήδη έχει ο υπολογιστής: δεν στέλνεται τίποτα πουθενά. Το παράθυρο ζητά άδεια μία φορά.',
  notifyDenied:'Το παράθυρο δεν επέτρεψε ειδοποιήσεις. Επίτρεψέ τες για το DesMou στις ρυθμίσεις ιστότοπου του παραθύρου και ξαναενεργοποίησε αυτό.',notifyUnsupported:'Αυτό το παράθυρο δεν μπορεί να δείξει ειδοποιήσεις.',
  noticeReply:'Απάντηση από {n}',noticeMention:'{n}: σε ανέφερε',noticeMore:'{n} ακόμη για σένα στο chat'});
Object.assign(chatWords.en,{members:'Members',membersIn:'People who wrote in {n}',membersAll:'People who wrote in the chat',modsHead:'Moderators · {n}',othersHead:'Members · {n}',youTag:'you',
  nMsg1:'1 message',nMsgN:'{n} messages',membersNone:'Nobody has written here yet.',membersNote:'This is who wrote, not who is online: the chat has no presence.',mention:'@',mentionTitle:'Write {n} in the message'});
Object.assign(chatWords.el,{members:'Μέλη',membersIn:'Άνθρωποι που έγραψαν στο {n}',membersAll:'Άνθρωποι που έγραψαν στο chat',modsHead:'Διαχειριστές · {n}',othersHead:'Μέλη · {n}',youTag:'εσύ',
  nMsg1:'1 μήνυμα',nMsgN:'{n} μηνύματα',membersNone:'Κανείς δεν έχει γράψει εδώ ακόμα.',membersNote:'Αυτοί έγραψαν, όχι αυτοί που είναι συνδεδεμένοι τώρα: το chat δεν έχει παρουσία.',mention:'@',mentionTitle:'Γράψε {n} στο μήνυμα'});
const cw=(k,vars)=>{let s=chatWords[typeof lang==='string'&&lang==='el'?'el':'en'][k];if(s===undefined)s=k;if(vars)for(const [a,b] of Object.entries(vars))s=s.split('{'+a+'}').join(String(b));return s;};
const CHAT_GROUP_MS=7*60*1000; // consecutive messages of one author within 7 minutes form a group (as Discord)
const chat={mode:'public',noKatex:false,state:null,current:null,messages:new Map(),drafts:new Map(),readAtOpen:new Map(),reply:null,edit:null,confirm:null,picker:null,menu:false,side:false,notice:'',loading:false,pending:null,failed:false,light:null,sig:'',lightAt:0};
const chatPanels=new Set();

// ---------------------------------------------------------------- pure helpers (tests/test_chat_js.js)
// D330: this browser's keys are 'desmou.<name>'; a value saved before under the earlier name
// (written here as character codes) is moved once.
function chatStored(name){try{const k='desmou.'+name,old=String.fromCharCode(109,97,114,118,108)+'.'+name;let v=localStorage.getItem(k);if(v===null&&(v=localStorage.getItem(old))!==null){localStorage.setItem(k,v);localStorage.removeItem(old);}return v;}catch{return null;}}
// A Discord-style channel name from what is typed: lower case, spaces and punctuation to single
// dashes, letters of any script, digits, '-' and '_'; at most 50 characters.
function chatSlug(text){
  let s=String(text??'').normalize('NFC').toLowerCase().replace(/[\s.,;:/\\|+]+/gu,'-').replace(/[^\p{L}\p{N}_-]/gu,'').replace(/-{2,}/g,'-').replace(/^-+|-+$/g,'');
  s=[...s].slice(0,50).join('');return s.replace(/-+$/,'');
}
function chatCourseChannel(courseId){const m=/^ntua-ece:course:([0-9]{1,12})$/.exec(courseId||'');return m?'course:'+m[1]:null;}
function chatCourseId(ch){const m=/^course:([0-9]{1,12})$/.exec(ch||'');return m?'ntua-ece:course:'+m[1]:null;}
// D340 (D6): the thread of an exam session is the channel exam:<course number>:<year>:<period> (desmou/community/chat.py THREAD_CHANNEL;
// the period is the catalogue's slug). It is made by its first message, is not in the channel list, and is reached from the course page,
// a card or the map. `null` where the session has none: a course with no number, a year that is not four digits, a period that is not a slug.
const CHAT_THREAD=/^exam:([0-9]{1,12}):([0-9]{4}):((?=[a-z-]{1,24}$)[a-z]+(?:-[a-z]+)*)$/;
function chatThreadChannel(courseId,year,period){const m=/^ntua-ece:course:([0-9]{1,12})$/.exec(courseId||'');if(!m||typeof period!=='string')return null;const ch='exam:'+m[1]+':'+String(year??'')+':'+period;return CHAT_THREAD.test(ch)?ch:null;}
function chatThreadParts(ch){const m=CHAT_THREAD.exec(typeof ch==='string'?ch:'');return m?{course:'ntua-ece:course:'+m[1],channel:'course:'+m[1],year:m[2],period:m[3]}:null;}
// The threads that have messages: the chat's state once the chat is loaded, otherwise the light list a course page asked for.
function chatThreadsList(){return chat.state?.threads||chat.light?.threads||[];}
function chatThreadInfo(ch){return chatThreadsList().find(t=>t.id===ch)||null;}
function chatThreadsOf(courseId){const m=/^ntua-ece:course:([0-9]{1,12})$/.exec(courseId||'');return m?chatThreadsList().filter(t=>t.course==='course:'+m[1]):[];}
function chatInitials(name){const w=String(name||'?').trim().split(/\s+/).filter(Boolean);return ((w[0]?.[0]||'?')+(w.length>1?w[w.length-1][0]:'')).toUpperCase();}
function chatDayKey(at){const d=new Date(at);return d.getFullYear()*10000+(d.getMonth()+1)*100+d.getDate();}
// The rows of a message list: day dividers, one "new" divider before the first unread message of
// somebody else (read = the last seq read when the channel was opened), and each message with
// `head` when it starts a group (other author, a day change, more than 7 minutes, or a reply).
function chatPlan(items,me,read=Infinity){
  const out=[];let prev=null,marked=false;
  for(const m of items){
    const day=chatDayKey(m.at);
    if(!prev||chatDayKey(prev.at)!==day)out.push({t:'day',at:m.at});
    let fresh=false;
    if(!marked&&m.seq>read&&m.author!==me){out.push({t:'new'});marked=true;fresh=true;}
    const head=!prev||fresh||prev.author!==m.author||chatDayKey(prev.at)!==day||m.at-prev.at>CHAT_GROUP_MS||!!m.reply;
    out.push({t:'msg',m,head});prev=m;
  }
  return out;
}
function chatDayLabel(at,now=Date.now()){
  const k=chatDayKey(at);if(k===chatDayKey(now))return cw('today');
  const y=new Date(now);y.setDate(y.getDate()-1);if(k===chatDayKey(y.getTime()))return cw('yesterday');
  try{return new Date(at).toLocaleDateString(lang==='el'?'el-GR':'en-GB',{day:'numeric',month:'long',year:'numeric'});}catch{return new Date(at).toDateString();}
}
function chatClock(at){try{return new Date(at).toLocaleTimeString(lang==='el'?'el-GR':'en-GB',{hour:'2-digit',minute:'2-digit',hourCycle:'h23'});}catch{return '';}}
// Chat text keeps its line breaks (as Discord): every line that another line follows ends with a
// Markdown hard break, except inside fenced code and $$ math blocks.
function chatBreaks(text){
  const lines=String(text).replace(/\r\n?/g,'\n').split('\n');let fence=null,math=false;
  return lines.map((l,i)=>{
    const f=/^ {0,3}(`{3,}|~{3,})/.exec(l);
    if(f&&!math){if(!fence)fence=f[1][0];else if(l.trim().startsWith(fence))fence=null;return l;}
    if(!fence&&/^ {0,3}\$\$/.test(l)&&!/^ {0,3}\$\$.*\$\$\s*$/.test(l.trim().length>2?l:'')){math=!math;return l;}
    if(fence||math)return l;
    const next=lines[i+1];return next!==undefined&&next.trim()&&l.trim()?l.replace(/\s+$/,'')+'  ':l;
  }).join('\n');
}
// One line of a message for a reply's preview: Markdown marks and line breaks out.
function chatExcerpt(text,max=140){const s=String(text||'').replace(/```[\s\S]*?```/g,' ⌨ ').replace(/[*_~`>#|]+/g,'').replace(/\s+/g,' ').trim();return [...s].length>max?[...s].slice(0,max-1).join('')+'…':s;}
// D211: only the creator of a channel or a category changes it (`mine` in the state); genesis and
// course channels belong to nobody. One pseudonym has at most limits.*_per_author live ones.
function chatMine(x){return !!x&&x.mine===true;}
function chatRoom(state,what){
  if(!state?.owned||!state?.limits)return true;
  return what==='category'?state.owned.categories<state.limits.categories_per_author:state.owned.channels<state.limits.channels_per_author;
}
// Followed courses: the favourites (settings), plus those followed here, minus those unfollowed.
function chatFollowedSet(prefs,favourites){const s=new Set([...(favourites||[]),...(prefs?.follow||[])]);for(const c of prefs?.unfollow||[])s.delete(c);return s;}
// The sidebar: the state's categories with their channels, then one category per semester
// with the followed course channels (titles in the catalogue's order of letters).
function chatLayout(state,courses,followed){
  if(!state)return [];
  const out=state.categories.map(c=>({id:c.id,kind:c.kind,name:c.name,key:c.key,mine:!!c.mine,channels:state.channels.filter(ch=>ch.cat===c.id)}));
  const topics=new Map((state.courses||[]).map(c=>[c.id,c.topic]));
  const sems=new Map();
  for(const c of courses||[]){
    if(!followed.has(c.id))continue;const id=chatCourseChannel(c.id);if(!id)continue;
    const n=c.semesters?.length?Math.min(...c.semesters):0;
    if(!sems.has(n))sems.set(n,[]);
    sems.get(n).push({id,cat:'sem:'+n,name:null,key:null,topic:topics.get(id)??null,kind:'course',course:c});
  }
  for(const n of [...sems.keys()].sort((a,b)=>(a||99)-(b||99))){
    const list=sems.get(n).sort((a,b)=>a.course.title.localeCompare(b.course.title,'el'));
    out.push({id:'sem:'+n,kind:'semester',sem:n,name:null,key:null,channels:list});
  }
  return out;
}

// ---------------------------------------------------------------- names
function chatCourses(){return (typeof data!=='undefined'&&data?.courses)||[];}
function chatFavourites(){return (typeof settingsValue!=='undefined'&&settingsValue?.course_list?.favorites)||[];}
function chatFollowed(){return chatFollowedSet(chat.state?.prefs,chatFavourites());}
function chatCourseOf(ch){const id=chatCourseId(ch);return id?chatCourses().find(c=>c.id===id)||null:null;}
function chatChannel(ch){
  if(!chat.state)return null;
  const c=chat.state.channels.find(x=>x.id===ch);if(c)return c;
  const t=chatThreadParts(ch);
  if(t){const owner=chatCourses().find(x=>x.id===t.course);return owner?{id:ch,cat:null,name:null,key:null,topic:null,kind:'thread',course:owner,year:t.year,period:t.period,courseChannel:t.channel}:null;}
  const course=chatCourseOf(ch);if(!course)return null;
  return {id:ch,cat:null,name:null,key:null,topic:(chat.state.courses||[]).find(x=>x.id===ch)?.topic??null,kind:'course',course};
}
function chatThreadLabel(c){return typeof shellExamLabel==='function'?shellExamLabel(c.course.id,c.year,c.period):[c.period,c.year].join(' ');}
function chatChannelName(c){if(!c)return '';if(c.kind==='thread')return (chatSlug(c.course.title)||c.course.id)+' · '+chatThreadLabel(c);if(c.name)return c.name;if(c.key)return cw('ch_'+c.key);const course=c.course||chatCourseOf(c.id);return course?chatSlug(course.title)||course.id:c.id;}
function chatChannelTopic(c){if(!c)return '';if(c.kind==='thread')return cw('threadTopic');if(c.topic)return c.topic;if(c.key)return cw('top_'+c.key);const course=c.course||chatCourseOf(c.id);return course?cw('top_course',{n:course.title}):'';}
function chatCategoryName(c){if(c.name)return c.name;if(c.kind==='semester')return c.sem?cw('semester',{n:c.sem}):cw('otherCourses');return c.key?cw('cat_'+c.key):'';}
function chatProfile(author){
  const s=chat.state;if(!s)return {name:'?',color:'#2888c7',tag:''};
  if(author===s.me.author)return {name:s.me.name,color:s.me.color,tag:s.me.tag};
  return s.profiles[author]||{name:'?',color:'#7a8fa1',tag:''};
}

// ---------------------------------------------------------------- data
function chatFail(e){chat.notice=e?.status===409?'conflict':e?.status===413?'full':'error';}
// A second call while the state is on its way waits for that load (it used to return at once, and chatOpen then found no state: D5, the cards open the chat from anywhere).
function chatLoad(){
  if(chat.loading)return chat.pending;
  chat.loading=true;
  return chat.pending=chatLoadNow().finally(()=>{chat.pending=null;});
}
// D416: after a change of the connection, the state read again: a poll already in flight began before the change and answers the old state, so it is
// awaited first (before this, the chip could keep «on» for a poll after «off»; found while tools/chat_lan_e2e.py's last step failed under load).
async function chatLoadAfter(){if(chat.pending){try{await chat.pending;}catch{}}return chatLoad();}
async function chatLoadNow(){
  try{
    chat.state=await api('/api/chat/state',{});chat.failed=false;
    if(!chat.current){const last=chatStored('chat.channel');chat.current=last&&chatChannel(last)?last:'ch:general';}
    if(!chatChannel(chat.current))chat.current='ch:general';
    if(typeof histNote==='function')histNote(); // S2a: the channel the chat opened at completes its place
    await chatLoadMessages(chat.current);
  }catch{chat.failed=true;}
  finally{chat.loading=false;}
  chatDrawAll();chatMarkRead();chatPollSchedule();
}
async function chatLoadMessages(ch,older=false){
  const entry=chat.messages.get(ch)||{items:[],more:false,loaded:false};
  const before=older&&entry.items.length?entry.items[0].id:null;
  const limit=older?60:Math.min(200,Math.max(60,entry.items.length));
  const r=await api('/api/chat/messages',{ch,before,limit});
  entry.items=older?[...r.messages,...entry.items]:r.messages;entry.more=r.more;entry.loaded=true;entry.pins=r.pins||[];
  chat.messages.set(ch,entry);
  if(!chat.readAtOpen.has(ch))chat.readAtOpen.set(ch,chat.state?.prefs?.read?.[ch]??0);
  return entry;
}
async function chatOp(kind,body){
  try{const r=await api('/api/chat/op',{kind,body});chat.state=r.state;chat.notice='';return r;}
  catch(e){chatFail(e);try{chat.state=await api('/api/chat/state',{});}catch{}return null;}
}
async function chatPrefs(changes){try{const r=await api('/api/chat/prefs',changes);if(chat.state){chat.state.prefs=r.prefs;chat.state.saved=r.prefs.saved||[];}return true;}catch(e){chatFail(e);return false;}}
async function chatMarkRead(){
  const s=chat.state,ch=chat.current;if(!s||!ch)return;
  const last=s.stats[ch]?.last_seq||0;if((s.prefs.read[ch]||0)>=last)return;
  const read={...s.prefs.read,[ch]:last};
  const keys=Object.keys(read);if(keys.length>1900)for(const k of keys.slice(0,keys.length-1900))delete read[k];
  if(await chatPrefs({read})){
    // Read up to its last message: nothing is unread there now, without waiting for the next poll (the sidebar's badge, a thread's chip).
    const n=chat.state;
    if(n){const st=n.stats[ch];if(st&&st.last_seq<=last)st.unread=0;const t=(n.threads||[]).find(x=>x.id===ch);if(t&&t.last_seq<=last)t.unread=0;}
    // A read receipt changes badges, not messages. Keep the actual author
    // element alive through the hover delay, along with focus and selection.
    chatDrawAll(false,true);
  }
}
async function chatSelect(ch){
  if(!chatChannel(ch))return;
  chat.current=ch;chat.reply=null;chat.edit=null;chat.confirm=null;chat.picker=null;chat.side=false;chat.menu=false;chat.thread=null;
  if(typeof histNote==='function')histNote(); // S2a: a channel is a place (web/navhistory.js)
  try{localStorage.setItem('desmou.chat.channel',ch);}catch{}
  chat.readAtOpen.set(ch,chat.state?.prefs?.read?.[ch]??0);
  chatDrawAll();
  try{await chatLoadMessages(ch);}catch{chat.notice='error';}
  chatDrawAll(true);chatMarkRead();
  chatFocusComposer();
}
// From elsewhere (a course page, the Navigator): open the chat, at a course's channel if given.
async function chatOpen(courseId=null){
  if(typeof workspaceOpen==='function')workspaceOpen('chat');
  if(!chat.state)await chatLoad();
  if(courseId&&chat.state){
    const ch=chatCourseChannel(courseId);if(!ch)return;
    if(!chatFollowed().has(courseId)){const p=chat.state.prefs;await chatPrefs({follow:[...new Set([...p.follow,courseId])],unfollow:p.unfollow.filter(c=>c!==courseId)});}
    await chatSelect(ch);
  }
}
// C6. A leading command is reserved locally. A real tagged person such as
// @Navigator#1234 and a mention in ordinary prose are still channel messages.
function chatPrivateQuery(text){
  const prefix=/^\s*@navigator(?![\p{L}\p{N}_#])[\s,:;·]*/iu.exec(String(text));
  return prefix ? String(text).slice(prefix[0].length).trim() : null;
}
function chatAskNavigator(query){
  const title=lang==='el'?'Navigator · Μόνο εσύ':'Navigator · Only you';
  const d=chatDialog(title,(body,dialog)=>{
    const state={panel:body,log:[],draft:'',privateDialog:dialog};
    dialog.classList.add('wide','chat-navigator');
    dialog.addEventListener('close',()=>{state.panel=null;state.log.length=0;},{once:true});
    if(query)navAskIn(state,query);
    else navigatorDraw(state);
  });
  d.querySelector('textarea')?.focus();
}
async function chatSend(text){
  const s=chat.state,ch=chat.current;if(!s||!ch)return false;
  const body=String(text).replace(/\s+$/,'');if(!body.trim())return false;
  const question=chatPrivateQuery(body);
  if(question!==null){
    // Intercept before either post or edit, even when the local view cannot start.
    chatAskNavigator(question);
    if(chat.edit)return false;
    chat.drafts.delete(ch);
    return true;
  }
  if([...body].length>s.limits.text){chat.notice='tooLong';chatDrawAll();return false;}
  const r=chat.edit?await chatOp('msg.edit',{msg:chat.edit,text:body}):await chatOp('msg.post',{ch,text:body,reply:chat.reply||chat.thread||null}); // D426: in a thread, an answer to its first message
  if(!r){chatDrawAll();return false;}
  chat.reply=null;chat.edit=null;chat.drafts.delete(ch);
  try{await chatLoadMessages(ch);}catch{}
  chat.readAtOpen.set(ch,Infinity);
  chatDrawAll(true);chatMarkRead();return true;
}
async function chatMessageOp(kind,body){if(await chatOp(kind,body)){try{await chatLoadMessages(chat.current);}catch{}}chatDrawAll();}
async function chatStructureOp(kind,body,focus){const r=await chatOp(kind,body);if(r&&!chatChannel(chat.current))chat.current='ch:general';chatDrawAll();if(focus)chatRefocus(focus);return r;}
function chatMoveChannel(ch,cat,before){return chatStructureOp('channel.move',{ch,cat,before},'[data-ch="'+CSS.escape(ch)+'"] .chat-ch');}
function chatMoveCategory(cat,before){return chatStructureOp('category.move',{cat,before},'[data-cat="'+CSS.escape(cat)+'"] .chat-cat-toggle');}
async function chatDiscord(){
  const ok=typeof discordOpen==='function'?await discordOpen():false;
  chat.notice=!ok?'discordError':(typeof discordMessage!=='undefined'&&discordMessage==='d_browser'?'discordBrowser':'discordOpened');chatDrawAll();
}

// ---------------------------------------------------------------- drawing
// Small line icons drawn as SVG nodes (no markup strings; the page's CSP allows no inline style).
const CHAT_ICONS={bubbles:['M4 5h11a2 2 0 0 1 2 2v6a2 2 0 0 1-2 2H9l-4 3v-3H4a2 2 0 0 1-2-2V7a2 2 0 0 1 2-2z','M19 9h1a2 2 0 0 1 2 2v6a2 2 0 0 1-2 2h-1v3l-4-3h-4']};
function chatIcon(name){
  const ns='http://www.w3.org/2000/svg',svg=document.createElementNS(ns,'svg');svg.setAttribute('viewBox','0 0 24 24');svg.setAttribute('width','22');svg.setAttribute('height','22');svg.setAttribute('aria-hidden','true');
  for(const d of CHAT_ICONS[name]||[]){const p=document.createElementNS(ns,'path');p.setAttribute('d',d);p.setAttribute('fill','none');p.setAttribute('stroke','currentColor');p.setAttribute('stroke-width','1.8');p.setAttribute('stroke-linejoin','round');p.setAttribute('stroke-linecap','round');svg.append(p);}
  return svg;
}
function chatEl(tag,cls,text){const e=node(tag,text);if(cls)e.className=cls;return e;}
/* D346: a button's symbol drawn in the page (shell.js), as its only content; its words stay its accessible name */
function chatSym(b,name){if(typeof shellIcon==='function'){b.textContent='';b.append(shellIcon(name));}return b;}
function chatBtn(cls,text,label,fn){const b=chatEl('button',cls,text);b.type='button';if(label){b.title=label;b.setAttribute('aria-label',label);}if(fn)b.onclick=fn;return b;}
function chatAvatar(author,small=false){const p=chatProfile(author),a=chatEl('span','chat-avatar'+(small?' small':''),chatInitials(p.name));a.style.setProperty('--c',p.color);a.dataset.author=author;if(typeof feedRing==='function'&&feedRing(author))a.dataset.ring='1';a.setAttribute('aria-hidden','true');return a;}
function chatPanel(panel,t){
  panel.classList.add('chat-panel');chatPanels.add(panel);
  panel.cleanup=()=>{chatPanels.delete(panel);};
  chatBuild(panel);
  if(!chat.state&&!chat.loading)chatLoad();else chatDraw(panel,true);
}
function chatDrawAll(scrollEnd=false,receipt=false){
  for(const p of [...chatPanels]){
    if(!p.isConnected&&!dockMounts.has(p.dataset.panelView)){chatPanels.delete(p);continue;}
    if(!receipt){chatDraw(p,scrollEnd);continue;}
    const v=p._chat;
    if(v&&chat.mode!=='pm'){
      const key=chatFocusKey(p);
      chatDrawSide(v);
      if(key)chatRestoreFocus(p,key);
    }
  }
  chatThreadsChanged();
  if(typeof shellStoriesDraw==='function')shellStoriesDraw();
  if(typeof feedChanged==='function')feedChanged();
}
function chatRefocus(selector){requestAnimationFrame(()=>{for(const p of chatPanels){const e=p.querySelector(selector);if(e){e.focus();return;}}});}
function chatFocusComposer(){requestAnimationFrame(()=>{for(const p of chatPanels){const e=p.querySelector('.chat-input');if(e&&p.isConnected){e.focus();return;}}});}
function chatBuild(panel){
  const root=chatEl('div','chat-root');root.dataset.chat='1';
  const rail=chatEl('div','chat-rail');rail.setAttribute('role','navigation');rail.setAttribute('aria-label',cw('title'));
  const side=chatEl('div','chat-side');
  const main=chatEl('div','chat-main');main.setAttribute('role','region');main.setAttribute('aria-label',cw('title'));
  const head=chatEl('div','chat-head'),banner=chatEl('div','chat-banner-slot'),log=chatEl('div','chat-log');
  log.setAttribute('role','log');log.setAttribute('aria-live','polite');log.tabIndex=0;
  const compose=chatEl('div','chat-compose');
  main.append(head,banner,log,compose);root.append(rail,side,main);
  const scrim=chatEl('div','chat-scrim');scrim.onclick=()=>{chat.side=false;chatDrawAll();};root.append(scrim);
  panel.replaceChildren(root);
  panel._chat={root,rail,side,head,banner,log,compose,input:null};
  chatBuildCompose(panel);
  if(typeof pmBuild==='function')pmBuild(panel._chat);
}
function chatDraw(panel,scrollEnd=false){
  const v=panel._chat;if(!v)return;
  v.root.classList.toggle('side-open',chat.side);
  v.root.classList.toggle('pm-mode',chat.mode==='pm');
  const focusKey=chatFocusKey(panel);
  if(chat.mode==='pm'&&typeof pmDraw==='function'){chatDrawRail(v);pmDraw(v,scrollEnd);}
  else{if(v.pmDrawn&&typeof pmHide==='function')pmHide(v);chatDrawRail(v);chatDrawSide(v);chatDrawHead(v);chatDrawBanner(v);chatDrawLog(v,scrollEnd);chatDrawCompose(panel);}
  if(focusKey)chatRestoreFocus(panel,focusKey);
}
function chatFocusKey(panel){const a=panel.ownerDocument.activeElement;if(!a||!panel.contains(a)||a.classList.contains('chat-input'))return null;return a.dataset.focus||null;}
function chatRestoreFocus(panel,key){const e=panel.querySelector('[data-focus="'+CSS.escape(key)+'"]');if(e&&panel.ownerDocument.activeElement!==e)e.focus();}
function chatDrawRail(v){
  const home=chatBtn('chat-server home','M',cw('home'),chat.mode==='pm'&&typeof pmLeave==='function'?pmLeave:null);if(chat.mode!=='pm')home.setAttribute('aria-current','true');home.dataset.focus='rail-home';
  const sep=chatEl('span','chat-rail-sep');sep.setAttribute('aria-hidden','true');
  const dc=chatBtn('chat-server discord','',cw('discordHint'),chatDiscord);dc.append(chatIcon('bubbles'));dc.dataset.chatDiscord='1';dc.dataset.focus='rail-discord';
  const add=chatBtn('chat-server add','+',cw('createCategory'),typeof pmgChooser==='function'?pmgChooser:()=>chatCategoryDialog(null));add.dataset.focus='rail-add';
  const explore=chatBtn('chat-server explore','#',cw('browse'),chatBrowseDialog);explore.dataset.focus='rail-browse';explore.dataset.chatBrowse='1';
  const priv=typeof pmRailButton==='function'?pmRailButton():null;
  v.rail.replaceChildren(home,...(priv?[priv]:[]),sep,dc,add,explore);
}
function chatDrawSide(v){
  const s=chat.state;
  const headBtn=chatBtn('chat-server-head','',cw('menu'),()=>{chat.menu=!chat.menu;chatDrawAll();});headBtn.dataset.focus='menu';headBtn.dataset.chatMenu='1';
  headBtn.setAttribute('aria-expanded',chat.menu?'true':'false');headBtn.setAttribute('aria-haspopup','true');
  headBtn.append(chatEl('span','chat-server-name',cw('server')),chatEl('span','chat-chevron-big',chat.menu?'✕':'⌄'));
  const parts=[headBtn];
  if(chat.menu){
    const menu=chatEl('div','chat-menu');menu.setAttribute('role','menu');
    const item=(label,icon,fn,key)=>{const b=chatBtn('chat-menu-item','',null,()=>{chat.menu=false;chatDrawAll();fn();});b.setAttribute('role','menuitem');b.dataset.focus='menu-'+key;b.dataset.chatAction=key;b.append(chatEl('span','',label),chatEl('span','chat-menu-icon',icon));return b;};
    menu.append(item(cw('createChannel'),'＋',()=>chatChannelDialog(null,'cat:general'),'create-channel'),item(cw('createCategory'),'▤',()=>chatCategoryDialog(null),'create-category'),
      item(cw('browse'),'#',chatBrowseDialog,'browse'),chatEl('hr'),item(cw('profile'),'✎',chatProfileDialog,'profile'),item(cw('discord'),'↗',chatDiscord,'discord'));
    menu.onkeydown=e=>{if(e.key==='Escape'){chat.menu=false;chatDrawAll();chatRefocus('[data-chat-menu]');}};
    parts.push(menu);
  }
  const list=chatEl('div','chat-channels');list.setAttribute('role','navigation');list.setAttribute('aria-label',cw('channels'));
  if(s){
    const sv=chatBtn('chat-saved-row','',cw('savedTitle'),chatSavedDialog);sv.dataset.focus='saved-row';sv.dataset.chatSaved=String((s.saved||[]).length);
    if(typeof shellIcon==='function')sv.append(shellIcon('bookmark'));
    sv.append(chatEl('span','chat-ch-name',cw('saved')));if((s.saved||[]).length)sv.append(chatEl('span','chat-saved-n',String(s.saved.length)));list.append(sv);
    const collapsed=new Set(s.prefs.collapsed);
    for(const cat of chatLayout(s,chatCourses(),chatFollowed())){
      if(cat.kind==='semester'&&!cat.channels.length)continue;
      list.append(chatCategory(cat,collapsed.has(cat.id)));
    }
  }else list.append(chatEl('p','chat-side-empty',chat.failed?cw('error'):cw('loading')));
  parts.push(list);
  if(s){
    const me=chatEl('div','chat-me');
    const who=chatBtn('chat-me-who','',cw('profile'),chatProfileDialog);who.dataset.focus='me-who';who.append(chatEl('span','chat-me-name',s.me.name),chatEl('span','chat-me-sub','#'+s.me.tag+' · '+(s.relay?.on?cw('relaySub'):cw(s.transport?.on?'lanSub':'local'))));
    const gear=chatBtn('chat-icon-btn visible','⚙',cw('profile'),chatProfileDialog);gear.dataset.focus='profile';gear.dataset.chatProfile='1';
    const av=chatAvatar(s.me.author);av.classList.add('me');
    me.append(av,who,gear);parts.push(me);
  }
  v.side.replaceChildren(...parts);
}
function chatCategory(cat,isCollapsed){
  const box=chatEl('div','chat-cat');box.setAttribute('role','group');box.dataset.cat=cat.id;if(isCollapsed)box.dataset.collapsed='1';
  const head=chatEl('div','chat-cat-head');
  const name=chatCategoryName(cat);
  const toggle=chatBtn('chat-cat-toggle','',cw('collapse',{n:name}),()=>chatToggleCategory(cat.id));toggle.dataset.focus='cat-'+cat.id;
  toggle.setAttribute('aria-expanded',isCollapsed?'false':'true');
  toggle.append(chatEl('span','chat-chevron','▾'),chatEl('span','chat-cat-name',name));
  head.append(toggle);
  if(cat.kind!=='semester'){
    const add=chatBtn('chat-icon-btn','＋',cw('addChannel',{n:name}),()=>chatChannelDialog(null,cat.id));add.dataset.focus='add-'+cat.id;add.dataset.chatAdd=cat.id;
    head.append(add);
    if(cat.kind==='user'&&chatMine(cat)){const edit=chatBtn('chat-icon-btn','⚙',cw('categorySettings'),()=>chatCategoryDialog(cat));edit.dataset.focus='catset-'+cat.id;edit.dataset.chatCatEdit=cat.id;head.append(edit);}
    chatDropTarget(head,cat.id,null);
  }
  if(cat.kind==='user'&&chatMine(cat)){
    head.draggable=true;head.ondragstart=e=>{e.dataTransfer.setData('application/x-desmou-chat',JSON.stringify({type:'cat',id:cat.id}));e.dataTransfer.effectAllowed='move';box.classList.add('dragging');};
    head.ondragend=()=>box.classList.remove('dragging');
    toggle.addEventListener('keydown',e=>{if(e.altKey&&(e.key==='ArrowUp'||e.key==='ArrowDown')){e.preventDefault();chatKeyMoveCategory(cat.id,e.key==='ArrowUp'?-1:1);}});
    toggle.title=cw('collapse',{n:name})+' · '+cw('moveUp');
  }
  box.append(head);
  const items=chatEl('div','chat-cat-items');
  const cur=chatShownRow();
  for(const c of cat.channels){
    const shown=!isCollapsed||c.id===cur||(chat.state.stats[c.id]?.unread||0)>0;
    if(shown)items.append(chatChannelRow(c,cat));
  }
  box.append(items);
  return box;
}
// The row of the sidebar that shows where the person is: a thread (not in the list) shows its course's channel.
function chatShownRow(){const t=chatThreadParts(chat.current);return t?t.channel:chat.current;}
function chatChannelRow(c,cat){
  const row=chatEl('div','chat-ch-row');row.dataset.ch=c.id;
  const st=chat.state.stats[c.id],unread=st?.unread||0;
  const b=chatBtn('chat-ch'+(unread?' unread':''),'',null,()=>chatSelect(c.id));b.dataset.focus='ch-'+c.id;b.dataset.card='channel';b.dataset.cardId=c.id; // D5
  if(c.id===chat.current)b.setAttribute('aria-current','page');else if(c.id===chatShownRow())b.setAttribute('aria-current','true');
  b.append(chatEl('span','chat-hash',c.kind==='course'?'§':'#'),chatEl('span','chat-ch-name',chatChannelName(c)));
  if(unread){const at=st?.mentions||0,badge=chatEl('span','chat-badge'+(at?' mention':''),at?'@'+(at>99?'99+':at):unread>99?'99+':String(unread));if(at)badge.title=cw('mentionsN',{n:at});b.append(badge);}
  const mine=c.kind==='text'&&chatMine(c);
  b.title=chatChannelTopic(c)+(mine?' · '+cw('moveUp'):'');
  row.append(b);
  if(mine){const gear=chatBtn('chat-icon-btn chat-gear','⚙',cw('channelSettings'),()=>chatChannelDialog(c,c.cat||cat.id));gear.dataset.focus='chset-'+c.id;row.append(gear);}
  if(c.kind==='text')chatDropTarget(row,c.cat,c.id);  // others' rows are places to put one's own channel
  if(mine){
    row.draggable=true;
    row.ondragstart=e=>{e.dataTransfer.setData('application/x-desmou-chat',JSON.stringify({type:'ch',id:c.id}));e.dataTransfer.effectAllowed='move';row.classList.add('dragging');};
    row.ondragend=()=>row.classList.remove('dragging');
    b.addEventListener('keydown',e=>{if(e.altKey&&(e.key==='ArrowUp'||e.key==='ArrowDown')){e.preventDefault();chatKeyMoveChannel(c.id,e.key==='ArrowUp'?-1:1);}});
  }
  return row;
}
// Drop: a channel before `before` in `cat` (before null: at the end), a category before another.
function chatDropTarget(el,cat,before){
  el.addEventListener('dragover',e=>{
    if(!e.dataTransfer.types.includes('application/x-desmou-chat'))return;
    e.preventDefault();e.dataTransfer.dropEffect='move';
    const after=before&&e.offsetY>el.offsetHeight/2;el.classList.toggle('drop-before',!after);el.classList.toggle('drop-after',!!after);
  });
  el.addEventListener('dragleave',()=>el.classList.remove('drop-before','drop-after'));
  el.addEventListener('drop',e=>{
    el.classList.remove('drop-before','drop-after');
    let d;try{d=JSON.parse(e.dataTransfer.getData('application/x-desmou-chat'));}catch{return;}
    e.preventDefault();
    if(d.type==='ch'){
      let target=before;
      if(before&&e.offsetY>el.offsetHeight/2){const list=chat.state.channels.filter(x=>x.cat===cat).map(x=>x.id);const i=list.indexOf(before);target=list[i+1]??null;if(target===d.id)target=list[i+2]??null;}
      if(target===d.id)return;chatMoveChannel(d.id,cat,target);
    }else if(d.type==='cat'&&cat!=='cat:general'&&d.id!==cat&&before===null){chatMoveCategory(d.id,cat);}
    else if(d.type==='cat'&&cat==='cat:general'){const first=chat.state.categories.find(c=>c.kind==='user');if(first&&first.id!==d.id)chatMoveCategory(d.id,first.id);}
  });
}
function chatKeyMoveChannel(ch,dir){
  const s=chat.state,c=s.channels.find(x=>x.id===ch);if(!c)return;
  const cats=s.categories.map(x=>x.id),list=s.channels.filter(x=>x.cat===c.cat).map(x=>x.id),i=list.indexOf(ch);
  if(dir<0){
    if(i>0)return chatMoveChannel(ch,c.cat,list[i-1]);
    const k=cats.indexOf(c.cat);if(k>0)return chatMoveChannel(ch,cats[k-1],null);
  }else{
    if(i<list.length-1)return chatMoveChannel(ch,c.cat,list[i+2]??null);
    const k=cats.indexOf(c.cat);if(k>=0&&k<cats.length-1){const next=s.channels.filter(x=>x.cat===cats[k+1]);return chatMoveChannel(ch,cats[k+1],next[0]?.id??null);}
  }
}
function chatKeyMoveCategory(cat,dir){
  const users=chat.state.categories.filter(c=>c.kind==='user').map(c=>c.id),i=users.indexOf(cat);
  if(dir<0&&i>0)return chatMoveCategory(cat,users[i-1]);
  if(dir>0&&i<users.length-1)return chatMoveCategory(cat,users[i+2]??null);
}
async function chatToggleCategory(cat){
  const p=chat.state.prefs,set=new Set(p.collapsed);if(set.has(cat))set.delete(cat);else set.add(cat);
  chat.state.prefs={...p,collapsed:[...set]};chatDrawAll();
  await chatPrefs({collapsed:[...set].slice(0,120)});
}
function chatDrawHead(v){
  const c=chatChannel(chat.current);
  const menu=chatBtn('chat-icon-btn visible chat-side-toggle','☰',cw('toggleSide'),()=>{chat.side=!chat.side;chatDrawAll();});menu.dataset.focus='side-toggle';
  const h=chatEl('h2','chat-title');h.append(chatEl('span','chat-hash big',c?.kind==='course'?'§':c?.kind==='thread'?'💬':'#'),chatEl('span','chat-title-name',chatChannelName(c)));
  let topic;
  if(c?.kind==='text'&&chatMine(c)){topic=chatBtn('chat-topic',chatChannelTopic(c),cw('channelSettings'),()=>chatChannelDialog(c,c.cat));topic.dataset.focus='topic';}
  else{topic=chatEl('p','chat-topic static',chatChannelTopic(c));if(c?.by)topic.title=cw('madeBy',{n:chatProfile(c.by).name});}
  const parts=[menu,h,topic];
  if(c?.kind==='course'&&c.course){const open=chatBtn('chat-head-action',cw('openCourse'),null,()=>workspaceOpen('course',c.course.id));open.dataset.focus='open-course';parts.push(open);}
  if(c?.kind==='thread'){
    const back=chatBtn('chat-head-action',cw('toCoursePage'),null,()=>chatThreadBack(c));back.dataset.focus='thread-back';back.dataset.chatThreadBack='1';
    const chan=chatBtn('chat-head-action',cw('toCourseChannel'),null,()=>chatSelect(c.courseChannel));chan.dataset.focus='thread-channel';
    parts.push(back,chan);
  }
  const people=chatSym(chatBtn('chat-icon-btn visible chat-people','👥',cw('members'),chatMembersDialog),'users');people.dataset.focus='head-members';people.dataset.chatMembers='1';parts.push(people);
  const find=chatSym(chatBtn('chat-icon-btn visible chat-find','🔍',cw('search'),chatSearchDialog),'search');find.dataset.focus='head-search';find.dataset.chatFind='1';parts.push(find);
  const t=chat.state?.transport,on=!!t?.on;
  const net=chatBtn('chat-head-action lan'+(on?' on':''),on?cw('lanOn',{n:t.peers}):cw('lanConnect'),cw('lanTitle'),chatLanDialog);net.dataset.focus='head-lan';net.dataset.chatLan=on?'on':'off';parts.push(net);
  const r=chat.state?.relay;
  if(r?.available){const ron=!!r.on,web=chatBtn('chat-head-action relay'+(ron?' on':'')+(ron&&r.error?' warn':''),ron?cw('relayOn'):cw('relayConnect'),cw('relayTitle'),chatRelayDialog);web.dataset.focus='head-relay';web.dataset.chatRelay=ron?'on':'off';parts.push(web);}
  const dc=chatBtn('chat-head-action discord','Discord',cw('discordHint'),chatDiscord);dc.dataset.focus='head-discord';parts.push(dc);
  v.head.replaceChildren(...parts);
}
function chatDrawBanner(v){
  const parts=[];let hidden=chatStored('chat.localNote')==='seen';
  if(chat.state?.transport?.on||chat.state?.relay?.on)hidden=true;  // connected: the note about a local chat no longer holds
  if(!hidden&&chat.state){
    const b=chatEl('div','chat-banner');b.setAttribute('role','note');
    b.append(chatEl('span','chat-banner-dot'),chatEl('span','chat-banner-text',cw('localNote')+' '+cw('localNoteDiscord')));
    if(!chat.state.transport?.on){const net=chatBtn('chat-banner-btn lan',cw('lanConnect'),cw('lanTitle'),chatLanDialog);net.dataset.focus='banner-lan';b.append(net);}
    if(chat.state.relay?.available&&!chat.state.relay.on){const web=chatBtn('chat-banner-btn relay',cw('relayConnect'),cw('relayTitle'),chatRelayDialog);web.dataset.focus='banner-relay';b.append(web);}
    const dc=chatBtn('chat-banner-btn',cw('discord'),cw('discordHint'),chatDiscord);dc.dataset.focus='banner-discord';
    const ok=chatBtn('chat-banner-btn quiet',cw('dismiss'),null,()=>{try{localStorage.setItem('desmou.chat.localNote','seen');}catch{}chatDrawAll();});ok.dataset.focus='banner-ok';
    b.append(dc,ok);parts.push(b);
  }
  if(chat.notice){const n=chatEl('p','chat-notice'+(/^discord(Opened|Browser)$/.test(chat.notice)?' ok':''),cw(chat.notice,{n:chat.state?.limits?.text??4000}));n.setAttribute('role','status');parts.push(n);}
  const pb=chatPinBar();if(pb)parts.push(pb);
  v.banner.replaceChildren(...parts);
}
// ---------------------------------------------------------------- D426: threads of answers (USER 10/12/2026, «νήματα απαντήσεων στο chat»)
// Built from the loaded messages: an answer names the message it answers (m.reply.id); a thread is a message and every answer under it,
// at any depth. Nothing new is stored or sent: a thread is a view of the channel.
function chatReplyIndex(items){const by=new Map();for(const x of items||[]){const r=x.reply?.id;if(r){if(!by.has(r))by.set(r,[]);by.get(r).push(x.id);}}return by;}
function chatReplyCount(id){const entry=chat.messages.get(chat.current);if(!entry)return 0;
  if(entry._replies?.items!==entry.items||entry._replies.n!==entry.items.length)entry._replies={items:entry.items,n:entry.items.length,by:chatReplyIndex(entry.items)};
  let n=0;const seen=new Set([id]),todo=[id];while(todo.length){for(const k of entry._replies.by.get(todo.pop())||[])if(!seen.has(k)){seen.add(k);n++;todo.push(k);}}return n;}
function chatThreadItems(items,root){const by=chatReplyIndex(items),keep=new Set([root]),todo=[root];while(todo.length)for(const k of by.get(todo.pop())||[])if(!keep.has(k)){keep.add(k);todo.push(k);}return items.filter(x=>keep.has(x.id));}
function chatThreadOpen(id){chat.thread=id||null;chat.reply=null;chatDrawAll();if(typeof histNote==='function')histNote();chatFocusComposer();}
// {root, text, author, count, at} of the loaded channel `ch`'s threads with at least one answer, newest first (web/threads.js lists them).
function chatReplyThreads(ch){const entry=chat.messages.get(ch);if(!entry)return [];const by=chatReplyIndex(entry.items),out=[];
  for(const m of entry.items){if(!by.has(m.id)||m.deleted)continue;const all=chatThreadItems(entry.items,m.id);out.push({root:m.id,text:String(m.text||''),author:m.author,count:all.length-1,at:all.at(-1)?.at||m.at,words:all.map(x=>x.text||'').join(' ').slice(0,1200)});}
  return out.sort((a,b)=>b.at-a.at);}
function chatDrawLog(v,scrollEnd){
  const log=v.log,atEnd=log.scrollHeight-log.scrollTop-log.clientHeight<40,oldTop=log.scrollTop;
  const c=chatChannel(chat.current),entry=chat.messages.get(chat.current);
  const parts=[];
  if(entry?.more){const older=chatBtn('chat-older',cw('older'),null,async()=>{const h=log.scrollHeight;try{await chatLoadMessages(chat.current,true);}catch{}chatDrawAll();log.scrollTop=log.scrollHeight-h;});older.dataset.focus='older';parts.push(older);}
  else if(c){
    const w=chatEl('div','chat-welcome');const icon=chatEl('div','chat-welcome-icon',c.kind==='course'?'§':c.kind==='thread'?'💬':'#');
    const name=chatChannelName(c);
    w.append(icon,chatEl('h3','',cw('welcome',{n:name})),chatEl('p','',c.kind==='thread'?cw('welcomeThread',{n:c.course.title+' · '+chatThreadLabel(c)}):c.kind==='course'&&c.course?cw('welcomeCourse',{n:c.course.title}):cw('welcomeText',{n:name})+' '+chatChannelTopic(c)));
    parts.push(w);
  }
  if(entry&&chat.thread){ // D426: the thread's bar, and only its messages below
    const root=entry.items.find(x=>x.id===chat.thread);
    if(!root)chat.thread=null;
    else{const bar=chatEl('div','chat-thread-bar');bar.setAttribute('role','group');
      const back=chatBtn('chat-thread-back',cw('threadBack'),null,()=>chatThreadOpen(null));if(typeof shellIcon==='function')back.prepend(shellIcon('chevronleft'));back.dataset.focus='thread-back';
      bar.append(back,chatEl('span','chat-thread-title',cw('threadOf',{n:chatProfile(root.author).name})+' · '+String(root.text||'').replace(/\s+/g,' ').slice(0,90)));parts.push(bar);}
  }
  if(entry){
    const me=chat.state.me.author,read=chat.readAtOpen.get(chat.current)??Infinity;
    const items=chat.thread?chatThreadItems(entry.items,chat.thread):entry.items;
    for(const row of chatPlan(items,me,read)){
      if(row.t==='day'){const d=chatEl('div','chat-day');d.setAttribute('role','separator');d.append(chatEl('span','',chatDayLabel(row.at)));parts.push(d);}
      else if(row.t==='new'){const d=chatEl('div','chat-new');d.setAttribute('role','separator');d.append(chatEl('span','',cw('newMessages')));parts.push(d);}
      else parts.push(chatMessage(row.m,row.head));
    }
  }else if(!chat.failed)parts.push(chatEl('p','chat-loading',cw('loading')));
  log.replaceChildren(...parts);
  // Formulas through the installed KaTeX (lazy, as in Documents); without it they stay TeX, asked once.
  if(log.querySelector('.md-math')){
    if(chat.noKatex||typeof mdMath!=='function')for(const e of log.querySelectorAll('.md-math'))e.classList.add('md-raw');
    else mdMath(log).then(r=>{if(r&&r.katex===false)chat.noKatex=true;}).catch(()=>{chat.noKatex=true;});
  }
  log.scrollTop=scrollEnd||atEnd?log.scrollHeight:oldTop;
}
function chatMessage(m,head){
  const me=chat.state.me.author,mine=m.author===me,p=chatProfile(m.author);
  const box=chatEl('article','chat-msg'+(head?' head':'')+(chat.edit===m.id?' editing':'')+(m.pinned?' pinned':'')+(chat.flash&&chat.flash.id===m.id&&Date.now()<chat.flash.until?' flash':''));box.dataset.msg=m.id;box.style.setProperty('--c',p.color);
  box.setAttribute('aria-label',p.name+', '+chatClock(m.at));
  if(m.reply){
    const r=m.reply,ref=chatBtn('chat-reply-ref','',cw('jump'),()=>chatJump(r.id));
    if(r.deleted)ref.append(chatEl('span','chat-reply-text muted',cw('replyDeleted')));
    else{const rp=chatProfile(r.author),av=chatAvatar(r.author,true);const nm=chatEl('span','chat-reply-name','@'+rp.name);nm.style.setProperty('--c',rp.color);ref.append(av,nm,chatEl('span','chat-reply-text',chatExcerpt(r.text)));}
    box.append(ref);
  }
  if(head){const av=chatAvatar(m.author);av.dataset.card='person';av.dataset.cardId=m.author;box.append(av);}else{const t=chatEl('time','chat-gutter',chatClock(m.at));t.dateTime=new Date(m.at).toISOString();box.append(t);}
  const main=chatEl('div','chat-msg-main');
  if(m.pinned){const pc=chatEl('div','chat-pinned');if(typeof shellIcon==='function')pc.append(shellIcon('pin'));pc.append(chatEl('span','',cw('pinned')+' · '+chatProfile(m.pinned.by).name));main.append(pc);}
  if(head){
    const h=chatEl('div','chat-msg-head'),au=chatEl('span','chat-author',p.name);au.dataset.card='person';au.dataset.cardId=m.author;h.append(au,chatEl('span','chat-tag','#'+p.tag)); // D5
    if(chatIsMod(m.author)){const mt=chatEl('span','chat-mod',cw('modTag'));mt.title=cw('modTitle');h.append(mt);}
    if(mine)h.append(chatEl('span','chat-you',cw('you')));
    const t=chatEl('time','chat-when',chatDayLabel(m.at)+' '+chatClock(m.at));t.dateTime=new Date(m.at).toISOString();h.append(t);main.append(h);
  }
  const body=chatEl('div','chat-body');
  try{body.append(typeof mdRender==='function'?mdRender(chatBreaks(m.text)):document.createTextNode(m.text));}catch{body.textContent=m.text;}
  chatMentionize(body);
  if(m.edited){const e=chatEl('span','chat-edited',cw('edited'));e.title=chatDayLabel(m.edited)+' '+chatClock(m.edited);body.append(e);}
  main.append(body);
  if(m.reactions.length){
    const rs=chatEl('div','chat-reactions');
    for(const r of m.reactions){
      const on=r.by.includes(me),b=chatBtn('chat-react','',cw('reactionBy',{e:r.emoji,n:r.by.map(a=>chatProfile(a).name).join(', ')}),()=>chatMessageOp('msg.react',{msg:m.id,emoji:r.emoji,on:!on}));
      b.setAttribute('aria-pressed',on?'true':'false');b.append(chatEl('span','',r.emoji),chatEl('span','chat-react-n',String(r.by.length)));rs.append(b);
    }
    main.append(rs);
  }
  // D426: a message others answered carries «n απαντήσεις», which opens its thread (the message and every answer under it).
  const nReplies=chatReplyCount(m.id);
  if(nReplies&&chat.thread!==m.id){const t=chatBtn('chat-thread-pill',cw(nReplies===1?'threadOne':'threadMany',{n:nReplies}),null,()=>chatThreadOpen(m.id));
    if(typeof shellIcon==='function')t.prepend(shellIcon('reply'));t.dataset.threadRoot=m.id;main.append(t);}
  if(chat.confirm===m.id){
    const c=chatEl('div','chat-confirm');c.append(chatEl('span','',cw('deleteAsk')));
    const yes=chatBtn('chat-danger',cw('yes'),null,()=>{chat.confirm=null;chatMessageOp('msg.delete',{msg:m.id});});yes.dataset.focus='confirm-'+m.id;
    const no=chatBtn('',cw('no'),null,()=>{chat.confirm=null;chatDrawAll();});
    c.append(yes,no);main.append(c);
  }
  if(chat.picker===m.id){
    const pick=chatEl('div','chat-picker');pick.setAttribute('role','group');pick.setAttribute('aria-label',cw('react'));
    for(const e of chat.state.reactions){const on=m.reactions.some(r=>r.emoji===e&&r.by.includes(me));const b=chatBtn('chat-pick',e,e,()=>{chat.picker=null;chatMessageOp('msg.react',{msg:m.id,emoji:e,on:!on});});b.dataset.focus='pick-'+m.id+e;pick.append(b);}
    pick.onkeydown=e=>{if(e.key==='Escape'){chat.picker=null;chatDrawAll();}};
    main.append(pick);
  }
  box.append(main);
  const tools=chatEl('div','chat-tools');
  const react=chatSym(chatBtn('','☺',cw('react'),()=>{chat.picker=chat.picker===m.id?null:m.id;chatDrawAll();chatRefocus('.chat-picker .chat-pick');}),'smile');react.dataset.focus='react-'+m.id;
  const reply=chatSym(chatBtn('','↩',cw('reply'),()=>{chat.reply=m.id;chat.edit=null;chatDrawAll();chatFocusComposer();}),'reply');reply.dataset.focus='reply-'+m.id;
  // D346 (Threads, Instagram): a heart under the post, one touch: the same reaction as ❤️ in the picker (msg.react, nothing new in the protocol); a double click on the post does it too.
  const likes=m.reactions.find(r=>r.emoji===CHAT_LIKE),liked=!!likes&&likes.by.includes(me);
  const like=chatSym(chatBtn('chat-like'+(liked?' on':''),'♡',cw('like'),()=>chatLike(m,!liked)),'heart');like.setAttribute('aria-pressed',liked?'true':'false');like.dataset.focus='like-'+m.id;if(likes)like.append(chatEl('span','chat-like-n',String(likes.by.length)));
  tools.append(like,reply,react);
  const isSaved=chatSaved().includes(m.id),save=chatSym(chatBtn('chat-save'+(isSaved?' on':''),'⚑',isSaved?cw('unsave'):cw('save'),()=>chatSaveToggle(m.id)),'bookmark');save.setAttribute('aria-pressed',isSaved?'true':'false');save.dataset.focus='save-'+m.id;tools.append(save);
  if(chatCanPin()){const pin=chatSym(chatBtn('chat-pin'+(m.pinned?' on':''),'📌',m.pinned?cw('unpin'):cw('pin'),()=>chatMessageOp('msg.pin',{msg:m.id,on:!m.pinned})),'pin');pin.setAttribute('aria-pressed',m.pinned?'true':'false');pin.dataset.focus='pin-'+m.id;tools.append(pin);}
  if(!mine){const block=chatSym(chatBtn('chat-tool-block','⊘',cw('block'),()=>chatBlockDialog(m.author)),'block');block.dataset.focus='block-'+m.id;tools.append(block);}
  if(mine){
    const edit=chatSym(chatBtn('','✎',cw('edit'),()=>chatStartEdit(m)),'pencil');edit.dataset.focus='edit-'+m.id;
    const del=chatSym(chatBtn('chat-danger-ink','🗑',cw('del'),()=>{chat.confirm=m.id;chatDrawAll();chatRefocus('[data-focus="confirm-'+m.id+'"]');}),'trash');del.dataset.focus='del-'+m.id;
    tools.append(edit,del);
  }
  box.append(tools);
  body.addEventListener('dblclick',e=>{if(e.target.closest?.('a,button,pre,code'))return;const r=m.reactions.find(x=>x.emoji===CHAT_LIKE);if(!(r&&r.by.includes(me)))chatLike(m,true,box);else chatHeartPop(box);});
  return box;
}
const CHAT_LIKE='❤️';
/* The heart pops over the post, then the reaction is sent (or taken back). */
function chatHeartPop(box){const h=chatEl('span','chat-heart-pop','♥');h.setAttribute('aria-hidden','true');box.append(h);setTimeout(()=>h.remove(),900);}
function chatLike(m,on,box){if(on)chatHeartPop(box||document.querySelector('[data-msg="'+CSS.escape(m.id)+'"]')||document.body);chatMessageOp('msg.react',{msg:m.id,emoji:CHAT_LIKE,on});}
/* D347: who may pin, the moderators, the saved messages, the pins of the channel, and the mentions. A pin is the event msg.pin
   (the creator of the channel or a moderator: the log decides, a refusal is 409); a saved message is private (the prefs). */
function chatCanPin(){const c=chatChannel(chat.current);return !!chat.state&&!!c&&(chat.state.me.mod===true||(c.kind==='text'&&chatMine(c)));}
function chatIsMod(author){return !!chat.state?.moderators?.mods?.includes(author);}
function chatSaved(){return chat.state?.saved||[];}
const CHAT_SAVED_MAX=500;
async function chatSaveToggle(id){
  const list=chatSaved(),next=list.includes(id)?list.filter(x=>x!==id):[...list,id].slice(-CHAT_SAVED_MAX);
  await chatPrefs({saved:next});chatDrawAll();
}
function chatPinBar(){
  const pins=chat.messages.get(chat.current)?.pins||[];if(!pins.length)return null;
  const b=chatBtn('chat-pinbar','',cw('pinsTitle'),chatPinsDialog);b.dataset.focus='pinbar';b.dataset.chatPinbar=String(pins.length);
  if(typeof shellIcon==='function')b.append(shellIcon('pin'));
  b.append(chatEl('b','',cw('nPinned',{n:pins.length})),chatEl('span','chat-pinbar-text',chatProfile(pins[0].author).name+': '+chatExcerpt(pins[0].text,120)));
  return b;
}
function chatPinsDialog(){
  chatDialog(cw('pinsTitle'),(body,d)=>{
    const pins=chat.messages.get(chat.current)?.pins||[];
    if(!pins.length)body.append(chatEl('p','chat-muted',cw('pinsNone')));
    for(const m of pins){
      const row=chatEl('div','chat-pin-row');row.dataset.pin=m.id;
      const who=chatEl('div','chat-pin-who');who.append(chatAvatar(m.author,true),chatEl('b','',chatProfile(m.author).name),chatEl('time','',chatDayLabel(m.at)+' '+chatClock(m.at)));
      row.append(who,chatEl('p','chat-pin-text',chatExcerpt(m.text,400)));
      const go=chatBtn('chat-quiet',cw('jump'),null,()=>{d.close();chatJump(m.id);});row.append(go);
      if(chatCanPin()){const un=chatBtn('chat-quiet',cw('unpin'),null,async()=>{await chatMessageOp('msg.pin',{msg:m.id,on:false});d.close();if((chat.messages.get(chat.current)?.pins||[]).length)chatPinsDialog();});un.dataset.chatUnpin=m.id;row.append(un);}
      body.append(row);
    }
    body.append(chatEl('p','chat-muted',cw('pinsNote')));
  });
}
async function chatSavedDialog(){
  let list=[];try{list=(await api('/api/chat/saved',{})).messages;}catch{chatFail({});}
  chatDialog(cw('savedTitle'),(body,d)=>{
    if(!list.length)body.append(chatEl('p','chat-muted',cw('savedEmpty')));
    for(const m of list){
      const row=chatEl('div','chat-pin-row');row.dataset.saved=m.id;
      const c=chatChannel(m.ch),who=chatEl('div','chat-pin-who');who.append(chatAvatar(m.author,true),chatEl('b','',chatProfile(m.author).name),chatEl('time','',chatDayLabel(m.at)+' '+chatClock(m.at)),chatEl('span','chat-muted',cw('inChannel',{n:c?chatChannelName(c):m.ch})));
      row.append(who,chatEl('p','chat-pin-text',chatExcerpt(m.text,400)));
      row.append(chatBtn('chat-quiet',cw('open'),null,async()=>{d.close();await chatSelect(m.ch);chatJump(m.id);}),chatBtn('chat-quiet',cw('unsave'),null,async()=>{await chatSaveToggle(m.id);d.close();chatSavedDialog();}));
      body.append(row);
    }
    body.append(chatEl('p','chat-muted',cw('savedPrivate')));
  });
}
// @name#tag in a message: a chip over the text (not in code, links or formulas); the person's own is stronger. The names are those of the profiles in the state.
function chatMentionize(root){
  const s=chat.state;if(!s||!root)return;
  const handles=new Map();
  for(const [a,p] of Object.entries(s.profiles||{}))handles.set('@'+p.name+'#'+p.tag,a);
  handles.set('@'+s.me.name+'#'+s.me.tag,s.me.author);
  const names=[...handles.keys()].sort((a,b)=>b.length-a.length).slice(0,400).map(h=>h.replace(/[.*+?^${}()|[\]\\]/g,'\\$&'));
  const re=new RegExp('(^|[^\\p{L}\\p{N}_])('+names.join('|')+')(?![0-9])','gu');
  const walker=document.createTreeWalker(root,NodeFilter.SHOW_TEXT,{acceptNode:n=>n.parentElement?.closest('a,code,pre,.md-math,.md-raw')?NodeFilter.FILTER_REJECT:NodeFilter.FILTER_ACCEPT});
  const nodes=[];while(walker.nextNode())nodes.push(walker.currentNode);
  for(const n of nodes){
    const text=n.nodeValue;re.lastIndex=0;let last=0,m,frag=null;
    while((m=re.exec(text))){
      frag=frag||document.createDocumentFragment();
      const at=m.index+m[1].length,author=handles.get(m[2]);
      frag.append(text.slice(last,at));
      const chip=chatEl('span','chat-mention'+(author===s.me.author?' me':''),m[2]);chip.dataset.card='person';chip.dataset.cardId=author;frag.append(chip);
      last=at+m[2].length;
    }
    if(frag){frag.append(text.slice(last));n.replaceWith(frag);}
  }
}
function chatMentionPeople(q){
  const s=chat.state;if(!s)return [];
  const blocked=new Set(s.prefs?.blocked||[]),people=Object.entries(s.profiles||{}).filter(([a])=>!blocked.has(a)).map(([a,p])=>({author:a,name:p.name,tag:p.tag}));
  if(!people.some(p=>p.author===s.me.author))people.push({author:s.me.author,name:s.me.name,tag:s.me.tag});
  const low=q.toLowerCase(),starts=p=>p.name.toLowerCase().startsWith(low);
  return people.filter(p=>p.name.toLowerCase().includes(low)||('#'+p.tag).startsWith(low)).sort((a,b)=>(starts(b)-starts(a))||a.name.localeCompare(b.name)).slice(0,6);
}
function chatMentionUpdate(panel){
  const v=panel._chat,i=v.input,upto=i.value.slice(0,i.selectionStart??i.value.length),m=/(?:^|[\s(])@([^\s@#]{0,24})$/u.exec(upto);
  const items=m?chatMentionPeople(m[1]):[];
  if(m&&upto.trimStart()==='@'+m[1]&&'navigator'.startsWith(m[1].toLowerCase())){
    const option={name:'Navigator',local:true};
    if(m[1])items.unshift(option);
    else items.push(option);
  }
  v.mention=items.length?{items,index:0,start:upto.length-m[1].length-1}:null;chatMentionDraw(panel);
}
function chatMentionDraw(panel){
  const v=panel._chat,box=v.mentionBox;if(!box)return;
  if(!v.mention){box.hidden=true;box.replaceChildren();v.input.removeAttribute('aria-activedescendant');return;}
  const rows=v.mention.items.map((p,k)=>{
    const b=chatBtn('chat-mention-opt'+(k===v.mention.index?' on':''),'',null,()=>chatMentionPick(panel,p));b.setAttribute('role','option');b.setAttribute('aria-selected',k===v.mention.index?'true':'false');b.id='chat-mention-'+k;
    b.onmousedown=e=>e.preventDefault();
    if(p.local){
      b.append(chatEl('b','','@Navigator'),chatEl('span','chat-muted',lang==='el'?'Μόνο εσύ':'Only you'));
      return b;
    }
    b.append(chatAvatar(p.author,true),chatEl('b','',p.name),chatEl('span','chat-muted','#'+p.tag));return b;
  });
  box.replaceChildren(...rows);box.hidden=false;v.input.setAttribute('aria-activedescendant','chat-mention-'+v.mention.index);
}
function chatMentionPick(panel,p){
  const v=panel._chat,i=v.input,at=v.mention?.start??0,caret=i.selectionStart??i.value.length;
  const text=p.local?'@Navigator ':'@'+p.name+'#'+p.tag+' ';
  i.value=i.value.slice(0,at)+text+i.value.slice(caret);i.selectionStart=i.selectionEnd=at+text.length;
  v.mention=null;chatMentionDraw(panel);chatGrow(i);if(chat.current&&!chat.edit)chat.drafts.set(chat.current,i.value);chatCounter(panel);i.focus();
}
function chatJump(id){for(const p of chatPanels){const e=p.querySelector('[data-msg="'+CSS.escape(id)+'"]');if(e){e.scrollIntoView({block:'center'});e.classList.remove('flash');void e.offsetWidth;e.classList.add('flash');chat.flash={id,until:Date.now()+1600};/* D361: a redraw right after (the read mark of a chat opened cold) keeps the flash */return;}}}
// ---------------------------------------------------------------- D358 (plan C step 1): the members' panel
// Who wrote in the channel on the screen, by role (the moderators first: D347) and by the number of messages; from `/api/chat/members`, a read of the
// fold. It is not a list of who is online: no event of this chat says that.
function chatMentionInsert(handle){
  for(const p of chatPanels){
    const i=p._chat?.input;
    if(i&&p.isConnected){const v=i.value;i.value=(v&&!/\s$/.test(v)?v+' ':v)+handle+' ';chatGrow(i);i.dispatchEvent(new Event('input',{bubbles:true}));i.focus();i.setSelectionRange(i.value.length,i.value.length);return true;}
  }
  return false;
}
async function chatMembersDialog(){
  const ch=chat.current||null;let list=[];
  try{list=(await api('/api/chat/members',{ch})).members;}catch{chatFail({});}
  chatDialog(cw('members'),(body,d)=>{
    const c=ch?chatChannel(ch):null;
    body.append(chatEl('p','chat-muted',c?cw('membersIn',{n:chatChannelName(c)}):cw('membersAll')));
    if(!list.length)body.append(chatEl('p','chat-muted',cw('membersNone')));
    for(const [role,heading] of [['mod','modsHead'],['member','othersHead']]){
      const rows=list.filter(m=>(m.mod?'mod':'member')===role);if(!rows.length)continue;
      const group=chatEl('section','chat-members-group');group.dataset.membersGroup=role;group.append(chatEl('h3','chat-members-head',cw(heading,{n:rows.length})));
      for(const m of rows){
        const row=chatEl('div','chat-member-row');row.dataset.member=m.author;
        const av=chatEl('span','chat-avatar small',chatInitials(m.name));av.style.setProperty('--c',m.color);av.setAttribute('aria-hidden','true');
        const who=chatEl('div','chat-member-who');who.append(chatEl('b','',m.name),chatEl('span','chat-muted','#'+m.tag));
        if(m.mod){const mt=chatEl('span','chat-mod',cw('modTag'));mt.title=cw('modTitle');who.append(mt);}
        if(m.me)who.append(chatEl('span','chat-muted',cw('youTag')));
        const n=chatEl('span','chat-muted chat-member-count',m.count===1?cw('nMsg1'):cw('nMsgN',{n:m.count}));
        row.append(av,who,n);
        if(!m.me){const at=chatBtn('chat-quiet',cw('mention'),cw('mentionTitle',{n:'@'+m.name+'#'+m.tag}),()=>{d.close();chatMentionInsert('@'+m.name+'#'+m.tag);});at.dataset.chatMention=m.author;row.append(at);}
        group.append(row);
      }
      body.append(group);
    }
    body.append(chatEl('p','chat-muted',cw('membersNote')));
  });
}
// ---------------------------------------------------------------- D356 (plan C step 1): the search in the chat
// The backend (`/api/chat/search`, a read of the fold in memory: no event, nothing leaves the computer) does the matching: every word in the
// text or in the author's name, accents and case ignored. This copy of the folding only finds where to put the highlight.
function chatFold(s){return String(s).normalize('NFD').replace(/\p{M}/gu,'').toLowerCase().replace(/ς/g,'σ');}
function chatSearchTerms(q){const out=[];for(const w of chatFold(q).split(/\s+/))if(w&&!out.includes(w))out.push(w);return out.slice(0,8);}
// [from,to) ranges of `text` (UTF-16 offsets of the original letters) that hold a term, merged
function chatMarkRanges(text,terms){
  const s=String(text),start=[],stop=[];let folded='';
  for(let i=0;i<s.length;){const ch=String.fromCodePoint(s.codePointAt(i)),f=chatFold(ch);for(let k=0;k<f.length;k++){start.push(i);stop.push(i+ch.length);}folded+=f;i+=ch.length;}
  const found=[];
  for(const w of terms){if(!w)continue;for(let at=folded.indexOf(w);at!==-1;at=folded.indexOf(w,at+w.length))found.push([start[at],stop[at+w.length-1]]);}
  found.sort((a,b)=>a[0]-b[0]||b[1]-a[1]);
  const out=[];for(const r of found){const l=out[out.length-1];if(l&&r[0]<=l[1])l[1]=Math.max(l[1],r[1]);else out.push([r[0],r[1]]);}
  return out;
}
// A message's words around its first hit (at most `max` letters), as plain text
function chatSnippet(text,terms,max=180){
  // not `chatExcerpt`: it drops «#», and a search for «#6891» or a handle must still find where the words are
  const s=String(text||'').replace(/```[\s\S]*?```/g,' ⌨ ').replace(/[*~`]+/g,'').replace(/\s+/g,' ').trim(),first=chatMarkRanges(s,terms)[0];
  if(s.length<=max||!first)return s.length<=max?s:s.slice(0,max-1)+'…';
  const from=Math.max(0,Math.min(first[0]-40,s.length-max)),cut=s.slice(from,from+max);
  return (from>0?'…':'')+cut+(from+max<s.length?'…':'');
}
function chatMarked(el,text,terms){
  let at=0;
  for(const [a,b] of chatMarkRanges(text,terms)){if(a>at)el.append(text.slice(at,a));el.append(chatEl('mark','',text.slice(a,b)));at=b;}
  if(at<text.length)el.append(text.slice(at));
  return el;
}
async function chatSearchRun(q,ch,limit){
  try{return await api('/api/chat/search',{q:String(q).slice(0,100),ch:ch||null,limit});}catch{return {messages:[],more:false};}
}
// To a message, however old: its channel, then older pages until it is in the page (at most 60 of 60 messages), then the flash
async function chatGoto(ch,id){
  if(typeof workspaceOpen==='function')workspaceOpen('chat');
  if(!chat.state)await chatLoad();
  if(!chat.state||!chatChannel(ch))return false;
  await chatSelect(ch);
  let entry=chat.messages.get(ch);
  for(let i=0;i<60&&entry&&entry.more&&!entry.items.some(m=>m.id===id);i++)entry=await chatLoadMessages(ch,true);
  if(!entry||!entry.items.some(m=>m.id===id))return false;
  chatDrawAll();
  requestAnimationFrame(()=>chatJump(id));
  return true;
}
function chatSearchRow(m,terms,go){
  const row=chatEl('div','chat-pin-row chat-hit');row.dataset.hit=m.id;
  const c=chatChannel(m.ch),who=chatEl('div','chat-pin-who');
  who.append(chatAvatar(m.author,true),chatEl('b','',chatProfile(m.author).name),chatEl('time','',chatDayLabel(m.at)+' '+chatClock(m.at)),chatEl('span','chat-muted',cw('inChannel',{n:c?chatChannelName(c):m.ch})));
  const open=chatBtn('chat-quiet',cw('open'),null,()=>go(m));open.dataset.chatHitOpen=m.id;
  row.append(who,chatMarked(chatEl('p','chat-pin-text'),chatSnippet(m.text,terms),terms),open);
  return row;
}
function chatSearchDialog(){
  chatDialog(cw('search'),(body,d)=>{
    const input=chatEl('input','chat-input-line chat-search-input');input.type='search';input.maxLength=100;input.placeholder=cw('searchPlaceholder');input.setAttribute('aria-label',cw('search'));input.dataset.chatSearch='query';
    const here=chatEl('input');here.type='checkbox';here.dataset.chatSearch='here';
    const scope=chatEl('label','chat-search-scope');scope.append(here,chatEl('span','',cw('searchHere')));
    const out=chatEl('div','chat-search-results');out.setAttribute('aria-live','polite');out.dataset.chatSearch='results';
    let timer=0,seq=0;
    const run=async()=>{
      const n=++seq,q=input.value.trim(),terms=chatSearchTerms(q);
      if(!terms.length){out.replaceChildren(chatEl('p','chat-muted',cw('searchHint')));return;}
      const r=await chatSearchRun(q,here.checked?chat.current:null,50);
      if(n!==seq||!d.isConnected)return;
      out.replaceChildren();
      if(!r.messages.length)out.append(chatEl('p','chat-muted',cw('searchNone')));
      for(const m of r.messages)out.append(chatSearchRow(m,terms,x=>{d.close();chatGoto(x.ch,x.id);}));
      if(r.more)out.append(chatEl('p','chat-muted',cw('searchMore',{n:r.messages.length})));
    };
    input.addEventListener('input',()=>{clearTimeout(timer);timer=setTimeout(run,160);});
    input.addEventListener('keydown',e=>{if(e.key==='Enter'){e.preventDefault();clearTimeout(timer);run();}else if(e.key==='Escape'){e.preventDefault();d.close();}});  // a search field keeps the first Escape to clear itself: here it closes
    here.addEventListener('change',run);
    body.append(input,scope,out);run();
    requestAnimationFrame(()=>input.focus());
  });
}
function chatStartEdit(m){chat.edit=m.id;chat.reply=null;for(const p of chatPanels){const i=p._chat?.input;if(i){i.value=m.text;chatGrow(i);}}chatDrawAll();chatFocusComposer();}
function chatGrow(t){t.style.height='auto';t.style.height=Math.min(t.scrollHeight,320)+'px';}
function chatBuildCompose(panel){
  const v=panel._chat,bar=chatEl('div','chat-replybar'),box=chatEl('div','chat-box'),hint=chatEl('div','chat-hint');
  const input=chatEl('textarea','chat-input');input.rows=1;input.maxLength=8000;
  input.oninput=()=>{chatGrow(input);if(chat.current&&!chat.edit)chat.drafts.set(chat.current,input.value);chatCounter(panel);chatMentionUpdate(panel);};
  input.onkeydown=async e=>{
    if(v.mention&&!e.isComposing){  // D347: the list of people after an @
      if(e.key==='ArrowDown'||e.key==='ArrowUp'){e.preventDefault();const n=v.mention.items.length;v.mention.index=(v.mention.index+(e.key==='ArrowDown'?1:n-1))%n;chatMentionDraw(panel);return;}
      if(e.key==='Enter'||e.key==='Tab'){e.preventDefault();chatMentionPick(panel,v.mention.items[v.mention.index]);return;}
      if(e.key==='Escape'){e.preventDefault();v.mention=null;chatMentionDraw(panel);return;}
    }
    if(e.key==='Enter'&&!e.shiftKey&&!e.isComposing){e.preventDefault();const text=input.value;if(await chatSend(text)){for(const p of chatPanels){if(p._chat?.input){p._chat.input.value='';chatGrow(p._chat.input);}}chatCounter(panel);}}
    else if(e.key==='Escape'&&(chat.reply||chat.edit)){e.preventDefault();chatCancelCompose();}
    else if(e.key==='ArrowUp'&&!input.value&&!chat.edit){const items=chat.messages.get(chat.current)?.items||[];const last=[...items].reverse().find(m=>m.author===chat.state?.me.author);if(last){e.preventDefault();chatStartEdit(last);}}
  };
  const send=chatSym(chatBtn('chat-send','➤',cw('send'),async()=>{if(await chatSend(input.value)){input.value='';chatGrow(input);chatCounter(panel);}input.focus();}),'send');
  box.append(input,send);
  const ment=chatEl('div','chat-mentions');ment.hidden=true;ment.setAttribute('role','listbox');ment.setAttribute('aria-label',cw('mentionPeople'));
  v.compose.append(bar,ment,box,hint);v.mentionBox=ment;
  input.addEventListener('blur',()=>{if(v.mention){v.mention=null;chatMentionDraw(panel);}});
  v.input=input;v.bar=bar;v.hint=hint;v.send=send;
}
function chatCancelCompose(){chat.reply=null;if(chat.edit){chat.edit=null;for(const p of chatPanels){const i=p._chat?.input;if(i){i.value=chat.drafts.get(chat.current)||'';chatGrow(i);}}}chatDrawAll();chatFocusComposer();}
function chatCounter(panel){
  const v=panel._chat;if(!v)return;
  const n=[...v.input.value].length,max=chat.state?.limits?.text??4000;
  v.hint.dataset.over=n>max?'1':'0';
  const local=chatPrivateQuery(v.input.value)!==null;
  const hint=lang==='el'?'Ιδιωτική ερώτηση στον Navigator':'Ask Navigator privately';
  v.hint.textContent=local?hint:n>max*.85?cw('hint')+' · '+n+'/'+max:cw('hint')+' · @Navigator';
  v.send.title=local?hint:cw('send');v.send.setAttribute('aria-label',v.send.title);
}
function chatDrawCompose(panel){
  const v=panel._chat,c=chatChannel(chat.current);
  v.input.placeholder=cw('message',{n:chatChannelName(c)});v.input.setAttribute('aria-label',v.input.placeholder);v.send.title=cw('send');v.send.setAttribute('aria-label',cw('send'));
  if(v.input.dataset.channel!==chat.current&&!chat.edit){v.input.value=chat.drafts.get(chat.current)||'';v.input.dataset.channel=chat.current||'';chatGrow(v.input);}
  v.input.disabled=!chat.state;
  const parts=[];
  if(chat.reply||chat.edit){
    let label=cw('editing');
    if(chat.reply){const m=chat.messages.get(chat.current)?.items.find(x=>x.id===chat.reply);label=cw('replyTo',{n:m?chatProfile(m.author).name:'…'});}
    const x=chatBtn('chat-icon-btn visible','✕',cw('cancel'),chatCancelCompose);
    parts.push(chatEl('span','',label),x);
  }
  v.bar.replaceChildren(...parts);v.bar.hidden=!parts.length;
  chatCounter(panel);
}

// ---------------------------------------------------------------- dialogs
function chatDialog(title,build){
  const doc=[...chatPanels].find(p=>p.isConnected)?.ownerDocument||document;
  const d=doc.createElement('dialog');d.className='chat-dialog';d.setAttribute('aria-label',title);
  const head=chatEl('div','chat-dialog-head');head.append(chatEl('h2','',title),chatBtn('chat-icon-btn visible','✕',cw('close'),()=>d.close()));
  const body=chatEl('div','chat-dialog-body');d.append(head,body);
  d.addEventListener('close',()=>d.remove());
  doc.body.append(d);build(body,d);d.showModal();
  return d;
}
function chatField(label,input,note){const l=chatEl('label','chat-field');l.append(chatEl('span','chat-field-label',label),input);if(note)l.append(note);return l;}
function chatCategoryOptions(selected){const sel=chatEl('select','chat-select');for(const c of chat.state.categories){const o=chatEl('option','',chatCategoryName(c));o.value=c.id;sel.append(o);}sel.value=selected&&chat.state.categories.some(c=>c.id===selected)?selected:'cat:general';return sel;}
function chatDialogActions(...buttons){const a=chatEl('div','chat-dialog-actions');a.append(...buttons);return a;}
function chatChannelDialog(c,cat){
  const s=chat.state;if(!s)return;
  const editing=!!c;
  if(editing&&!(c.kind==='text'&&chatMine(c)))return;  // D211: only its creator changes a channel
  chatDialog(editing?cw('channelSettings'):cw('createChannel'),(body,d)=>{
    const form=chatEl('form','chat-form');form.noValidate=true;
    const name=chatEl('input','chat-input-line');name.maxLength=60;name.value=editing?chatChannelName(c):'';name.autocomplete='off';name.dataset.chatField='name';
    const wrap=chatEl('div','chat-hash-input');wrap.append(chatEl('span','chat-hash','#'),name);
    const preview=chatEl('small','chat-field-note');
    const upd=()=>{const slug=chatSlug(name.value);preview.textContent=cw('slugHint',{n:slug||'…'});};upd();name.oninput=upd;
    const topic=chatEl('textarea','chat-input-line');topic.rows=2;topic.maxLength=s.limits.topic;topic.placeholder=cw('topicPh');topic.value=c?.topic||'';topic.dataset.chatField='topic';
    const sel=chatCategoryOptions(c?.cat||cat);sel.dataset.chatField='category';
    form.append(chatField(cw('name'),wrap,preview),chatField(cw('category'),sel));
    form.append(chatField(cw('topic'),topic));
    const status=chatEl('p','chat-form-status');status.setAttribute('role','status');
    const submit=chatBtn('chat-primary',editing?cw('save'):cw('create'));submit.type='submit';
    const actions=chatDialogActions(chatBtn('chat-quiet',cw('cancel'),null,()=>d.close()),submit);
    form.append(status,actions);
    if(!editing&&!chatRoom(s,'channel')){status.textContent=cw('limitChannels',{n:s.limits.channels_per_author});submit.disabled=true;}
    if(editing){
      const zone=chatEl('div','chat-danger-zone');
      const del=chatBtn('chat-danger-ink',cw('deleteChannel'),null,()=>{zone.replaceChildren(chatEl('p','',cw('deleteChannelAsk',{n:chatChannelName(c)})),chatBtn('chat-danger',cw('confirmDelete'),null,async()=>{d.close();await chatStructureOp('channel.delete',{ch:c.id});}),chatBtn('chat-quiet',cw('cancel'),null,()=>d.close()));});
      del.dataset.chatDelete='1';zone.append(del);form.append(zone);
    }
    form.onsubmit=async e=>{
      e.preventDefault();
      const t=topic.value.trim()?topic.value.trim():null;
      const slug=chatSlug(name.value);if(!slug){status.textContent=cw('slugHint',{n:'…'});name.focus();return;}
      if(!editing){const r=await chatStructureOp('channel.create',{cat:sel.value,name:slug,topic:t});if(r){d.close();chatSelect(r.id);}else status.textContent=cw(chat.notice||'error');return;}
      if(slug!==chatChannelName(c))await chatStructureOp('channel.rename',{ch:c.id,name:slug});
      if((t||null)!==(c.topic||null))await chatStructureOp('channel.topic',{ch:c.id,topic:t});
      if(sel.value!==c.cat)await chatMoveChannel(c.id,sel.value,null);
      d.close();
    };
    body.append(form);name.focus();
  });
}
function chatCategoryDialog(cat){
  const s=chat.state;if(!s)return;
  if(cat&&!(cat.kind==='user'&&chatMine(cat)))return;  // D211: only its creator changes a category
  chatDialog(cat?cw('categorySettings'):cw('createCategory'),(body,d)=>{
    const form=chatEl('form','chat-form');form.noValidate=true;
    const name=chatEl('input','chat-input-line');name.maxLength=s.limits.category_name;name.value=cat?chatCategoryName(cat):'';name.dataset.chatField='category-name';
    form.append(chatField(cw('categoryName'),name));
    const status=chatEl('p','chat-form-status');status.setAttribute('role','status');
    const submit=chatBtn('chat-primary',cat?cw('save'):cw('create'));submit.type='submit';
    form.append(status,chatDialogActions(chatBtn('chat-quiet',cw('cancel'),null,()=>d.close()),submit));
    if(!cat&&!chatRoom(s,'category')){status.textContent=cw('limitCategories',{n:s.limits.categories_per_author});submit.disabled=true;}
    if(cat){
      const zone=chatEl('div','chat-danger-zone');
      const del=chatBtn('chat-danger-ink',cw('deleteCategory'),null,()=>{zone.replaceChildren(chatEl('p','',cw('deleteCategoryAsk',{n:chatCategoryName(cat),g:cw('cat_general')})),chatBtn('chat-danger',cw('confirmDelete'),null,async()=>{d.close();await chatStructureOp('category.delete',{cat:cat.id});}),chatBtn('chat-quiet',cw('cancel'),null,()=>d.close()));});
      zone.append(del);form.append(zone);
    }
    form.onsubmit=async e=>{
      e.preventDefault();const v=name.value.trim().replace(/\s+/g,' ');
      if(!v){name.focus();return;}
      if(!cat){const r=await chatStructureOp('category.create',{name:v});if(r)d.close();else status.textContent=cw(chat.notice||'error');return;}
      if(v!==chatCategoryName(cat))await chatStructureOp('category.rename',{cat:cat.id,name:v});
      d.close();
    };
    body.append(form);name.focus();
  });
}
function chatBrowseDialog(){
  if(!chat.state)return;
  chatDialog(cw('browse'),(body,d)=>{
    d.classList.add('wide');
    body.append(chatEl('p','chat-field-note',cw('browseText')));
    const q=chatEl('input','chat-input-line');q.type='search';q.placeholder=cw('search');q.setAttribute('aria-label',cw('search'));q.dataset.chatField='browse-search';
    const list=chatEl('div','chat-browse');
    const fav=new Set(chatFavourites());
    const draw=()=>{
      const followed=chatFollowed(),words=(typeof norm==='function'?norm(q.value):q.value.toLowerCase()).split(/\s+/).filter(Boolean);
      const bySem=new Map();
      for(const c of chatCourses()){
        const hay=typeof norm==='function'?norm(c.title+' '+(c.codes||[]).join(' ')):c.title.toLowerCase();
        if(words.length&&!words.every(w=>hay.includes(w)))continue;
        const n=c.semesters?.length?Math.min(...c.semesters):0;if(!bySem.has(n))bySem.set(n,[]);bySem.get(n).push(c);
      }
      const parts=[];
      for(const n of [...bySem.keys()].sort((a,b)=>(a||99)-(b||99))){
        parts.push(chatEl('h3','chat-browse-sem',n?cw('semester',{n}):cw('otherCourses')));
        for(const c of bySem.get(n).sort((a,b)=>a.title.localeCompare(b.title,'el'))){
          const row=chatEl('div','chat-browse-row');const on=followed.has(c.id);
          const info=chatEl('div','chat-browse-info');info.append(chatEl('span','chat-browse-slug','§ '+chatSlug(c.title)),chatEl('span','chat-browse-title',c.title+(fav.has(c.id)?' · ★ '+cw('favourite'):'')));
          const b=chatBtn(on?'chat-follow on':'chat-follow',on?'✓ '+cw('following'):cw('follow'));b.setAttribute('aria-pressed',on?'true':'false');b.dataset.chatFollow=c.id;
          b.onclick=async()=>{
            const p=chat.state.prefs,f=new Set(p.follow),u=new Set(p.unfollow);
            if(on){f.delete(c.id);if(fav.has(c.id))u.add(c.id);}else{u.delete(c.id);if(!fav.has(c.id))f.add(c.id);}
            if(await chatPrefs({follow:[...f],unfollow:[...u]})){draw();chatDrawAll();list.querySelector('[data-chat-follow="'+CSS.escape(c.id)+'"]')?.focus();}
          };
          const go=chatBtn('chat-quiet','→',null,async()=>{d.close();await chatOpen(c.id);});go.title=cw('message',{n:chatSlug(c.title)});go.setAttribute('aria-label',go.title);
          row.append(info,b,go);parts.push(row);
        }
      }
      if(!parts.length)parts.push(chatEl('p','chat-field-note',cw('noMatch')));
      list.replaceChildren(...parts);
    };
    q.oninput=draw;draw();
    body.append(q,list);q.focus();
  });
}
function chatProfileDialog(){
  const s=chat.state;if(!s)return;
  chatDialog(cw('profile'),(body,d)=>{
    const form=chatEl('form','chat-form');form.noValidate=true;
    let color=s.me.color;
    const preview=chatEl('div','chat-profile-preview');
    const name=chatEl('input','chat-input-line');name.maxLength=s.limits.profile_name;name.value=s.me.name;name.dataset.chatField='pseudonym';
    const upd=()=>{const av=chatEl('span','chat-avatar',chatInitials(name.value||'?'));av.style.setProperty('--c',color);const n=chatEl('span','chat-author',name.value||'…');n.style.setProperty('--c',color);preview.replaceChildren(av,n,chatEl('span','chat-tag','#'+s.me.tag));};
    name.oninput=upd;
    const swatches=chatEl('div','chat-swatches');swatches.setAttribute('role','radiogroup');swatches.setAttribute('aria-label',cw('colour'));
    for(const c of s.colors){const b=chatBtn('chat-swatch','',c,()=>{color=c;for(const x of swatches.children)x.setAttribute('aria-checked',x.dataset.color===color?'true':'false');upd();});b.setAttribute('role','radio');b.dataset.color=c;b.style.setProperty('--c',c);b.setAttribute('aria-checked',c===color?'true':'false');swatches.append(b);}
    upd();
    const key=chatEl('div','chat-key');key.append(chatEl('code','chat-key-code',s.me.fingerprint||''),chatEl('span','chat-field-note',cw('fingerprintNote')));
    const blocked=chatEl('div','chat-blocked');blocked.dataset.chatBlocked='1';
    const drawBlocked=()=>{const list=chat.state?.prefs?.blocked||[];if(!list.length){blocked.replaceChildren(chatEl('span','chat-field-note',cw('noneBlocked')));return;}
      blocked.replaceChildren(...list.map(a=>{const row=chatEl('div','chat-blocked-row'),pr=chatProfile(a);row.append(chatEl('span','chat-author',pr.name+' #'+(pr.tag||'')));
        const un=chatBtn('chat-quiet',cw('unblock'),null,async()=>{if(await chatPrefs({blocked:(chat.state.prefs.blocked||[]).filter(x=>x!==a)})){await chatLoad();drawBlocked();}});row.append(un);return row;}));};
    drawBlocked();
    form.append(preview,chatField(cw('pseudonym'),name),chatField(cw('colour'),swatches),chatEl('p','chat-field-note',cw('profileText')),chatField(cw('fingerprint'),key),chatField(cw('blocked'),blocked));
    const status=chatEl('p','chat-form-status');status.setAttribute('role','status');
    const submit=chatBtn('chat-primary',cw('save'));submit.type='submit';
    form.append(status,chatDialogActions(chatBtn('chat-quiet',cw('cancel'),null,()=>d.close()),submit));
    form.onsubmit=async e=>{
      e.preventDefault();const v=name.value.trim().replace(/\s+/g,' ');if(!v){name.focus();return;}
      if(v!==s.me.name||color!==s.me.color||!s.me.logged){const r=await chatOp('profile.set',{name:v,color});if(!r){status.textContent=cw(chat.notice||'error');return;}}
      d.close();chatDrawAll();
    };
    body.append(form);name.focus();name.select();
  });
}
// D202: the local-network connection (asked once with what it means), its state, and Block.
function chatLanDialog(){
  const s=chat.state;if(!s)return;const t=s.transport||{};
  chatDialog(cw('lanTitle'),(body,d)=>{
    const status=chatEl('p','chat-form-status');status.setAttribute('role','status');
    if(!t.on){
      const go=chatBtn('chat-primary',cw('lanYes'),null,async()=>{go.disabled=true;if(await chatPrefs({lan:true})){d.close();await chatLoadAfter();}else{go.disabled=false;status.textContent=cw(chat.notice||'error');}});go.dataset.chatLanYes='1';
      body.append(chatEl('p','chat-lan-ask',cw('lanAsk')),status,chatDialogActions(chatBtn('chat-quiet',cw('cancel'),null,()=>d.close()),go));go.focus();
    }else{
      const lines=[cw('lanPeers',{n:t.peers}),t.synced_at?cw('lanSynced',{t:chatDayLabel(t.synced_at)+' '+chatClock(t.synced_at)}):cw('lanNever'),cw('lanReceived',{n:t.received})];
      for(const l of lines)body.append(chatEl('p','chat-lan-line',l));
      if(t.error)body.append(chatEl('p','chat-field-note',cw('lanError')));
      const off=chatBtn('chat-danger',cw('lanOff'),null,async()=>{if(await chatPrefs({lan:false})){d.close();await chatLoadAfter();}else status.textContent=cw(chat.notice||'error');});off.dataset.chatLanOff='1';
      body.append(status,chatDialogActions(chatBtn('chat-quiet',cw('cancel'),null,()=>d.close()),off));off.focus();
    }
  });
}
function chatRelayDialog(){
  const s=chat.state;if(!s?.relay?.available)return;const r=s.relay;
  chatDialog(cw('relayTitle'),(body,d)=>{
    const status=chatEl('p','chat-form-status');status.setAttribute('role','status');
    if(!r.on){
      let host='';try{host=r.host||'';}catch{}
      const go=chatBtn('chat-primary',cw('lanYes'),null,async()=>{go.disabled=true;if(await chatPrefs({relay:true})){d.close();await chatLoad();}else{go.disabled=false;status.textContent=cw(chat.notice||'error');}});go.dataset.chatRelayYes='1';
      body.append(chatEl('p','chat-lan-ask',cw('relayAsk',{host:host||'DesMou relay'})),status,chatDialogActions(chatBtn('chat-quiet',cw('cancel'),null,()=>d.close()),go));go.focus();
    }else{
      const lines=[r.synced_at?cw('lanSynced',{t:chatDayLabel(r.synced_at)+' '+chatClock(r.synced_at)}):cw('lanNever'),cw('lanReceived',{n:r.received}),cw('relaySent',{n:r.sent})];
      for(const l of lines)body.append(chatEl('p','chat-lan-line',l));
      if(r.error)body.append(chatEl('p','chat-field-note',cw('relayErr_'+r.error)));
      const off=chatBtn('chat-danger',cw('lanOff'),null,async()=>{if(await chatPrefs({relay:false})){d.close();await chatLoad();}else status.textContent=cw(chat.notice||'error');});off.dataset.chatRelayOff='1';
      body.append(status,chatDialogActions(chatBtn('chat-quiet',cw('cancel'),null,()=>d.close()),off));off.focus();
    }
  });
}
function chatBlockDialog(author){
  const p=chatProfile(author);
  chatDialog(cw('block'),(body,d)=>{
    const yes=chatBtn('chat-danger',cw('block'),null,async()=>{const list=[...(chat.state?.prefs?.blocked||[]),author];if(await chatPrefs({blocked:[...new Set(list)]})){d.close();chat.messages.clear();await chatLoad();}});yes.dataset.chatBlockYes='1';
    body.append(chatEl('p','',cw('blockAsk',{name:p.name+' #'+(p.tag||'')})),chatDialogActions(chatBtn('chat-quiet',cw('cancel'),null,()=>d.close()),yes));yes.focus();
  });
}
// While the connection is on, the open chat looks for what peers brought every 3 s (one small
// local request; the messages are read again only when the log changed).
let chatPollTimer=null;
function chatPollSchedule(){
  const on=!!(chat.state?.transport?.on||chat.state?.relay?.on);
  if(on&&!chatPollTimer)chatPollTimer=setInterval(chatPoll,3000);
  if(!on&&chatPollTimer){clearInterval(chatPollTimer);chatPollTimer=null;}
}
async function chatPoll(){
  if(chat.loading||![...chatPanels].some(p=>p.isConnected))return;
  try{
    const before=chat.state;const s=await api('/api/chat/state',{});
    const changed=!before||s.events!==before.events||s.seq!==before.seq;
    const bt=before?.transport||{},st=s.transport||{};
    const br=before?.relay||{},sr=s.relay||{};
    const net=bt.on!==st.on||bt.peers!==st.peers||bt.error!==st.error||br.on!==sr.on||br.error!==sr.error;
    chat.state=s;
    if(changed&&chat.current){await chatLoadMessages(chat.current);chatDrawAll();chatMarkRead();}
    else if(net)chatDrawAll();  // nothing new: no redraw under the person's typing
    chatPollSchedule();
  }catch{}
}
// D340: a course page asks for the threads without opening the chat; nothing is made by looking (desmou/api/chat.py `threads`).
async function chatThreadsLoad(force=false){
  if(chat.state||(!force&&Date.now()-chat.lightAt<5000))return;
  chat.lightAt=Date.now();
  try{chat.light=await api('/api/chat/threads',{});}catch{return;}
  chatThreadsChanged();
}
// What shows the threads (the grid's chips, the cards, the map) is drawn again only when a thread's count or unread count changed.
function chatThreadsChanged(){
  const sig=JSON.stringify(chatThreadsList().map(t=>[t.id,t.count,t.unread]));
  if(sig===chat.sig)return;
  chat.sig=sig;
  if(typeof shellThreadsDraw==='function')shellThreadsDraw();
  if(typeof connDrawAll==='function')connDrawAll();
  if(typeof threadsBoxesDraw==='function')threadsBoxesDraw(); // D426
}
// From a course page, a card or the map: the thread of an exam session in the chat, in the area beside the course's page (the page does not
// move); the course is followed from then on, as when its channel is opened.
async function chatOpenThread(courseId,year,period){
  const ch=chatThreadChannel(courseId,year,period);if(!ch)return false;
  const inChild=typeof childNonce!=='undefined'&&!!childNonce;
  const page=!inChild&&typeof dockTabs==='function'?dockTabs().find(t=>t.kind==='course'&&t.course===courseId&&t.visible!==false&&!t.detached):null;
  const area=page?dockGroupOf(page.id)?.id:null;
  if(typeof workspaceOpen==='function')workspaceOpen('chat');
  if(area==='left'||area==='right'){const tab=dockTabs().find(t=>t.kind==='chat'&&t.visible!==false);if(tab&&dockGroupOf(tab.id)?.id===area)dockMove(tab.id,area==='left'?'right':'left');}
  if(!chat.state)await chatLoad();
  if(!chat.state)return false;
  if(!chatFollowed().has(courseId)){const p=chat.state.prefs;await chatPrefs({follow:[...new Set([...p.follow,courseId])],unfollow:p.unfollow.filter(c=>c!==courseId)});}
  await chatSelect(ch);
  return chat.current===ch;
}
// The thread's «back»: the course page at its exams, with the focus on the thread's chip (the cell the person came from).
function chatThreadBack(c){
  if(typeof shellOpenCourse==='function')shellOpenCourse(c.course.id,'exams');else workspaceOpen('course',c.course.id);
  let tries=20;const find=()=>{const e=[...document.querySelectorAll('[data-thread]')].find(x=>x.dataset.thread===c.id&&x.isConnected);if(e)e.focus();else if(--tries>0)requestAnimationFrame(find);};
  requestAnimationFrame(find);
}
// The course page's button (app.js coursePanel): the course's channel, followed from then on.
function chatCourseButton(c){const b=button(lang==='el'?'Chat μαθήματος':'Course chat',()=>chatOpen(c.id));b.className='course-chat';return b;}
// ---------------------------------------------------------------- D357 (plan C step 1): local desktop notices
// A notice for a reply to the person's message or for their @name#tag, from this computer's own copy of the chat (`/api/chat/notices`, a read of
// the log: no event, nothing is sent anywhere). Off until the person switches it on in Settings (the window then asks once for permission); kept
// for this window's profile; the main window only. The first question only learns where the log is, so nothing old is ever a notice.
const CHAT_NOTIFY_KEY='desmou.chat.notify';
let chatNotifyTimer=null;
function chatNotifySupported(){return typeof Notification==='function';}
function chatNotifyOn(){let v=null;try{v=localStorage.getItem(CHAT_NOTIFY_KEY);}catch{}return v==='1'&&chatNotifySupported()&&Notification.permission==='granted';}
function chatNotifySet(on){try{localStorage.setItem(CHAT_NOTIFY_KEY,on?'1':'0');}catch{}chat.notifyAfter=null;chatNotifySchedule();}
function chatNotifySchedule(){
  if(typeof childNonce!=='undefined'&&childNonce)return;
  if(chatNotifyOn()&&!chatNotifyTimer)chatNotifyTimer=setInterval(chatNotifyTick,4000);
  if(!chatNotifyOn()&&chatNotifyTimer){clearInterval(chatNotifyTimer);chatNotifyTimer=null;}
}
// Looking at the channel of the message right now: a notice would only repeat what is on the screen.
function chatNotifySeen(ch){return chat.current===ch&&(typeof document==='undefined'||document.hasFocus())&&[...chatPanels].some(p=>p.isConnected&&p.getClientRects().length>0);}
function chatNotify(n){
  const c=chatChannel(n.ch),where=c?chatChannelName(c):'';
  let note=null;
  try{note=new Notification(cw(n.kind==='reply'?'noticeReply':'noticeMention',{n:n.name}),{body:(where?where+': ':'')+chatExcerpt(n.text,140),tag:'desmou-'+n.id});}catch{return null;}
  note.onclick=()=>{try{window.focus();note.close();}catch{}chatGoto(n.ch,n.id);};
  return note;
}
async function chatNotifyTick(){
  if(!chatNotifyOn()||chat.notifying)return;
  chat.notifying=true;
  try{
    const r=await api('/api/chat/notices',{after:chat.notifyAfter??null}),first=chat.notifyAfter==null;
    chat.notifyAfter=r.seq;
    if(first||!r.notices.length)return;
    if(!chat.state)await chatLoad();  // the log exists (there is a notice), and the names of the channels come from its state
    const fresh=r.notices.filter(n=>!chatNotifySeen(n.ch));
    for(const n of fresh.slice(-3))chatNotify(n);
    if(fresh.length>3){try{new Notification('DesMou',{body:cw('noticeMore',{n:fresh.length-3}),tag:'desmou-more'});}catch{}}
  }catch{}
  finally{chat.notifying=false;}
}
// The Settings dialog's fieldset (built by settingsBoot; the switch is this window's, not part of the saved settings)
function chatNotifySetting(){
  const label=chatEl('label'),box=chatEl('input');box.type='checkbox';box.id='settings-chat-notify';label.append(box,chatEl('span',''));
  const hint=chatEl('p','settings-hint');hint.id='settings-chat-notify-hint';
  box.addEventListener('change',async()=>{
    if(!box.checked){chat.notifyDenied=false;chatNotifySet(false);chatNotifyDraw();return;}
    let p=Notification.permission;
    if(p==='default'){try{p=await Notification.requestPermission();}catch{p='denied';}}
    chat.notifyDenied=p!=='granted';chatNotifySet(p==='granted');chatNotifyDraw();
  });
  const wrap=chatEl('div');wrap.append(label,hint);
  return wrap;
}
function chatNotifyDraw(){
  const box=typeof $==='function'?$('settings-chat-notify'):null;if(!box)return;
  $('settings-chat').querySelector('legend').textContent=cw('notifyLegend');
  box.parentElement.querySelector('span').textContent=' '+cw('notifyLabel');
  const ok=chatNotifySupported();box.disabled=!ok;box.checked=ok&&chatNotifyOn();
  $('settings-chat-notify-hint').textContent=!ok?cw('notifyUnsupported'):chat.notifyDenied?cw('notifyDenied'):cw('notifyHint');
}
if(typeof document!=='undefined')setTimeout(chatNotifySchedule,0);
function chatLabels(){if(chatPanels.size)chatDrawAll();if(typeof chatNotifyDraw==='function')chatNotifyDraw();}
