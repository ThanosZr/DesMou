'use strict';
// D464: one problem, its pinned statement/solution and private notes on that exact blob.
// Reuse the safe Markdown tree: a heading inside code/math never splits a study step.
const studyWords={
    el:{recent:'Πρόσφατες μελέτες',sameProblem:'Εκδόσεις θέματος',recentEmpty:'Δεν έχεις ανοίξει ακόμη κάποια μελέτη.',
        withSource:'Άνοιγμα με πηγή',pickSource:'Επιλογή αρχείου .md',useCache:'Τοπικό αντίγραφο',
        sourceHelp:'Άνοιξε τη μελέτη μαζί με τις σημειώσεις και το πρόχειρό σου. Χρησιμοποίησε το αντίγραφο της συσκευής ή διάλεξε το αρχικό αρχείο Markdown. Το αρχείο μένει στο πρόγραμμα περιήγησης.',
        noCache:'Δεν βρέθηκε επαληθευμένο αντίγραφο. Διάλεξε το αρχικό αρχείο .md.',
        sourceMismatch:'Το αρχείο διαφέρει από αυτή την έκδοση. Έλεγξε και τις αλλαγές γραμμής ή διάλεξε άλλη έκδοση.',
        sourceSize:'Διάλεξε μη κενό αρχείο Markdown έως 1 MiB.',sourceInvalid:'Χρειάζεται έγκυρο κείμενο Markdown σε UTF-8.',
        localSource:'Τοπική μελέτη · Τα αρχεία που επιλέγεις δεν δημοσιεύονται.',
        localImages:'Εικόνες εκφώνησης',pickImages:'Επιλογή εικόνων',
        imageHelp:'Διάλεξε τα αρχικά PNG ή JPEG, ακόμη κι αν άλλαξε το όνομά τους. Ελέγχονται μόνο στον browser και εμφανίζονται μέχρι να κλείσεις τη μελέτη.',
        imageLimit:'Επίλεξε έως 60 εικόνες, έως 10 MiB η καθεμία και 25 MiB συνολικά.',
        noImages:'Δεν έχουν αποθηκευτεί αποτυπώματα για αυτές τις εικόνες. Δες την εκφώνηση από το μάθημα.',
        changedImages:'Θα δεις μόνο τις εικόνες που ταιριάζουν με την αρχική μελέτη. Για τις υπόλοιπες επίλεξε «Άνοιγμα με πηγή» στα Έγγραφα.',
        chooseImages:'Ποιες εικόνες θέλεις να μελετήσεις;',originalStudy:'Αρχική μελέτη',currentImages:'Εικόνες δημοσίευσης',
        differentSet:'Το κείμενο έμεινε ίδιο, αλλά άλλαξε ή λείπει εικόνα της εκφώνησης.',
        unknownSet:'Το κείμενο έμεινε ίδιο. Δεν μπορούμε να επιβεβαιώσουμε ότι οι εικόνες της εκφώνησης ταιριάζουν με τις αρχικές.',
        sameStatement:'Μελέτες με τις ίδιες εικόνες εκφώνησης',
        differentFiles:'Διάλεξε μελέτη με βάση την τελευταία αποθήκευση ή τον κωδικό της. Άλλες εικόνες μπορεί να διαφέρουν.',
        refreshList:'Ανανέωση λίστας',listChanged:'Η μελέτη άλλαξε. Ανανέωσε τη λίστα και επίλεξε ξανά.',
        refreshed:'Η λίστα ανανεώθηκε. Επίλεξε μελέτη.',noMatches:'Δεν βρέθηκαν άλλες μελέτες με τις ίδιες εικόνες.',
        myProgress:'Η πρόοδός μου',hideProgress:'Απόκρυψη προόδου',
        resumeMatch:'Συνέχεια',matchHelp:'Οι εικόνες της εκφώνησης ταιριάζουν. Εικόνες της λύσης που έχουν αλλάξει δεν θα εμφανιστούν.',
        matchesFailed:'Δεν ήταν δυνατός ο έλεγχος παλιότερων μελετών. Δες τις Εκδόσεις θέματος στα Έγγραφα.',
        separateWork:'Κάθε μελέτη έχει δικό της πρόχειρο, σημειώσεις, πρόοδο και σελιδοδείκτες.',
        openOriginal:'Συνέχεια στην αρχική μελέτη',startSet:'Νέα μελέτη με τις τωρινές εικόνες',resumeSet:'Συνέχεια με τις τωρινές εικόνες',
        omittedSet:'Ο κατάλογος είναι μερικός. Ορισμένες εικόνες της εκφώνησης δεν περιλαμβάνονται εδώ.',
        partialSet:'Για χωριστή μελέτη χρειάζεται πλήρης δημοσίευση με όλες τις εικόνες της εκφώνησης.',
        previewSet:'Προβολή τωρινής εκφώνησης',setChanged:'Ο κατάλογος ή η μελέτη άλλαξε. Κλείσε το παράθυρο και άνοιξε ξανά το θέμα.',
        imageSet:'Έκδοση εικόνων',previewEmpty:'Δεν υπάρχει χωριστή εκφώνηση σε αυτό το αρχείο.',
        imageChecking:'Έλεγχος εικόνων…',imageCount:(n,m)=>'Εικόνες στην εκφώνηση · '+n+' από '+m+'.',
        imageSkipped:n=>'Αρχεία που δεν ταίριαξαν ή δεν άνοιξαν · '+n+'.',
        imagePartial:'Για ορισμένες εικόνες λείπει το αρχικό αποτύπωμα.',
        savedPdf:'Επιστροφή σε PDF με σελιδοδείκτη',cachedPdf:'Έλεγχος αντιγράφων',pickPdf:'Επιλογή PDF',
        localPdfHelp:'Χρειάζεται σελιδοδείκτης αυτής της έκδοσης. Αναζήτησε το PDF στα αποθηκευμένα αντίγραφα ή διάλεξε το αρχικό αρχείο έως 10 MiB. Μόνο αν ταιριάζει θα διαβαστεί στη μνήμη του τοπικού DesMou.',
        noCachedPdf:'Δεν βρέθηκε μοναδικό αντίγραφο με σελιδοδείκτη. Διάλεξε το αρχικό PDF.',
        noPdfMark:'Αυτό το PDF δεν έχει σελιδοδείκτη στην επιλεγμένη έκδοση. Έλεγξε το αρχείο και την έκδοση.',
        pdfSize:'Διάλεξε έγκυρο PDF έως 10 MiB.',pdfStale:'Η μελέτη ή ο σελιδοδείκτης άλλαξε. Έλεγξε την έκδοση και άνοιξέ την ξανά.',
        recentHelp:'Με σειρά τελευταίας αλλαγής σε αυτή τη συσκευή. Διάλεξε τι θέλεις να διαβάσεις, ακόμη και χωρίς την πηγή.',
        recentPage:(p,n)=>'Σελίδα '+p+' · '+n+(n===1?' μελέτη':' μελέτες'),
        readDone:'Ολοκληρωμένα βήματα',hideDone:'Απόκρυψη βημάτων',pdfForward:'Μετάβαση στην επόμενη θέση',
        bring:'Χρήση στην ανοιχτή μελέτη',bringHint:'Αντιγράφει μόνο το πρόχειρο. Έλεγξε αν ταιριάζει στην ανοιχτή εκφώνηση πριν το αποθηκεύσεις.',
        confirmBring:(a,b)=>'Αντιγραφή προχείρου από '+a+' στην έκδοση '+b+'; Η αυτόματη αποθήκευση θα απενεργοποιηθεί.',
        needClean:'Αποθήκευσε πρώτα το ανοιχτό πρόχειρο και επίλυσε τυχόν σύγκρουση.',
        copiedDraft:'Το αντίγραφο δεν έχει αποθηκευτεί. Έλεγξέ το και πάτησε Αποθήκευση προχείρου.',
        identical:'Το ανοιχτό πρόχειρο έχει ήδη το ίδιο κείμενο.',
        editDraft:'Επεξεργασία προχείρου',editNote:'Επεξεργασία σημείωσης',
        localEdit:'Η αλλαγή θα αποθηκευτεί μόνο στη συσκευή σου, στη συγκεκριμένη έκδοση της πηγής.',
        needText:'Συμπλήρωσε κείμενο για αποθήκευση. Η διαγραφή γίνεται από τη μελέτη.',
        compareSaved:'Σύγκριση με το αποθηκευμένο κείμενο',replaceSaved:'Αντικατάσταση αποθηκευμένου κειμένου',
        reviewSaved:'Έλεγξε το αποθηκευμένο κείμενο πριν το αντικαταστήσεις.',
        removedField:'Το πεδίο αφαιρέθηκε. Αντίγραψε το κείμενό σου πριν κλείσεις το παράθυρο.',
        closeEdit:'Να κλείσει η επεξεργασία και να χαθούν οι αλλαγές σου;',
        pdfBack:'Επιστροφή στην προηγούμενη θέση',pdfFocus:'Στην εκφώνηση PDF',writeFocus:'Στο κείμενό μου',
        tryFirst:'Δοκίμασε πρώτα μόνος σου',autosave:'Αυτόματη αποθήκευση σε αυτή τη συνεδρία',saving:'Αποθήκευση…',
        saveFailed:'Η αυτόματη αποθήκευση σταμάτησε. Το κείμενο μένει εδώ. Δοκίμασε ξανά με το κουμπί αποθήκευσης.',
        autoHint:'Μετά από παύση στην πληκτρολόγηση αποθηκεύεται μόνο η δική σου λύση σε αυτή τη συσκευή. Για διαγραφή χρησιμοποίησε το κουμπί αποθήκευσης.',
        continueDraft:'Συνέχεια της λύσης μου',bookmark:'Αποθήκευση σελίδας',forget:'Αφαίρεση σελιδοδείκτη',
        place:(p,z)=>'Σελιδοδείκτης στη σελίδα '+p+' · '+z+'%',noPlace:'Δεν υπάρχει σελιδοδείκτης.',
        markActions:['Αποθήκευση','Μετάβαση','Ανανέωση','Αφαίρεση'],emptyNote:'Δεν υπάρχει αποθηκευμένη σημείωση σε αυτό το βήμα.',
        jumpPage:'Μετάβαση στον σελιδοδείκτη',refreshPage:'Ανανέωση σελιδοδείκτη',
        useSaved:'Χρήση αποθηκευμένου κειμένου',useEmpty:'Χρήση κενού κειμένου',
        discardField:'Να αντικατασταθεί μόνο αυτό το πεδίο με την αποθηκευμένη εκδοχή του; Οι δικές σου αλλαγές στο πεδίο θα χαθούν.',
        recoveredField:'Φορτώθηκε η αποθηκευμένη εκδοχή.',editedField:'Το κείμενό σου άλλαξε όσο περίμενες. Διατηρήθηκε. Διάβασε ξανά την αποθηκευμένη εκδοχή.',
        moved:'Ο σελιδοδείκτης άλλαξε σε άλλο παράθυρο. Έλεγξε τη νέα θέση πριν την αλλάξεις.',
        bookmarkError:'Ο σελιδοδείκτης δεν είναι διαθέσιμος.',attempt:'Δική μου λύση',attemptSave:'Αποθήκευση προχείρου',preview:'Προεπισκόπηση',attemptReview:'Ανάγνωση αποθηκευμένου προχείρου',
        attemptConflict:'Το πρόχειρο άλλαξε σε άλλο παράθυρο. Διάβασε το αποθηκευμένο κείμενο πριν το αντικαταστήσεις.',
        attemptRetry:'Αντικατάσταση με το δικό μου κείμενο',emptyAttempt:'Δεν υπάρχει αποθηκευμένο πρόχειρο.',
        hint:'Δοκίμασε τη λύση σου σε Markdown. Το πρόχειρο μένει στη συσκευή σου, μόνο για αυτή την έκδοση.',
        syntax:'Σύντομος οδηγός',examples:'Χρησιμοποίησε ## για τίτλο και **έντονα** για έμφαση. Γράψε $x^2$ μέσα στο κείμενο ή $$x^2$$ σε χωριστή γραμμή. Η αποθήκευση εδώ δεν υποβάλλει λύση στο GitHub.',
        drafts:'Τα πρόχειρά μου',draftHint:'Συνέχισε τη δική σου λύση ακόμη κι αν άλλαξε ή λείπει η πηγή. Το κείμενο μένει στη συσκευή σου, έξω από την αναζήτηση και τα αντίγραφα σημειώσεων.',
        draftChanged:'Το πρόχειρο άλλαξε ή αφαιρέθηκε. Ανανέωσε τη λίστα για να δεις τι έχει αποθηκευτεί.',
        draftBlank:'Δεν υπάρχουν αποθηκευμένα πρόχειρα σε αυτή την ομάδα μελετών.',draftLatest:'Πιο πρόσφατα',draftOlder:'Παλαιότερες μελέτες',
        draftBack:'Νεότερη ομάδα',draftRetry:'Νέα προσπάθεια',draftGroup:(i,n)=>`Ομάδα ${i} · ${n} ${n===1?'πρόχειρο':'πρόχειρα'}`,
        draftEnd:'Δεν υπάρχουν άλλα πρόχειρα.',draftContinue:'Συνέχισε στις παλαιότερες μελέτες.',
        draftNone:'Δεν έχεις αποθηκευμένα πρόχειρα.',draftReady:'Το πρόχειρο είναι ανοιχτό για ανάγνωση.',
        draftRefresh:'Ανανέωση λίστας',draftHide:'Απόκρυψη προχείρου',draftLoading:'Φόρτωση…',draftUpdated:'Τελευταία αλλαγή μελέτης',
        sourceGone:'Η συγκεκριμένη έκδοση δεν άνοιξε. Ανανέωσε τον πίνακα ή διάβασε τα αποθηκευμένα πρόχειρα στη συσκευή σου.',
        library:'Μελέτες και σημειώσεις',librarySearch:'Αναζήτηση σε όλα τα θέματα και τις εκδόσεις',libraryEmpty:'Δεν βρέθηκαν σημειώσεις ή πρόοδος σε αυτά τα αποτελέσματα.',
        libraryMore:'Επόμενα αποτελέσματα',libraryStart:'Από την αρχή',libraryRead:'Ανάγνωση σημειώσεων',libraryCopy:'Αντίγραφο στα Έγγραφα',
        libraryPrivate:'Αναζήτηση μόνο στη συσκευή σου. Το αντίγραφο περιλαμβάνει τις αποθηκευμένες σημειώσεις και την πηγή τους. Τα μη αποθηκευμένα πρόχειρα μένουν στο παράθυρο μελέτης.',
        libraryChanged:'Οι σημειώσεις άλλαξαν. Διάβασέ τες ξανά πριν δημιουργήσεις αντίγραφο.',librarySaved:'Το ιδιωτικό αντίγραφο αποθηκεύτηκε.',
        pending:'Υπάρχουν μη αποθηκευμένες αλλαγές.',findStep:'Αναζήτηση και στα βήματα',done:'Το ολοκλήρωσα',resume:'Πρώτο εκκρεμές βήμα',count:(a,b)=>a+' από '+b+' ολοκληρωμένα',
        search:'Εύρεση στις σημειώσεις μου',discard:'Να κλείσει η μελέτη και να χαθούν οι μη αποθηκευμένες αλλαγές;',
        changed:'Η πρόοδος άλλαξε σε άλλο παράθυρο. Ελέγξτε την ενημερωμένη έκδοση και δοκιμάστε ξανά.',open:'Μελέτη θέματος',statement:'Εκφώνηση',solution:'Λύση',reveal:'Εμφάνιση λύσης',hide:'Απόκρυψη λύσης',
        next:'Επόμενο βήμα',all:'Όλα τα βήματα',step:'Βήμα',close:'Κλείσιμο',source:'Πηγή και έκδοση',
        missing:'Η εκφώνηση δεν περιλαμβάνεται στο Markdown.',pdf:'Προβολή της εκφώνησης PDF εδώ',loading:'Φόρτωση εκφώνησης…',
        private:'Οι σημειώσεις μένουν στη συσκευή σου, στη συγκεκριμένη έκδοση και στο συγκεκριμένο βήμα.',
        note:'Σημείωση για αυτό το βήμα',save:'Αποθήκευση σημείωσης',saved:'Αποθηκεύτηκε σε αυτή την έκδοση.',
        conflict:'Η σημείωση άλλαξε σε άλλο παράθυρο. Το κείμενό σου διατηρήθηκε. Διάβασε πρώτα την αποθηκευμένη σημείωση.',
        latest:'Ανάγνωση αποθηκευμένης σημείωσης',review:'Αποθηκευμένη σημείωση',retry:'Διάβασα τη σημείωση — αποθήκευση του δικού μου κειμένου',
        history:'Εκδόσεις που άνοιξες σε αυτή τη συσκευή',none:'Δεν υπάρχουν σημειώσεις σε αυτή την έκδοση.',
        olderVersions:'Παλαιότερες εκδόσεις',newerVersions:'Νεότερες εκδόσεις',hideNotes:'Απόκρυψη σημειώσεων',
        versionChanged:'Η μελέτη άλλαξε ή αφαιρέθηκε. Ανανέωσε τη λίστα και επίλεξε ξανά την έκδοση.',
        versionPage:(p,n)=>'Σελίδα '+p+' · '+n+(n===1?' έκδοση':' εκδόσεις')+' κατά ημερομηνία πρώτου ανοίγματος',
        historyDone:n=>'Ολοκληρωμένα βήματα · '+n,current:'Τρέχουσα προβολή',raw:'Ολόκληρο το αρχείο',
        line:'Γραμμή πηγής',unreviewed:'Χωρίς επιβεβαιωμένη σφραγίδα ελέγχου',feedback:'Σχόλια ελέγχου',
        empty:'Δεν υπάρχει χωριστή λύση σε αυτό το αρχείο.',failed:'Δεν ήταν δυνατή η φόρτωση. Δοκίμασε ξανά.',
        pdfFailed:'Δεν ήταν δυνατή η φόρτωση της εκφώνησης PDF.',mathMissing:'Οι τύποι εμφανίζονται προσωρινά ως TeX.',mathInstall:'Ενεργοποίηση μαθηματικών τύπων',
        installing:'Εγκατάσταση μαθηματικών τύπων…',mathFailed:'Η εγκατάσταση δεν ολοκληρώθηκε. Δοκίμασε ξανά.',
        progress:(a,b)=>`${a} από ${b} βήματα ανοιχτά`,notes:n=>n+(n===1?' σημείωση':' σημειώσεις')},
    en:{recent:'Recent studies',sameProblem:'Problem revisions',recentEmpty:'You have not opened a study yet.',
        withSource:'Open with source',pickSource:'Choose .md file',useCache:'Use cached copy',
        sourceHelp:'Open the study with your notes and draft. Use the cached copy or choose the original Markdown file. The file stays in your browser.',
        noCache:'No verified copy found. Choose the original .md file.',
        sourceMismatch:'This file does not match this revision. Check the line endings or choose another revision.',
        sourceSize:'Choose a nonempty Markdown file up to 1 MiB.',sourceInvalid:'Choose valid UTF-8 Markdown text.',
        localSource:'Local study · Selected files stay private.',
        localImages:'Statement images',pickImages:'Choose images',
        imageHelp:'Choose the original PNG or JPEG files, even if renamed. They are checked only in this browser and shown until you close the study.',
        imageLimit:'Choose up to 60 images, up to 10 MiB each and 25 MiB in total.',
        noImages:'No original fingerprints were saved for these images. Open the problem from the course to view them.',
        changedImages:'Only images matching the original study appear here. For the others, choose Open with source in Documents.',
        chooseImages:'Which images do you want to study?',originalStudy:'Original study',currentImages:'Published images',
        differentSet:'The text is unchanged, but a statement image has changed or is missing.',
        unknownSet:'The text is unchanged. We could not verify that the statement images match the originals.',
        sameStatement:'Studies with the same statement images',
        differentFiles:'Choose a study by its last save time or code. Other images may differ.',
        refreshList:'Refresh list',listChanged:'The study changed. Refresh the list and choose again.',
        refreshed:'List refreshed. Choose a study.',noMatches:'No other studies match these images.',
        myProgress:'My progress',hideProgress:'Hide progress',
        resumeMatch:'Continue',matchHelp:'The statement images match. Changed solution images will stay hidden.',
        matchesFailed:'Could not check earlier studies. See the problem versions in Documents.',
        separateWork:'Each study has its own draft, notes, progress and bookmarks.',
        openOriginal:'Continue the original study',startSet:'New study with current images',resumeSet:'Continue with current images',
        omittedSet:'This partial listing omits some statement images.',
        partialSet:'A separate study requires a complete published listing with all the statement images.',
        previewSet:'Preview current statement',setChanged:'The listing or study changed. Close this window and reopen the problem.',
        imageSet:'Image set',previewEmpty:'This file has no separate statement.',
        imageChecking:'Checking images…',imageCount:(n,m)=>'Statement images · '+n+' of '+m+'.',
        imageSkipped:n=>'Files that did not match or could not open · '+n+'.',
        imagePartial:'Some images have no saved fingerprint.',
        savedPdf:'Return to a bookmarked PDF',cachedPdf:'Use cached PDF',pickPdf:'Choose PDF',
        localPdfHelp:'A bookmark for this revision is required. Check cached copies or choose the original file up to 10 MiB. Only a matching file will be read into memory by DesMou on this device.',
        noCachedPdf:'No unique bookmarked copy found. Choose the original PDF.',
        noPdfMark:'This PDF has no bookmark for the selected revision. Check the file and revision.',
        pdfSize:'Choose a valid PDF up to 10 MiB.',pdfStale:'The study or bookmark changed. Check the revision and reopen it.',
        recentHelp:'Ordered by last change on this device. Choose what to read, even without the source.',
        recentPage:(p,n)=>'Page '+p+' · '+n+(n===1?' study':' studies'),
        readDone:'Completed steps',hideDone:'Hide completed steps',pdfForward:'Go to next position',
        bring:'Use in open study',bringHint:'Only the draft is copied. Check that it fits the open problem before saving.',
        confirmBring:(a,b)=>'Copy the draft from '+a+' to revision '+b+'? Autosave will be turned off.',
        needClean:'Save the open draft and resolve any conflict first.',
        copiedDraft:'This copy is unsaved. Check it and choose Save draft.',
        identical:'The open draft already has this text.',
        editDraft:'Edit draft',editNote:'Edit note',
        localEdit:'Changes stay on this device, on this exact source revision.',
        needText:'Enter text to save. You can delete this field from the study view.',
        compareSaved:'Compare with saved text',replaceSaved:'Replace saved text',
        reviewSaved:'Check the saved text before replacing it.',
        removedField:'This field was removed. Copy your text before closing the editor.',
        closeEdit:'Close the editor and discard your changes?',
        pdfBack:'Return to previous position',pdfFocus:'Go to PDF statement',writeFocus:'Return to my writing',
        tryFirst:'Try the problem first',autosave:'Autosave during this session',saving:'Saving…',
        saveFailed:'Autosave stopped. Your text is still here. Use Save draft to try again.',
        autoHint:'After a pause in typing, only your own answer is saved on this device. Use Save draft to confirm an empty answer.',
        continueDraft:'Continue my solution',bookmark:'Bookmark page',forget:'Remove bookmark',
        place:(p,z)=>'Bookmark on page '+p+' · '+z+'%',noPlace:'No bookmark.',
        markActions:['Bookmark page','Go to bookmark','Refresh','Remove'],emptyNote:'No saved note for this step.',
        jumpPage:'Go to bookmark',refreshPage:'Refresh bookmark',
        useSaved:'Use saved text',useEmpty:'Use empty text',
        discardField:'Replace just this field with the saved version? Your changes to this field will be lost.',
        recoveredField:'Saved version loaded.',editedField:'You edited the text while waiting. Your changes were kept. Read the saved version again.',
        moved:'Another window changed the bookmark. Check the new position before changing it.',
        bookmarkError:'Bookmark unavailable.',attempt:'My solution',attemptSave:'Save draft',preview:'Preview',attemptReview:'Read saved draft',
        attemptConflict:'The draft changed in another window. Read the saved text before replacing it.',
        attemptRetry:'Replace with my text',emptyAttempt:'No draft saved.',
        hint:'Try your own answer in Markdown. The draft stays on this device for this revision only.',
        syntax:'Quick guide',examples:'Use ## for a heading and **bold** for emphasis. Write $x^2$ inline or $$x^2$$ on its own line. Saving here does not submit a solution to GitHub.',
        drafts:'My saved drafts',draftHint:'Continue your answer even if the source changed or disappeared. Drafts stay on this device and are excluded from search and note copies.',
        draftChanged:'This draft changed or was removed. Refresh the list to see what is saved.',
        draftBlank:'No saved drafts in this group of studies.',draftLatest:'Most recent',draftOlder:'Older studies',
        draftBack:'Newer group',draftRetry:'Try again',draftGroup:(i,n)=>`Group ${i} · ${n} ${n===1?'draft':'drafts'}`,
        draftEnd:'No more drafts.',draftContinue:'Continue to older studies.',
        draftNone:'You have no saved drafts.',draftReady:'Draft open for reading.',
        draftRefresh:'Refresh list',draftHide:'Hide draft',draftLoading:'Loading…',draftUpdated:'Study last changed',
        sourceGone:'This revision could not be opened. Refresh the board or read your saved drafts on this device.',
        library:'Studies and notes',librarySearch:'Search all problems and revisions',libraryEmpty:'No saved notes or progress in these results.',
        libraryMore:'Next results',libraryStart:'Start again',libraryRead:'Read notes',libraryCopy:'Copy to Documents',
        libraryPrivate:'Search stays on this device. The copy contains saved notes and their source. Unsaved drafts remain in the study window.',
        libraryChanged:'Notes changed. Read them again before making a copy.',librarySaved:'The private copy was saved.',
        pending:'There are unsaved changes.',findStep:'Include solution steps',done:'Completed',resume:'First incomplete step',count:(a,b)=>a+' of '+b+' complete',
        search:'Find in my notes',discard:'Close this problem and discard unsaved changes?',
        changed:'Progress changed in another window. Check the updated state and try again.',open:'Study problem',statement:'Statement',solution:'Solution',reveal:'Reveal solution',hide:'Hide solution',
        next:'Next step',all:'All steps',step:'Step',close:'Close',source:'Source and revision',
        missing:'The statement is not included in this Markdown file.',pdf:'Read the PDF statement here',loading:'Loading statement…',
        private:'Notes stay on this device, attached to this exact revision and step.',
        note:'Note for this step',save:'Save note',saved:'Saved on this revision.',
        conflict:'The note changed in another window. Your text was kept. Read the saved note first.',
        latest:'Read saved note',review:'Saved note',retry:'I read the note — save my text',
        history:'Revisions opened on this device',none:'There are no notes on this revision.',
        olderVersions:'Older revisions',newerVersions:'Newer revisions',hideNotes:'Hide notes',
        versionChanged:'The study changed or was removed. Refresh the list and choose the revision again.',
        versionPage:(p,n)=>'Page '+p+' · '+n+(n===1?' revision':' revisions')+' by date first opened',
        historyDone:n=>'Completed steps · '+n,current:'Current view',raw:'Whole file',
        line:'Source line',unreviewed:'No verified review stamp',feedback:'Review comments',
        empty:'There is no separate solution in this file.',failed:'Could not load. Try again.',
        pdfFailed:'Could not load the PDF statement.',mathMissing:'Formulas are temporarily shown as TeX.',mathInstall:'Enable mathematical formulas',
        installing:'Installing mathematical formulas…',mathFailed:'Installation did not finish. Try again.',
        progress:(a,b)=>`${a} of ${b} steps open`,notes:n=>n+(n===1?' note':' notes')}
};
const studyWord=(key,...args)=>{const v=studyWords[lang==='el'?'el':'en'][key];return typeof v==='function'?v(...args):v;};

function studySetLabel(value){
    return value.figure_set?studyWord('imageSet')+' · '+value.figure_set.slice(0,10):studyWord('originalStudy');
}
function studySourceLabel(value){
    return value.figure_set?value.sha+' · '+studySetLabel(value):value.sha;
}

// Only offered after a separate disclosure. This editor is independent of the
// live study and cannot create, delete or move a field between source versions.
function studyEditButton(doc,item,field,text,refresh){
    const draft=field==='attempt',title=studyWord(draft?'editDraft':'editNote');
    const el=(tag,label)=>{const n=doc.createElement(tag);if(label)n.textContent=label;return n;};
    const button=(label,fn)=>{const b=el('button',label);b.type='button';b.onclick=fn;return b;};
    const trigger=button(title,open);
    if(!draft)trigger.setAttribute('aria-label',title+' · '+studyWord('line')+' '+field);
    function open(){
        const dialog=el('dialog'),head=el('header'),body=el('section'),status=el('p'),saved=el('pre');
        dialog.className='study-dialog study-edit';
        dialog.setAttribute('aria-label',title);
        body.className='study-library-body';
        const label=el('label',draft?studyWord('attempt'):studyWord('line')+' '+field);
        const input=el('textarea');
        input.maxLength=draft?12000:4000;input.rows=8;input.value=text;input.autofocus=true;
        label.append(input);
        let baseline=text,expected=item.revision,busy=false,conflict=false,reviewed=false,removed=false,changed=false;
        const dirty=()=>input.value!==baseline;
        const warn=e=>{if(dialog.open&&dirty()){e.preventDefault();e.returnValue=true;}};
        const close=()=>{
            if(dialog.open&&!busy&&(!dirty()||doc.defaultView.confirm(studyWord('closeEdit'))))dialog.close();
        };
        const exit=button(studyWord('close'),close);
        head.append(el('h2',title),exit);
        const saveLabel=studyWord(draft?'attemptSave':'save');
        const save=button(saveLabel,()=>run(false));
        const compare=button(studyWord('compareSaved'),()=>run(true));
        const use=button(studyWord('useSaved'),()=>{
            if(busy||!reviewed||!doc.defaultView.confirm(studyWord('discardField')))return;
            run(true,true);
        });
        status.setAttribute('role','status');
        saved.tabIndex=0;saved.setAttribute('role','region');saved.setAttribute('aria-label',studyWord('compareSaved'));
        const actions=el('div');actions.className='study-actions';actions.append(save,compare,use);
        const source=el('details');source.className='study-source';
        source.append(el('summary',studyWord('source')+' · '+item.sha.slice(0,10)),
            el('p',item.repo+' · '+item.path),el('code',studySourceLabel(item)));
        body.append(source,label,status,saved,el('p',studyWord('localEdit')));
        dialog.append(head,body,actions);
        function update(){
            exit.disabled=busy;
            save.hidden=conflict;
            save.disabled=busy||removed||conflict||!dirty()||!input.value.trim();
            compare.hidden=!conflict;compare.disabled=busy;
            saved.hidden=use.hidden=!reviewed;use.disabled=busy;
            save.textContent=reviewed?studyWord('replaceSaved'):saveLabel;
            if(!reviewed)saved.textContent='';
            if(dirty())doc.defaultView.addEventListener('beforeunload',warn);
            else doc.defaultView.removeEventListener('beforeunload',warn);
        }
        let edits=0;
        input.oninput=()=>{
            edits++;update();
            if(!busy&&!conflict&&!removed&&!reviewed)
                status.textContent=dirty()?studyWord(input.value.trim()?'pending':'needText'):'';
        };
        async function run(read,apply=false){
            if(busy||removed||(!read&&save.disabled))return;
            const start=edits,request={id:item.id,field};
            if(!read||apply)request.expected=expected;
            if(!read)request.text=input.value;
            busy=true;update();status.textContent=studyWord(read?'draftLoading':'saving');
            try{
                const data=await wfApi('/api/workflow/study/'+(read?'read':'edit'),request);
                if(!dialog.open)return;
                changed=true;
                if(!data.text){removed=true;reviewed=conflict=false;status.textContent=studyWord('removedField');return;}
                expected=data.revision;
                baseline=data.text;
                conflict=false;
                if(apply&&start!==edits){
                    conflict=true;reviewed=false;
                    status.textContent=studyWord('editedField');return;
                }
                reviewed=read&&!apply;
                if(reviewed){
                    saved.textContent=baseline;
                    status.textContent=studyWord('reviewSaved');
                    saved.hidden=false;
                    if(doc.activeElement!==input)saved.focus();
                }else{
                    if(start===edits)input.value=baseline;
                    status.textContent=studyWord(dirty()?'pending':apply?'recoveredField':'saved');
                    if(apply)input.focus();
                }
            }catch(e){
                changed=true;reviewed=false;
                removed=e.status===404;conflict=!removed;
                status.textContent=studyWord(removed?'removedField':e.status===409?(draft?'attemptConflict':'conflict'):'failed');
            }finally{
                busy=false;update();
                if(conflict&&doc.activeElement!==input)compare.focus();
                else if(!read&&!conflict&&!removed&&doc.activeElement!==input)input.focus();
            }
        }
        input.onkeydown=e=>{
            if(e.isComposing||e.keyCode===229||e.defaultPrevented||e.shiftKey||e.altKey)return;
            if(e.key==='Escape'&&!e.ctrlKey&&!e.metaKey){
                e.preventDefault();e.stopPropagation();if(!e.repeat)close();
            }else if((e.ctrlKey||e.metaKey)&&e.key.toLowerCase()==='s'){
                e.preventDefault();e.stopPropagation();if(!e.repeat&&!reviewed)save.click();
            }
        };
        dialog.addEventListener('cancel',e=>{e.preventDefault();close();});
        dialog.addEventListener('close',()=>{
            doc.defaultView.removeEventListener('beforeunload',warn);
            dialog.remove();
            if(changed&&trigger.isConnected)refresh();
        },{once:true});
        update();doc.body.append(dialog);dialog.showModal();
        input.scrollIntoView({block:'nearest'});
    }
    return trigger;
}

function studyLibraryButton(doc=document){
    const b=doc.createElement('button');b.type='button';b.textContent=studyWord('library');
    b.dataset.studyLibrary='1';b.onclick=()=>studyLibrary(doc);return b;
}
async function studyLibrary(doc=document,initial=null){
    const el=(tag,text)=>{const n=doc.createElement(tag);if(text)n.textContent=text;return n;};
    const button=(key,fn)=>{const b=el('button',studyWord(key));b.type='button';b.onclick=fn;return b;};
    const dialog=el('dialog');dialog.className='study-dialog study-library';dialog.dataset.studyLibraryDialog='1';
    dialog.setAttribute('aria-label',studyWord('library'));
    const head=el('header'),body=el('section'),search=el('input'),status=el('p'),results=el('div'),navigation=el('div');
    body.className='study-library-body';navigation.className='study-actions';status.setAttribute('role','status');
    search.type='search';search.maxLength=160;search.placeholder=studyWord('librarySearch');search.setAttribute('aria-label',search.placeholder);
    search.value=initial?.query||'';
    search.autofocus=true;let alive=true,serial=0,timer=0,next=null;
    head.append(el('h2',studyWord('library')),button('close',()=>dialog.close()));
    const more=button('libraryMore',()=>load(next)),start=button('libraryStart',()=>load(null));more.hidden=true;
    const drafts=button('drafts',()=>studyDrafts(doc));
    drafts.dataset.studyDrafts='1';
    const recent=button('recent',()=>studyShelf(doc,null,()=>{if(dialog.open)load(null);}));
    recent.dataset.studyRecent='1';
    const choices=el('div');choices.className='study-actions';choices.append(recent,drafts);
    navigation.append(start,more);body.append(choices,el('p',studyWord('libraryPrivate')),search,status,results,navigation);dialog.append(head,body);
    dialog.addEventListener('close',()=>{alive=false;serial++;clearTimeout(timer);dialog.remove();},{once:true});
    async function read(row,item){
        const area=row.querySelector('.study-library-notes'),readButton=row.querySelector('[data-read-notes]');
        const generation=serial;
        const current=()=>alive&&generation===serial&&row.isConnected;
        readButton.disabled=true;
        area.replaceChildren(el('p',studyWord('loading')));
        try{
            const snapshot=await wfApi('/api/workflow/study/notes',{id:item.id});if(!current())return;
            area.replaceChildren();
            if(!snapshot.notes.length)area.append(el('p',studyWord('none')));
            for(const note of [...snapshot.notes].sort((a,b)=>a.line-b.line)){
                area.append(el('h4',studyWord('line')+' '+note.line),el('pre',note.text),
                    studyEditButton(doc,{...item,revision:snapshot.revision},note.line,note.text,()=>{
                        if(current()){search.focus();load(null);}
                    }));
            }
            const noteStatus=el('p');noteStatus.setAttribute('role','status');
            let created=null,stale=false;
            const copy=button('libraryCopy',async()=>{
                if(!current())return;
                copy.disabled=true;
                try{
                    created??=await wfApi('/api/workflow/study/document',{id:item.id,expected:snapshot.revision,lang:lang==='el'?'el':'en'});
                    if(!current())return;noteStatus.textContent=studyWord('librarySaved');
                    await docsRefresh();if(!current())return;dialog.close();docsOpenEditor(created.id);
                }catch(e){if(current()){
                    stale=e.status===409;
                    noteStatus.textContent=studyWord(stale?'libraryChanged':'failed');
                    if(stale)readButton.focus();
                }}
                finally{if(current()&&!created&&!stale)copy.disabled=false;}
            });
            if(typeof docsOpenEditor==='function'){
                copy.disabled=!snapshot.notes.length;area.append(copy,noteStatus);
            }
        }catch(e){if(alive)area.replaceChildren(el('p',studyWord('failed')));}
        finally{if(alive)readButton.disabled=false;}
    }
    async function load(before,selected=null){
        clearTimeout(timer);const request=++serial,q=search.value;
        more.disabled=start.disabled=true;status.textContent=studyWord('loading');results.replaceChildren();
        try{
            const found=await wfApi('/api/workflow/study/search',{query:q,before});if(!alive||request!==serial)return;
            next=found.next;more.hidden=next===null;
            status.textContent=found.items.length?'':studyWord('libraryEmpty');
            let chosen=null;
            for(const item of found.items){
                const row=el('article');row.className='study-library-item';row.dataset.studyRecord=item.id;
                row.append(el('h3',item.title),el('p',item.repo+' · '+item.path),el('code',studySourceLabel(item)),
                    el('p',studyWord('notes',item.notes)+' · '+studyWord('done')+': '+item.done));
                for(const snippet of item.snippets)row.append(el('p',studyWord('line')+' '+snippet.line+': '+snippet.text+(snippet.truncated?'…':'')));
                const open=button('libraryRead',()=>read(row,item)),notes=el('div');open.dataset.readNotes='1';notes.className='study-library-notes';
                const context='notes-'+crypto.randomUUID();
                row.querySelector('h3').id=context;
                row.querySelector('p').id=context+'-source';
                row.querySelector('code').id=context+'-sha';
                open.setAttribute('aria-describedby',context+' '+context+'-source '+context+'-sha');
                row.append(open,notes);results.append(row);
                if(item.id===selected)chosen={row,item};
            }
            // Refresh the exact version and notes before offering a guarded copy.
            if(chosen){
                chosen.row.scrollIntoView({block:'nearest'});
                await read(chosen.row,chosen.item);
            }else if(selected)status.textContent=studyWord('libraryChanged');
        }catch(e){if(alive&&request===serial){status.textContent=studyWord('failed');more.hidden=true;}}
        finally{if(alive&&request===serial)more.disabled=start.disabled=false;}
    }
    search.oninput=()=>{serial++;clearTimeout(timer);results.replaceChildren();more.disabled=true;timer=setTimeout(()=>load(null),200);};
    search.onkeydown=e=>{if(e.key==='Enter'){e.preventDefault();load(null);}};
    doc.body.append(dialog);dialog.showModal();await load(initial?.before??null,initial?.id??null);
}
// Up to 128 current heads per action, one request in flight. Back and refresh
// re-read an exact group, even after someone has cleared its last answer.
async function studyDraftGroup(before,skipEmpty,current){
    for(let i=0;i<8;i++){
        const page=await wfApi('/api/workflow/study/drafts',{before});
        if(!current())return null;
        if(page.items.length||page.next===null||!skipEmpty||i===7)return {page,before};
        before=page.next;
    }
}

// A separate dialog keeps answers outside the notes and Documents results.
// Opening the list or reporting a missing source never fetches an answer.
function studyDrafts(doc,missing=false){
    const el=(tag,text)=>{const n=doc.createElement(tag);if(text)n.textContent=text;return n;};
    const button=(key,fn)=>{const b=el('button',studyWord(key));b.type='button';b.onclick=fn;return b;};
    const dialog=el('dialog'),head=el('header'),body=el('section'),status=el('p'),rows=el('div'),nav=el('div');
    dialog.className='study-dialog study-drafts';dialog.setAttribute('aria-label',studyWord('drafts'));
    head.append(el('h2',studyWord('drafts')),button('close',()=>dialog.close()));
    body.className='study-library-body';nav.className='study-actions';status.setAttribute('role','status');
    body.append(el('p',studyWord(missing?'sourceGone':'draftHint')));
    // Keep only cursors, never answers or previous pages. Re-read even on Back.
    const cursors=[null];
    let serial=0,active=null,next=null,failed=null;
    const start=button(missing?'drafts':'draftRefresh',()=>load('start'));
    const refresh=button('draftRefresh',()=>load('refresh'));
    const back=button('draftBack',()=>load('back')),older=button('draftOlder',()=>load('older'));
    const retry=button('draftRetry',()=>load(failed));
    const announcement=el('span');
    announcement.setAttribute('role','status');
    refresh.hidden=back.hidden=older.hidden=retry.hidden=true;
    nav.append(start,back,refresh,retry);body.append(nav,status,announcement,rows,older);dialog.append(head,body);
    function hide(){
        serial++;
        announcement.textContent='';
        if(!active)return;
        active.area.replaceChildren();
        active.trigger.textContent=studyWord('attemptReview');
        active.trigger.setAttribute('aria-expanded','false');
        active=null;
    }
    async function reveal(item,trigger,area){
        const same=active?.trigger===trigger;
        hide();
        if(same)return;
        const request=serial;
        active={area,trigger};
        trigger.setAttribute('aria-expanded','true');trigger.textContent=studyWord('draftHide');
        announcement.textContent=studyWord('draftLoading');
        try{
            const answer=await wfApi('/api/workflow/study/draft',{id:item.id,expected:item.revision});
            if(!dialog.open||request!==serial)return;
            // Keep the private text outside live regions. Don't steal focus after the reader moves on.
            const text=el('pre',answer.text);text.tabIndex=0;
            text.setAttribute('role','region');text.setAttribute('aria-label',studyWord('attempt'));
            text.setAttribute('aria-describedby',trigger.getAttribute('aria-describedby'));
            area.replaceChildren(text,studyEditButton(doc,item,'attempt',answer.text,()=>{
                if(dialog.open&&request===serial){start.focus();load('start');}
            }));
            if(doc.activeElement===trigger){announcement.textContent='';text.focus();}
            else announcement.textContent=studyWord('draftReady');
        }catch(e){
            if(dialog.open&&request===serial){
                const message=studyWord([404,409].includes(e.status)?'draftChanged':'failed');
                announcement.textContent='';
                const error=el('p',message);error.setAttribute('role','alert');area.replaceChildren(error);
            }
        }
    }
    function render(item){
        const row=el('article'),area=el('div'),read=button('attemptReview',()=>reveal(item,read,area));
        const title=el('h3',item.title),source=el('p',item.repo+' · '+item.path),sha=el('code',studySourceLabel(item));
        const id='study-'+crypto.randomUUID();
        title.id=id;source.id=id+'-source';sha.id=id+'-sha';area.id=id+'-answer';
        row.className='study-library-item';area.className='study-library-notes';
        row.setAttribute('aria-labelledby',id);
        read.setAttribute('aria-expanded','false');read.setAttribute('aria-controls',area.id);
        read.setAttribute('aria-describedby',[id,source.id,sha.id].join(' '));
        const time=new Date(item.updated).toLocaleString(lang==='el'?'el-GR':'en-GB');
        row.append(title,source,sha,el('p',studyWord('draftUpdated')+' · '+time),read,area);
        rows.append(row);
    }
    async function load(action){
        hide();const request=serial;
        const index=cursors.length-1;
        let before=action==='older'?next:action==='back'?cursors[index-1]:action==='refresh'?cursors[index]:null;
        const focus=doc.activeElement;
        rows.replaceChildren();rows.setAttribute('aria-busy','true');
        status.textContent=studyWord('draftLoading');
        refresh.hidden=older.hidden=back.hidden=retry.hidden=true;
        start.textContent=studyWord('draftRefresh');
        try{
            const current=()=>dialog.open&&request===serial;
            const group=await studyDraftGroup(before,action==='start'||action==='older',current);
            if(!group||!current())return;
            const {page}=group;
            before=group.before;
            if(action==='start')cursors.length=0;
            if(action==='back')cursors.pop();
            else if(action!=='refresh')cursors.push(before);
            next=page.next;
            back.hidden=cursors.length===1;older.hidden=next===null;
            if(cursors.length>1){
                start.textContent=studyWord('draftLatest');refresh.hidden=false;
            }
            status.textContent=page.items.length?studyWord('draftGroup',cursors.length,page.items.length):
                next!==null?studyWord('draftBlank')+' '+studyWord('draftContinue'):
                cursors.length===1?studyWord('draftNone'):studyWord('draftEnd');
            for(const item of page.items)render(item);
            if(action!=='start'&&(doc.activeElement===focus||doc.activeElement===doc.body||doc.activeElement===dialog)){
                (rows.querySelector('button')||(!older.hidden?older:!back.hidden?back:start)).focus();
            }
        }catch(e){
            if(dialog.open&&request===serial){
                failed=action;retry.hidden=false;status.textContent=studyWord('failed');
                if(doc.activeElement===focus||doc.activeElement===doc.body)retry.focus();
            }
        }finally{
            if(dialog.open&&request===serial)rows.removeAttribute('aria-busy');
        }
    }
    dialog.addEventListener('close',()=>{hide();dialog.remove();},{once:true});
    doc.body.append(dialog);dialog.showModal();
    if(!missing)load('start');
}
function studySections(text){
    const lines=mdSplit(text),blocks=mdParse(text),label=b=>lines[b.line-1].replace(/^\s*#{1,6}\s*/,'').replace(/\s*#+\s*$/,'').trim();
    const heading=(b,re)=>b.t==='h'&&re.test(wfNorm(label(b)));
    const isStatement=b=>heading(b,/^(εκφωνηση|statement|question)(\s|:|$)/);
    const isSolution=b=>heading(b,/^(λυση|solution|απαντηση|answer)(\s|:|$)/);
    const isStep=b=>heading(b,/^(βημα|step)\s/);
    let title='',body=blocks;
    if(blocks[0]?.t==='h'&&blocks[0].level===1){title=label(blocks[0]);body=blocks.slice(1);}
    let statement=[],solution=[],reading=false;
    for(const b of body){
        if(isStatement(b)){reading=true;continue;}
        if(isSolution(b)){reading=false;continue;}
        if(reading&&isStep(b))reading=false;
        (reading?statement:solution).push(b);
    }
    const steps=[];
    for(const b of solution){
        if(b.t==='h'&&b.level<=3)steps.push({title:label(b),line:b.line,blocks:[b]});
        else{
            if(!steps.length)steps.push({title:'',line:b.line,blocks:[]});
            steps.at(-1).blocks.push(b);
        }
    }
    // An ordinary numbered solution remains a useful step sequence without inventing sections.
    if(steps.length===1&&steps[0].blocks.length===1&&steps[0].blocks[0].t==='list'&&steps[0].blocks[0].ordered){
        const list=steps[0].blocks[0];return {title,statement,steps:list.items.map(item=>({title:'',line:item.line,blocks:item}))};
    }
    return {title,statement,steps};
}
function studyButton(item,exam,review={},number){
    const b=button(studyWord('open'),e=>{
        const doc=e.currentTarget.ownerDocument;
        return wfRun(async()=>{
            try{await studyOpen(doc,item,exam,review,number);}
            catch(e){
                if(!number&&[404,409,502,503].includes(e.status))studyDrafts(doc,true);
                throw e;
            }
        });
    });
    b.className='wf-file study-open';b.dataset.studyOpen=item.path;
    if(item.problem)b.append(' · '+wfw('pubProblem',item.problem));
    return b;
}
// Reading the list, a set of notes or a draft are three distinct actions.
// Only one selection is retained. Navigation and collapse discard even pending reads.
// The shelf is reachable after a database-only restore. It never opens a
// source or discloses a private field until the corresponding control is used.
function studyShelf(doc,source,onChange){
    const el=(tag,text,cls)=>{const n=doc.createElement(tag);if(text)n.textContent=text;if(cls)n.className=cls;return n;};
    const act=(label,fn)=>{const b=el('button',label);b.type='button';b.onclick=fn;return b;};
    const title=studyWord(source?'sameProblem':'recent');
    const dialog=el('dialog',null,'study-dialog study-library study-shelf'),head=el('header');
    dialog.setAttribute('aria-label',title);
    head.append(el('h2',title),act(studyWord('close'),()=>dialog.close()));
    const body=el('section',null,'study-library-body');
    if(source)body.append(el('h3',source.title),el('p',source.repo+' · '+source.path));
    else {
        const help=el('details',null,'study-shelf-help');
        help.append(el('summary',studyWord('syntax')),el('p',studyWord('recentHelp')));
        body.append(help);
    }
    let changed=false;
    const history=studyHistory(doc,dialog,source?.id,el,act,source,{shelf:true,changed:()=>{changed=true;}});
    body.append(history);dialog.append(head,body);
    dialog.addEventListener('close',()=>{dialog.remove();if(changed)onChange();},{once:true});
    doc.body.append(dialog);dialog.showModal();history.start();
}

async function studyDigest(algorithm,bytes){
    const digest=new Uint8Array(await crypto.subtle.digest(algorithm,bytes));
    return Array.from(digest,b=>b.toString(16).padStart(2,'0')).join('');
}

async function studyBlob(raw){
    const header=new TextEncoder().encode('blob '+raw.byteLength+'\0');
    const bytes=new Uint8Array(header.length+raw.byteLength);
    bytes.set(header);bytes.set(new Uint8Array(raw),header.length);
    return studyDigest('SHA-1',bytes);
}

// Hash the original file, including its BOM and line endings, before decoding.
// The file and its name stay in this document. The server sees only a pinned read.
async function studyLocalSource(file,sha){
    if(!file.size||file.size>1048576)throw Error('sourceSize');
    const raw=await file.arrayBuffer();
    if(raw.byteLength!==file.size||await studyBlob(raw)!==sha)throw Error('sourceMismatch');
    let text;
    try{text=new TextDecoder('utf-8',{fatal:true}).decode(raw);}catch{throw Error('sourceInvalid');}
    if(!text.trim()||text.includes('\0'))throw Error('sourceInvalid');
    return text;
}

// No fetch or filename lookup. Only decode bytes verified against a target in
// this statement. Reuse one object URL for repeated references to the same blob.
async function studyImageBytes(file,expected){
    if(!file.size||file.size>10*1024*1024)throw Error('imageLimit');
    const raw=await file.arrayBuffer();
    if(raw.byteLength!==file.size)throw Error('imageMismatch');
    const head=new Uint8Array(raw,0,Math.min(8,raw.byteLength));
    const type=[137,80,78,71,13,10,26,10].every((v,i)=>head[i]===v)?'image/png':
        head[0]===255&&head[1]===216&&head[2]===255?'image/jpeg':null;
    if(!type)throw Error('imageMismatch');
    const sha=await studyBlob(raw);
    if(!expected.has(sha))throw Error('imageMismatch');
    return {sha,raw,type};
}

function studyImageSlot(base,path){
    return studyDigest('SHA-256',new TextEncoder().encode(base+'\0'+path));
}

async function studyImagePicker(dialog,statement,ref,el,act,signal,urls){
    const source=statement.querySelector(':scope > .md-preview');
    if(!source)return;
    const spans=[...source.querySelectorAll('[data-figure]')];
    if(!spans.length)return;
    const pins=ref.figurePins||{},paths=new Set(spans.map(span=>span.dataset.figure));
    const limit=25*1024*1024,targets=new Map();
    const active=()=>dialog.open&&!signal.aborted;
    const missing=()=>el('p',studyWord('noImages'),'study-muted');
    if(!Object.keys(pins).length){source.after(missing());return;}
    if(paths.size>60){source.after(el('p',studyWord('imageLimit'),'study-muted'));return;}
    const picker=el('details',null,'study-image-picker');
    const summary=el('summary',studyWord('localImages')),status=el('p');
    status.setAttribute('role','status');
    picker.append(summary);source.after(picker);
    let known=0,shown=0,retained=0,busy=false;
    try{
        for(const path of paths){
            const slot=await studyImageSlot(ref.figureBase||ref.study.id,path);
            const sha=pins[slot];
            if(!sha)continue;
            if(!targets.has(sha))targets.set(sha,new Set());
            targets.get(sha).add(path);known++;
        }
    }catch{picker.replaceWith(el('p',studyWord('failed')));return;}
    if(!active())return;
    if(!known){picker.replaceWith(missing());return;}
    const input=el('input');input.type='file';input.multiple=true;input.hidden=true;
    input.accept='.png,.jpg,.jpeg,image/png,image/jpeg';
    const pick=act(studyWord('pickImages'),()=>{if(!busy)input.click();});
    const count=()=>studyWord('imageCount',shown,paths.size);
    status.textContent=count();
    picker.append(el('p',studyWord('imageHelp')),el('p',studyWord('imageLimit')));
    if(known<paths.size)picker.append(el('p',studyWord('imagePartial')));
    picker.append(pick,input,status);
    // A closing dialog must release even a pending decode that never settles.
    const closed=new Promise(resolve=>signal.addEventListener('abort',()=>resolve(),{once:true}));
    input.onchange=async()=>{
        const files=Array.from(input.files);input.value='';
        if(busy||!active()||!files.length)return;
        if(files.length>60||files.some(f=>f.size>10*1024*1024)||files.reduce((s,f)=>s+f.size,0)>limit){
            status.textContent=studyWord('imageLimit');return;
        }
        busy=true;pick.setAttribute('aria-disabled','true');
        status.textContent=studyWord('imageChecking');
        let skipped=0,over=false;
        try{
            for(const file of files){
                let pending;
                try{
                    const {sha,raw,type}=await studyImageBytes(file,targets);
                    if(!active())return;
                    if(urls.has(sha))continue;
                    if(retained+raw.byteLength>limit){over=true;continue;}
                    pending=URL.createObjectURL(new Blob([raw],{type}));
                    const first=el('img',null,'md-figure');first.src=pending;
                    await Promise.race([first.decode(),closed]);
                    if(!active())return;
                    const matches=targets.get(sha);
                    for(const span of spans){
                        if(!matches.has(span.dataset.figure))continue;
                        const img=first.isConnected?first.cloneNode(false):first;
                        img.alt=span.textContent;span.replaceWith(img);
                    }
                    shown+=matches.size;retained+=raw.byteLength;
                    urls.set(sha,pending);pending=null;
                }catch{skipped++;}
                finally{if(pending)URL.revokeObjectURL(pending);}
                if(!active())return;
            }
            status.textContent=[count(),skipped?studyWord('imageSkipped',skipped):'',over?studyWord('imageLimit'):''].filter(Boolean).join(' ');
        }finally{
            busy=false;pick.removeAttribute('aria-disabled');
        }
    };
}

async function studyPdfBytes(file){
    if(!file.size||file.size>10*1024*1024)throw Error('pdfSize');
    const raw=await file.arrayBuffer();
    const header=String.fromCharCode(...new Uint8Array(raw.slice(0,8)));
    if(raw.byteLength!==file.size||!/^%PDF-[12]\.[0-9]/.test(header))
        throw Error('pdfSize');
    const hash=new Uint8Array(await crypto.subtle.digest('SHA-256',raw));
    return {raw,digest:Array.from(hash,b=>b.toString(16).padStart(2,'0')).join('')};
}

// Only matching bytes cross the loopback boundary, without the file name. The
// server rechecks the digest and both revisions before letting the viewer read.
async function studyStatementFile(file,request,current){
    const {raw,digest}=await studyPdfBytes(file);
    if(!current())return;
    const mark=await wfApi('/api/workflow/study/page',{id:request.id,file:digest});
    if(!current())return;
    if(!mark.value)throw Error('noPdfMark');
    const response=await fetch('/api/workflow/study/statement/file',{
        method:'POST',cache:'no-store',credentials:'omit',body:raw,
        headers:{'X-DesMou-Session':session,'Content-Type':'application/pdf',
            'X-DesMou-Study':request.id,'X-DesMou-Revision':request.expected,'X-DesMou-Bookmark':mark.revision}
    });
    if(!response.ok)throw Error(response.status===409?'pdfStale':'pdfFailed');
    return response.json();
}

function studyHistory(doc,dialog,id,el,act,sourceRef,options={}){
    const recent=!id;
    const history=el(options.shelf?'section':'details',null,'study-history');
    const controls=el('div',null,'study-actions'),rows=el('div'),status=el('p',null,'study-muted');
    if(!options.shelf)history.append(el('summary',studyWord('history')));
    controls.hidden=true;
    const latest=act(studyWord('draftLatest'),()=>load([null]));
    const back=act(studyWord(recent?'draftBack':'newerVersions'),()=>load(cursors.slice(0,-1)));
    const refresh=act(studyWord('draftRefresh'),()=>load(cursors));
    const older=act(studyWord(recent?'draftOlder':'olderVersions'),()=>load([...cursors,next]));
    const retry=act(studyWord('draftRetry'),()=>load(failed));
    let cursors=[null],next=null,failed=null,generation=0,selection=null;
    const active=()=>dialog.open&&(options.shelf||history.open);
    const valid=token=>token===generation&&active();
    status.setAttribute('role','status');
    controls.append(back,latest,refresh,older,retry);
    history.append(controls,status,rows);
    function hide(){
        if(!selection)return;
        const {button,area,label}=selection;
        button.textContent=label;
        button.setAttribute('aria-expanded','false');
        area.replaceChildren();
        selection=null;
    }
    function reload(){
        options.changed?.();
        if(active()){refresh.focus();load(cursors);}
    }
    function disclosure(row,version,source,kind){
        const draft=kind==='draft',done=kind==='done';
        const label=studyWord(draft?'attemptReview':done?'readDone':'libraryRead');
        const area=el('div',null,'study-library-notes'),button=act(label,async()=>{
            const same=selection?.button===button;
            hide();
            if(same)return;
            const token=generation,request={button,area,label};
            selection=request;
            button.textContent=studyWord(draft?'draftHide':done?'hideDone':'hideNotes');
            button.setAttribute('aria-expanded','true');
            area.append(el('span',studyWord('draftLoading')));
            try{
                const data=await wfApi('/api/workflow/study/'+(done?'read':kind),
                    {id:version.id,expected:version.revision,...(done?{field:'done'}:{})});
                if(!valid(token)||selection!==request)return;
                area.replaceChildren();
                const edit=(field,text)=>studyEditButton(doc,{...sourceRef,...version},field,text,()=>{
                    if(valid(token)&&selection===request)reload();
                });
                if(done){
                    area.append(el('p',studyWord('line')+' · '+data.done.join(', ')));
                }else if(draft){
                    area.append(el('pre',data.text),edit('attempt',data.text));
                    if(options.bring&&version.sha!==sourceRef.sha){
                        const message=el('p',studyWord('bringHint'),'study-muted');
                        message.setAttribute('role','status');
                        const use=act(studyWord('bring'),async()=>{
                            if(use.disabled)return;
                            use.disabled=true;
                            const current=()=>valid(token)&&selection===request;
                            try{
                                const reason=await options.bring(version,current);
                                if(current()&&reason)message.textContent=studyWord(reason);
                            }catch(e){
                                if(current())message.textContent=studyWord([404,409].includes(e.status)?'versionChanged':'failed');
                            }finally{use.disabled=false;}
                        });
                        use.setAttribute('aria-describedby',source.id);
                        area.append(use,message);
                    }
                }else{
                    for(const note of [...data.notes].sort((a,b)=>a.line-b.line)){
                        area.append(el('h4',studyWord('line')+' '+note.line),el('pre',note.text),edit(note.line,note.text));
                    }
                }
                if(doc.activeElement===button)area.focus();
            }catch(e){
                if(!valid(token)||selection!==request)return;
                const error=el('p',studyWord([404,409].includes(e.status)?'versionChanged':'failed'));
                error.setAttribute('role','alert');area.replaceChildren(error);
            }
        });
        area.id=source.id+'-'+kind;
        area.tabIndex=-1;area.setAttribute('role','region');area.setAttribute('aria-label',label);
        area.setAttribute('aria-describedby',source.id);
        button.setAttribute('aria-controls',area.id);button.setAttribute('aria-expanded','false');
        button.setAttribute('aria-describedby',source.id);
        row.append(button,area);
    }
    function reconnect(row,version,source){
        const label=studyWord('withSource'),area=el('div',null,'study-reconnect');
        const button=act(label,()=>{
            const same=selection?.button===button;
            hide();
            if(same)return;
            const token=generation,request={button,area,label};
            selection=request;
            const current=()=>valid(token)&&selection===request;
            button.setAttribute('aria-expanded','true');
            const help=el('p',studyWord('sourceHelp'),'study-muted');
            const status=el('p');status.setAttribute('role','status');
            const file=el('input');file.type='file';file.accept='.md,.markdown,text/markdown';file.hidden=true;
            const pick=act(studyWord('pickSource'),()=>{if(!area.hasAttribute('aria-busy'))file.click();});
            const cache=act(studyWord('useCache'),()=>resume(null,cache));
            file.onchange=()=>{
                const chosen=file.files[0];file.value='';
                if(chosen)resume(chosen,pick);
            };
            async function resume(chosen,trigger){
                if(!current()||area.hasAttribute('aria-busy'))return;
                area.setAttribute('aria-busy','true');
                for(const b of [pick,cache])b.setAttribute('aria-disabled','true');
                status.textContent=studyWord('draftLoading');
                try{
                    const text=chosen?await studyLocalSource(chosen,version.sha):null;
                    if(!current())return;
                    const ref=await wfApi('/api/workflow/study/reconnect',{
                        id:version.id,expected:version.revision,sha:version.sha,mode:chosen?'file':'cache'
                    });
                    if(!current())return;
                    if(ref.sha!==version.sha||ref.study.id!==version.id||ref.study.revision!==version.revision)
                        throw Error('versionChanged');
                    if(chosen)ref.text=text;
                    let lines=1;
                    for(let i=0;i<ref.text.length;i++){
                        if(ref.text[i]==='\n'||(ref.text[i]==='\r'&&ref.text[i+1]!=='\n'))lines++;
                    }
                    if(lines!==ref.study.value.lines)
                        throw Error('sourceMismatch');
                    status.textContent='';
                    presentStudy(doc,ref,null,{},null,null,changed=>{
                        if(!current())return;
                        if(changed)reload();
                        else trigger.focus();
                    });
                }catch(e){
                    if(!current())return;
                    const key=[404,409].includes(e.status)?'versionChanged':e.status===422?'noCache':
                        ['sourceSize','sourceInvalid','sourceMismatch','versionChanged'].includes(e.message)?e.message:'failed';
                    status.textContent=studyWord(key);
                    if(area.contains(doc.activeElement))status.scrollIntoView({block:'nearest'});
                }finally{
                    area.removeAttribute('aria-busy');
                    for(const b of [pick,cache])b.removeAttribute('aria-disabled');
                }
            }
            area.append(help,cache,pick,file,status);
            area.scrollIntoView({block:'nearest'});
        });
        area.id=source.id+'-reconnect';
        button.setAttribute('aria-controls',area.id);button.setAttribute('aria-expanded','false');
        button.setAttribute('aria-describedby',source.id);
        row.append(button,area);
    }
    function render(version){
        const row=el('article',null,'study-version'),sha=el('code',studySourceLabel(version));
        const date=new Date(recent?version.updated:version.seen*1000).toLocaleString(lang==='el'?'el-GR':'en-GB');
        sha.id='version-'+crypto.randomUUID();
        const meta=el('div',null,'study-version-meta');
        meta.append(el('strong',date),el('span',studyWord('notes',version.notes)),
            el('span',studyWord('historyDone',version.done)));
        if(recent){
            const name=el('h3',version.title||version.path);
            name.id=sha.id+'-name';row.setAttribute('aria-labelledby',name.id);
            row.append(name,el('p',version.repo+' · '+version.path,'study-muted'));
        }
        meta.append(el('span',studySetLabel(version),'study-set-label'));
        if(!options.shelf&&version.id===id)meta.append(el('strong',studyWord('current'),'study-current'));
        if(options.shelf){
            const identity=el('details',null,'study-shelf-id');
            identity.append(el('summary',studyWord('source')+' · '+version.sha.slice(0,10)),sha);
            row.append(meta,identity);
            reconnect(row,version,sha);
        }else row.append(meta,sha);
        if(recent){
            const versions=act(studyWord('sameProblem'),()=>{hide();studyShelf(doc,version,reload);});
            versions.setAttribute('aria-describedby',sha.id);row.append(versions);
        }
        if(options.shelf||version.id!==id){
            if(version.done)disclosure(row,version,sha,'done');
            if(version.notes)disclosure(row,version,sha,'notes');
            if(version.draft)disclosure(row,version,sha,'draft');
        }
        rows.append(row);
    }
    async function load(target){
        if(controls.getAttribute('aria-busy')==='true')return;
        const token=++generation;
        hide();rows.replaceChildren();
        status.textContent=studyWord('draftLoading');
        controls.setAttribute('aria-busy','true');
        for(const button of controls.children)button.setAttribute('aria-disabled','true');
        try{
            const before=target.at(-1);
            const page=recent?await wfApi('/api/workflow/study/recent',{before}):
                await wfApi('/api/workflow/study/history',{id,before});
            if(!valid(token))return;
            cursors=target;next=page.next;failed=null;
            const versions=recent?page.items:page.versions;
            for(const version of versions)render(version);
            status.textContent=recent&&!versions.length&&cursors.length===1?studyWord('recentEmpty'):
                studyWord(recent?'recentPage':'versionPage',cursors.length,versions.length);
        }catch{
            if(!valid(token))return;
            failed=target;status.textContent=studyWord('failed');
        }
        if(!valid(token))return;
        const focused=doc.activeElement;
        controls.removeAttribute('aria-busy');
        for(const button of controls.children)button.removeAttribute('aria-disabled');
        latest.hidden=back.hidden=cursors.length===1;
        older.hidden=next===null||!!failed;
        retry.hidden=!failed;
        controls.hidden=false;
        if(controls.contains(focused)&&focused.hidden)(failed?retry:refresh).focus();
        if(options.shelf&&controls.contains(focused))history.parentElement.scrollTop=0;
    }
    if(options.shelf)history.start=()=>load(cursors);
    else history.ontoggle=()=>{
        ++generation;hide();rows.replaceChildren();controls.hidden=true;controls.removeAttribute('aria-busy');
        cursors=[null];next=null;
        if(history.open)load(cursors);
    };
    return history;
}

// One current position and up to sixteen other decoded positions. An error
// or superseded raster cannot consume a position. A new route drops Forward.
function studyPositions(){
    const pages=[];
    let index=-1,pending=null;
    const can=step=>index>=0&&Math.abs(step)===1&&!!pages[index+step];
    return {
        can,
        request(step){
            if(!can(step))return null;
            pending=index+step;
            return pages[pending].split(':').map(Number);
        },
        displayed(key){
            if(pending!==null&&pages[pending]===key)index=pending;
            else if(pages[index]!==key){
                pages.splice(index+1);
                pages.push(key);
                if(pages.length>17)pages.shift();
                index=pages.length-1;
            }
            pending=null;
        }
    };
}

// Use exactly the placeholders the safe renderer would put in the
// statement. No raw-text search, solution DOM, math installation or fetch.
function studyStatementTargets(doc,blocks){
    const fragment=doc.createDocumentFragment();
    mdBlocksDom(doc,fragment,blocks);
    return new Set([...fragment.querySelectorAll('[data-figure]')].map(n=>n.dataset.figure));
}

// The server still pins the entire bounded listing. This projection can only
// narrow the choices and never adds a file to the original study.
async function studyImageDecision(ref,paths){
    if(!paths.size)return null;
    const evidence=ref.imageEvidence;
    const unknown={imageComparison:'unknown',variant:null};
    if(!evidence?.valid||paths.size>60)return unknown;
    const slots=new Set(evidence.slots);
    let different=false,unverified=false,missing=false;
    for(const path of paths){
        const listed=Object.hasOwn(ref.figures,path);
        if(!listed){missing=true;if(!evidence.complete)continue;}
        if(listed&&ref.studyFigures[path]===ref.figures[path])continue;
        let known=false;
        try{known=slots.size>0&&slots.has(await studyImageSlot(ref.study.id,path));}
        catch{return unknown;}
        if(known)different=true;
        else if(listed)unverified=true;
    }
    if(!different&&!unverified)return missing&&!evidence.complete?{omitted:true}:null;
    return {imageComparison:different?'different':'unknown',
        variant:evidence.complete&&!missing?ref.variant:null};
}

async function studyOpen(doc,item,exam,review={},number){
    const route=number?'/api/workflow/board/open':'/api/workflow/published/open';
    const request={path:item.path,sha:item.sha,...(number?{number}:{})};
    const ref=await wfApi(number?route:'/api/workflow/study/open',request);
    if(ref.format!=='markdown')throw Error('Markdown expected');
    if(ref.imagesChanged){
        const parsed=studySections(ref.text);
        const paths=studyStatementTargets(doc,parsed.statement);
        const decision=await studyImageDecision(ref,paths);
        if(number&&decision?.variant)decision.variant=null;
        if(decision?.variant){
            try{
                const slots=await Promise.all([...paths].map(path=>studyImageSlot(ref.study.id,path)));
                const query={id:ref.study.id,expected:ref.study.revision,fingerprint:decision.variant.fingerprint,slots};
                decision.query=query;
                decision.matches=await wfApi('/api/workflow/study/matches',{...query,before:null});
            }catch(error){
                decision.lookupError=[404,409].includes(error.status)?'setChanged':'matchesFailed';
                if(!decision.query)decision.variant=null;
                else if(decision.lookupError==='setChanged')decision.lookupError='listChanged';
            }
        }
        if(decision?.imageComparison)return studyImageChoice(doc,{...ref,...decision},exam,review,route,request,parsed);
        return presentStudy(doc,{...ref,imagesChanged:false,variant:null,omitted:decision?.omitted},exam,review,route,request,null,parsed);
    }
    presentStudy(doc,ref,exam,review,route,request);
}

// Decide before opening an editor. The preview renders only the statement,
// has its own URL lifetime and never receives any private study fields.
function studyImageChoice(doc,ref,exam,review,route,request,parsed){
    const dialog=doc.createElement('dialog'),urls=new Map();
    let controller=new AbortController();
    const el=(tag,label)=>{const n=doc.createElement(tag);if(label)n.textContent=label;return n;};
    const action=(key,fn)=>{const b=el('button',studyWord(key));b.type='button';b.onclick=fn;return b;};
    dialog.className='study-dialog study-image-choice';
    const title=el('h2',studyWord('chooseImages')),head=el('header'),body=el('div'),choices=el('div');
    title.id='choice-'+crypto.randomUUID();dialog.setAttribute('aria-labelledby',title.id);
    const close=action('close',()=>dialog.close());
    head.append(title,close);choices.className='study-actions';
    const original=action('openOriginal',()=>{
        dialog.close();presentStudy(doc,ref,exam,review,route,request,null,parsed);
    });
    original.autofocus=true;choices.append(original);
    const status=el('p');status.setAttribute('role','status');
    body.append(el('p',studyWord(ref.imageComparison==='different'?'differentSet':'unknownSet')));
    if(ref.lookupError)status.textContent=studyWord(ref.lookupError);
    const preview=el('details'),article=el('article');
    article.className='md-preview';preview.append(el('summary',studyWord('previewSet')),article);
    if(ref.variant){
        const {fingerprint}=ref.variant;
        const matches=el('section'),rows=el('div'),pages=[null],disclosures=[];
        let query=ref.query,revision=ref.variant.revision,stale=false,busy=false,generation=0;
        const current=action(ref.variant.exists?'resumeSet':'startSet',()=>select(current));
        choices.append(current);
        const refresh=action('refreshList',()=>run(refresh,async valid=>{
            reset();
            const {id,slots}=query;
            const page=await wfApi('/api/workflow/study/matches',{id,slots,fingerprint,refresh:true});
            if(!valid())return;
            if(!page?.expected||!Array.isArray(page.items)||
                !(page.current===null||typeof page.current==='string'))throw Error('invalid list');
            query={...query,expected:page.expected};
            revision=page.current;
            current.textContent=studyWord(revision?'resumeSet':'startSet');
            pages.splice(1);
            showPage(page);
            stale=false;
            preview.hidden=false;
        }));
        refresh.className='study-refresh';
        const controls=()=>[original,current,...rows.querySelectorAll('button')];
        function reset(){
            stale=true;
            for(const hide of disclosures)hide(null);
            disclosures.length=0;
            rows.replaceChildren();
            for(const b of controls())b.disabled=true;
            preview.open=false;preview.hidden=true;
            controller.abort();controller=new AbortController();
            for(const url of urls.values())URL.revokeObjectURL(url);
            urls.clear();article.replaceChildren();
        }
        function changed(message){
            generation++;
            reset();
            status.textContent=studyWord(message);
            if(dialog.open&&!busy)refresh.focus();
        }
        async function run(button,task){
            if(busy||button.disabled||!button.isConnected||!dialog.open)return;
            busy=true;
            const token=generation,valid=()=>dialog.open&&token===generation;
            for(const b of controls())b.disabled=true;
            refresh.disabled=true;
            status.textContent=studyWord('loading');
            try{
                await task(valid);
                if(valid())status.textContent=button===refresh?studyWord('refreshed'):'';
            }catch(error){
                if(!valid())return;
                if([404,409].includes(error.status))changed(button===refresh?'setChanged':'listChanged');
                else status.textContent=studyWord('failed');
            }finally{
                busy=false;
                if(dialog.open){
                    refresh.disabled=false;
                    for(const b of controls())b.disabled=stale;
                    (stale?refresh:button!==refresh&&button.isConnected?button:rows.querySelector('button')||original).focus();
                }
            }
        }
        original.onclick=()=>select(original);
        function select(button,item){
            return run(button,async valid=>{
                const first=button===original;
                const result=first||item?await wfApi('/api/workflow/study/matches',first?
                    {...query,original:true}:{...query,match:item.fingerprint,revision:item.revision}
                ):{study:await wfApi('/api/workflow/study/variant',{
                    id:query.id,expected:query.expected,fingerprint,revision
                }),studyFigures:ref.figures};
                if(!valid())return;
                const {study,studyFigures}=result;
                if(!studyFigures||study.value.sha!==ref.sha||
                    (first?study.id!==query.id||study.revision!==query.expected:
                        study.value.figure_set!==(item?.fingerprint||fingerprint)||
                        (item||revision)&&study.revision!==(item?.revision||revision)))
                    throw Object.assign(Error('versionChanged'),{status:409});
                dialog.close();
                presentStudy(doc,{...ref,study,figures:first?ref.figures:studyFigures,studyFigures,
                    imagesChanged:first,matchedStatement:!!item},exam,first?review:{},route,request,null,parsed);
            });
        }
        let visible=new Set();
        function showPage(page){
            visible=new Set(page.items.map(item=>item.revision));
            for(const hide of disclosures)hide(null);
            disclosures.length=0;
            rows.replaceChildren();
            if(!page.items.length)rows.append(el('p',studyWord('noMatches')));
            for(const item of page.items){
                const date=new Date(item.updated).toLocaleString(lang==='el'?'el-GR':'en-GB',{hour12:false});
                const resume=action('resumeMatch',()=>select(resume,item));
                resume.className='study-match';
                const row=el('div'),code=item.fingerprint.slice(0,10),summary=el('span');
                row.className='study-match-row';
                resume.append(el('span',date),el('code',code));
                summary.id='progress-'+crypto.randomUUID();
                summary.className='study-progress-count';
                summary.setAttribute('aria-live','polite');
                const progress=action('myProgress',()=>{
                    if(!summary.hidden){display(null);return;}
                    return run(progress,async valid=>{
                        const result=await wfApi('/api/workflow/study/matches',{
                            ...query,progress:item.fingerprint,revision:item.revision
                        });
                        if(!valid()||!row.isConnected)return;
                        if(result.revision!==item.revision)throw Object.assign(Error('versionChanged'),{status:409});
                        if(!Number.isInteger(result.completed)||result.completed<0||result.completed>4096)
                            throw Error('invalid progress');
                        display(result.completed);
                    });
                });
                progress.className='study-progress';
                progress.setAttribute('aria-controls',summary.id);
                function display(count){
                    const visible=count!==null;
                    summary.hidden=!visible;
                    summary.textContent=visible?studyWord('historyDone',count):'';
                    progress.textContent=studyWord(visible?'hideProgress':'myProgress');
                    progress.setAttribute('aria-expanded',String(visible));
                    progress.setAttribute('aria-label',progress.textContent+' · '+code);
                }
                disclosures.push(display);
                display(null);
                row.append(resume,progress,summary);
                rows.append(row);
            }
            const nav=el('div');
            function link(key,before,advance){
                const b=action(key,()=>run(b,async valid=>{
                    const next=await wfApi('/api/workflow/study/matches',{...query,before});
                    if(!valid())return;
                    if(advance)pages.push(before);else pages.pop();
                    showPage(next);
                }));
                nav.append(b);
            }
            if(pages.length>1)link('newerVersions',pages.at(-2),false);
            if(page.next)link('olderVersions',page.next,true);
            if(nav.childElementCount)rows.append(nav);
        }
        original.autofocus=false;close.autofocus=true;
        matches.className='study-matches';
        matches.append(el('h3',studyWord('sameStatement')),el('p',studyWord('differentFiles')),refresh,status,rows);
        body.append(matches);
        if(ref.matches)showPage(ref.matches);
        else changed(ref.lookupError||'matchesFailed');
        // A notification can invalidate a pending read, never open a study.
        // On hosts without this API, each action still checks its revision.
        try{
            const edits=new BroadcastChannel('desmou-study-changed');
            edits.onmessage=({data})=>{
                if(dialog.open&&(data===query.expected||data===revision||visible.has(data)))
                    changed('listChanged');
            };
            dialog.addEventListener('close',()=>edits.close(),{once:true});
        }catch{/* No cross-window notification on this host. */}
        body.append(el('small',studyWord('currentImages')+' · '+fingerprint.slice(0,10)));
    }else if(!ref.lookupError)body.append(el('p',studyWord('partialSet')));
    preview.ontoggle=()=>{
        if(!preview.open||!dialog.open||article.hasChildNodes())return;
        const {statement}=parsed;
        if(!statement.length){article.textContent=studyWord('previewEmpty');return;}
        mdBlocksDom(doc,article,statement);mdMath(article);
        wfMarkdownFigures(article,ref.figures,route,request,controller.signal,urls);
    };
    dialog.addEventListener('close',()=>{
        controller.abort();for(const url of urls.values())URL.revokeObjectURL(url);dialog.remove();
    },{once:true});
    body.append(choices);
    if(!status.parentNode)body.append(status);
    body.append(preview);dialog.append(head,body);doc.body.append(dialog);dialog.showModal();
    if(ref.lookupError)body.querySelector('.study-refresh')?.focus();
}

function presentStudy(doc,ref,exam,review,route,request,onReturn,parsed=studySections(ref.text)){
    const dialog=doc.createElement('dialog');
    dialog.className='study-dialog';dialog.dataset.study='1';dialog.setAttribute('aria-label',parsed.title||ref.name);
    const el=(tag,text,cls)=>{const n=doc.createElement(tag);if(text)n.textContent=text;if(cls)n.className=cls;return n;};
    const act=(text,fn,cls)=>{const b=el('button',text,cls);b.type='button';b.onclick=fn;return b;};
    const render=(parent,blocks)=>{const a=el('div',null,'md-preview');mdBlocksDom(doc,a,blocks);parent.append(a);return a;};
    const controller=new AbortController(),urls=new Map();let snapshot=ref.study,pdf=null,alive=true,mathTimer=0;
    const editors=[];
    const attempt={expected:snapshot.revision,stored:snapshot.value.attempt||'',baseline:snapshot.value.attempt||''};
    const acceptSnapshot=(next,line)=>{
        snapshot=next;
        const saved=next.value.attempt||'';
        if(line==='attempt'||saved===attempt.stored){
            attempt.expected=next.revision;attempt.stored=saved;
        }
        update();
        for(const editor of editors){
            const text=next.value.notes.find(n=>n.line===editor.line)?.text||'';
            // Reading one conflicting step never authorizes overwriting another stale step.
            if(editor.line===line||text===editor.stored){editor.expected=next.revision;editor.stored=text;}
        }
    };
    const head=el('header'),names=el('div');names.append(el('small',studyWord('open')),el('h2',parsed.title||ref.name));
    const draft=el('textarea');
    draft.value=attempt.baseline;draft.rows=6;draft.maxLength=12000;draft.dataset.studyAttempt='1';
    const dirty=()=>draft.value!==attempt.baseline||editors.some(e=>e.input.value!==e.baseline);
    const pending=el('small',studyWord('pending'),'study-muted');
    pending.hidden=true;pending.setAttribute('role','status');names.append(pending);
    const warnExit=e=>{if(alive&&dirty()){e.preventDefault();e.returnValue=true;}};
    function guardDraft(){
        pending.hidden=!dirty();
        if(pending.hidden)doc.defaultView.removeEventListener('beforeunload',warnExit);
        else doc.defaultView.addEventListener('beforeunload',warnExit);
    }
    const requestClose=()=>{
        if(saving){draftStatus.textContent=studyWord('saving');return;}
        if(!dirty()||doc.defaultView.confirm(studyWord('discard'))){
            clearTimeout(autoTimer);dialog.close();
        }
    };
    dialog.addEventListener('cancel',e=>{e.preventDefault();requestClose();});
    // A focused editor may consume Escape without a native dialog cancel.
    // Use the same dirty/save guard as Close. Leave nested tools and IME alone.
    dialog.addEventListener('keydown',e=>{
        if(e.key!=='Escape'||e.defaultPrevented||e.isComposing||e.keyCode===229||
            e.altKey||e.ctrlKey||e.metaKey||e.shiftKey||!dialog.open)return;
        if(e.target!==draft&&!editors.some(editor=>editor.input===e.target))return;
        e.preventDefault();e.stopPropagation();
        if(!e.repeat)requestClose();
    });
    const close=act(studyWord('close'),requestClose);close.autofocus=true;head.append(names,close);
    const meta=el('details',null,'study-source');meta.append(el('summary',studyWord('source')),
        el('p',ref.repo+' · '+ref.path),el('code',ref.sha));
    if(snapshot.value.figure_set||ref.imagesChanged||onReturn&&Object.keys(ref.figurePins||{}).length)
        names.append(el('small',studySetLabel(snapshot.value),'study-set-label'));
    if(snapshot.value.figure_set)meta.append(el('code',snapshot.value.figure_set));
    if(review.stamp)meta.append(el('p',wfStampText(review.stamp)),el('code',review.stamp.line));
    else meta.append(el('p',studyWord('unreviewed')));
    const studyRef=ref.studyFigures?{...ref,figures:ref.studyFigures}:ref;
    meta.append(act(studyWord('raw'),()=>wfMarkdownReader(doc,studyRef,route,request)));
    const content=el('div',null,'study-content'),statement=el('section',null,'study-statement');
    statement.append(el('h3',studyWord('statement')));
    if(parsed.statement.length)render(statement,parsed.statement);
    else statement.append(el('p',studyWord('missing'),'study-muted'));
    if(ref.matchedStatement)statement.append(el('p',studyWord('matchHelp'),'study-muted'));
    if(ref.omitted)statement.append(el('p',studyWord('omittedSet'),'study-muted'));
    if(!onReturn&&ref.imagesChanged)
        statement.append(el('p',studyWord('changedImages'),'study-muted'));
    if(exam?.statement||onReturn){
        // Keep only an element reference while the dialog is alive. Never reveal
        // a hidden solution to get back to a note. The draft is always reachable.
        let writing=draft;
        dialog.addEventListener('focusin',e=>{
            if(e.target===draft||e.target.matches('[data-study-note]'))writing=e.target;
        });
        const chooser=el('details',null,'study-statement-picker'),status=el('p');
        status.setAttribute('role','status');
        const file=el('input');file.type='file';file.accept='.pdf,application/pdf';file.hidden=true;
        const pick=act(studyWord('pickPdf'),()=>file.click());
        const load=act(studyWord(onReturn?'cachedPdf':'pdf'),()=>openPdf(),onReturn?'study-pdf-cache':'study-pdf-open');
        if(onReturn){
            chooser.append(el('summary',studyWord('savedPdf')),el('p',studyWord('localPdfHelp')),load,pick,file,status);
            file.onchange=()=>{
                const chosen=file.files[0];file.value='';
                if(chosen)openPdf(chosen);
            };
            statement.append(chooser);
        }else statement.append(load);

        async function openPdf(chosen){
            if(load.disabled||pdf||!alive)return;
            load.disabled=pick.disabled=true;
            if(onReturn)status.textContent=studyWord('loading');
            else load.textContent=studyWord('loading');
            const current=()=>alive&&dialog.open;
            try{
                let pinned,mark;
                if(onReturn){
                    const request={id:snapshot.id,expected:snapshot.revision};
                    const result=chosen?await studyStatementFile(chosen,request,current):
                        await wfApi('/api/workflow/study/statement',request);
                    if(result?.lease){
                        const release=()=>wfApi('/api/workflow/study/release',{lease:result.lease}).catch(()=>{});
                        if(!current()){release();return;}
                        dialog.addEventListener('close',release,{once:true});
                    }
                    if(!current())return;
                    pinned={file:result.file,name:result.name};
                    mark=result.mark;
                }else{
                    const s=exam.statement,req={path:s.path,sha:s.sha};
                    // A submission may use a published statement.
                    const statementRoute=exam.statementNumber?'/api/workflow/board/open':'/api/workflow/published/open';
                    if(exam.statementNumber)req.number=exam.statementNumber;
                    pinned=await wfApi(statementRoute,req);
                    if(!current())return;
                }
                const key={id:snapshot.id,file:pinned.file};
                const read=()=>wfApi('/api/workflow/study/page',key);
                if(!onReturn)mark=await read().catch(()=>null);
                if(!current())return;
                const view={id:'study-'+crypto.randomUUID(),kind:'document',ref:pinned,
                    page:mark?.value?.page??1,zoom:mark?.value?.zoom??90};
                const bar=el('div',null,'study-actions'),info=el('p');
                info.setAttribute('role','status');
                const label=()=>mark?.value?studyWord('place',mark.value.page,mark.value.zoom):studyWord('noPlace');
                const set=act(studyWord('bookmark'),()=>change({page:view.page,zoom:view.zoom}));
                const clear=act(studyWord('forget'),()=>change(null));
                const refresh=act(studyWord('refreshPage'),()=>change());
                const jump=act(studyWord('jumpPage'),()=>{
                    if(!alive||busy||!mark?.value)return;
                    pdf.pdfGoto(mark.value.page,mark.value.zoom);
                    pdf.querySelector('[data-pdf=page]').focus();
                });
                const positions=studyPositions();
                let busy=false;
                function travel(direction){
                    if(!alive||!pdf.dataset.pdfReady)return;
                    const target=positions.request(direction);
                    if(!target)return;
                    pdf.pdfGoto(...target);
                    pdf.querySelector('[data-pdf=page]').focus();
                }
                const back=act(studyWord('pdfBack'),()=>travel(-1));
                const forward=act(studyWord('pdfForward'),()=>travel(1));
                const write=act(studyWord('writeFocus'),()=>{
                    if(writing!==draft&&(area.hidden||!writing.closest('details').open))writing=draft;
                    if(writing===draft)scratch.open=true;
                    writing.focus();
                    writing.scrollIntoView({block:'center'});
                });
                const toPdf=act(studyWord('pdfFocus'),()=>{
                    const viewport=pdf.querySelector('.pdf-viewport');
                    viewport.focus();viewport.scrollIntoView({block:'center'});
                });
                function controls(){
                    const ready=pdf.dataset.pdfReady;
                    if(ready)positions.displayed(ready);
                    back.disabled=!ready||!positions.can(-1);
                    forward.disabled=!ready||!positions.can(1);
                    set.disabled=busy||!mark||pdf.dataset.pdfReady!==view.page+':'+view.zoom;
                    refresh.disabled=busy;
                    jump.hidden=clear.hidden=!mark?.value;
                    jump.disabled=busy||!mark?.value||pdf.dataset.pdfReady===mark.value.page+':'+mark.value.zoom;
                    clear.disabled=busy;
                }
                async function change(value){
                    if(!alive||busy||(value!==undefined&&!mark))return;
                    busy=true;controls();
                    info.textContent=studyWord('draftLoading');
                    try{
                        mark=value===undefined?await read():
                            await wfApi('/api/workflow/study/page',{...key,expected:mark.revision,value});
                        if(alive)info.textContent=label();
                    }catch(error){
                        if(!alive)return;
                        // A failed write may have reached disk. Re-read before another write.
                        mark=error.status===409?await read().catch(()=>null):null;
                        if(alive)info.textContent=mark?studyWord('moved')+' '+label():studyWord('bookmarkError');
                    }finally{busy=false;if(alive)controls();}
                }
                info.textContent=mark?label():studyWord('bookmarkError');
                bar.classList.add('study-bookmark');
                bar.append(info);
                const labels=studyWord('markActions');
                [set,jump,refresh,clear].forEach((button,index)=>{
                    button.title=button.textContent;
                    button.setAttribute('aria-label',button.title);
                    button.textContent=labels[index];
                    bar.append(button);
                });
                bar.append(back,forward,write);
                pdf=el('section',null,'study-pdf');statement.append(bar,pdf);
                toPdf.className='study-to-pdf';
                solution.prepend(toPdf);
                pdfPanel(pdf,view,controls);
                const viewport=pdf.querySelector('.pdf-viewport');
                viewport.setAttribute('role','region');
                viewport.setAttribute('aria-label',studyWord('statement')+' PDF');
                // Compact controls still expose the full translated names to assistive technology.
                for(const [key,symbol] of Object.entries({prev:'←',next:'→',out:'−',in:'+'})){
                    const control=pdf.querySelector('[data-pdf='+key+']');
                    control.title=control.textContent;control.setAttribute('aria-label',control.title);
                    control.textContent=symbol;
                }
                const zoom=pdf.querySelector('[data-pdf=zoom]');
                zoom.after(el('span','%','study-percent'));
                controls();load.remove();chooser.remove();
                pdf.querySelector('[data-pdf=page]')?.focus({preventScroll:true});
            }catch(error){
                if(!current())return;
                load.disabled=pick.disabled=false;
                if(!onReturn){load.textContent=studyWord('pdfFailed')+' '+studyWord('pdf');return;}
                const reason=error.status===422?'noCachedPdf':error.status===409?'pdfStale':
                    ['pdfSize','noPdfMark','pdfStale'].includes(error.message)?error.message:'pdfFailed';
                status.textContent=studyWord(reason);
                (chosen?pick:load).focus({preventScroll:true});
            }
        }
    }
    // Keep an independent expected revision. Reading another step cannot silently
    // authorize replacement of a draft that changed in a different window.
    const scratch=el('details',null,'study-attempt'),guide=el('details'),labelDraft=el('label','Markdown');
    guide.append(el('summary',studyWord('syntax')),el('p',studyWord('examples')));
    labelDraft.append(draft);
    const draftStatus=el('p',null,'study-note-status'),draftPreview=el('div',null,'study-draft-preview');
    draftStatus.setAttribute('role','status');
    let previewTimer=0,saving=false,autoTimer=0;
    const auto=el('input'),autoLabel=el('label',null,'study-autosave');
    auto.type='checkbox';auto.dataset.studyAutosave='1';
    autoLabel.append(auto,studyWord('autosave'));
    const autoHint=el('small',studyWord('autoHint'),'study-muted');
    autoHint.hidden=true;
    function scheduleDraft(){
        clearTimeout(autoTimer);
        autoHint.hidden=!auto.checked;
        // Never autosave an empty answer or authorize a replacement after a conflict.
        if(!alive||saving||!auto.checked||!readDraft.hidden||!draft.value.trim()||draft.value===attempt.baseline)return;
        autoTimer=setTimeout(()=>{if(alive&&auto.checked&&!saveDraft.disabled)saveDraft.click();},1200);
    }
    auto.onchange=scheduleDraft;
    function previewDraft(){
        clearTimeout(previewTimer);
        draftPreview.replaceChildren();
        if(!alive||!preview.open||!draft.value.trim())return;
        const box=render(draftPreview,mdParse(draft.value));
        mdMath(box).catch(()=>{if(alive&&box.isConnected)box.prepend(el('p',studyWord('mathMissing'),'study-muted'));});
    }
    const preview=el('details');
    preview.append(el('summary',studyWord('preview')),draftPreview);
    preview.ontoggle=previewDraft;
    const saveDraft=act(studyWord('attemptSave'),async()=>{
        const text=draft.value;
        clearTimeout(autoTimer);
        saving=true;saveDraft.disabled=true;
        draftStatus.textContent=studyWord('saving');
        try{
            const next=await wfApi('/api/workflow/study/attempt',{id:snapshot.id,expected:attempt.expected,text});
            if(!alive)return;
            acceptSnapshot(next,'attempt');
            attempt.baseline=next.value.attempt||'';
            if(draft.value===text)draft.value=attempt.baseline;
            guardDraft();
            draftChoice.reset();
            auto.disabled=false;
            tryFirst.textContent=studyWord(attempt.baseline?'continueDraft':'tryFirst');
            draftStatus.textContent=studyWord(attempt.baseline===draft.value?'saved':'pending');
        }catch(e){
            if(!alive)return;
            const automatic=auto.checked;
            auto.checked=false;
            if(e.status===409){
                auto.disabled=true;draftChoice.again('attemptConflict');
            }else if(!draftChoice.use.hidden)draftChoice.again('failed');
            else draftStatus.textContent=automatic?studyWord('saveFailed'):wfTr(e.message);
        }finally{
            saving=false;
            if(alive){
                saveDraft.disabled=!readDraft.hidden||draft.value===attempt.baseline;
                scheduleDraft();
            }
        }
    });
    // A comparison authorizes only this field. Applying it is a second, read-only
    // action pinned to the displayed revision. Never replace edits made during I/O.
    function conflictReader(field,state,input,save,status){
        const isDraft=field==='attempt',normal=studyWord(isDraft?'attemptSave':'save');
        const read=expected=>wfApi('/api/workflow/study/read',{id:snapshot.id,field,
            ...(expected===undefined?{}:{expected})});
        let reviewed=null,edits=0;
        input.addEventListener('input',()=>{edits++;});
        const compare=act(studyWord(isDraft?'attemptReview':'latest'),async()=>{
            compare.disabled=true;
            try{
                const current=await read();
                if(!alive||!dialog.open)return;
                reviewed=current.revision;
                state.expected=reviewed;
                state.stored=state.baseline=current.text;
                guardDraft();
                status.replaceChildren(el('strong',studyWord(isDraft?'attemptReview':'review')),
                    el('pre',current.text||studyWord(isDraft?'emptyAttempt':'emptyNote')));
                save.textContent=studyWord(isDraft?'attemptRetry':'retry');
                save.disabled=false;compare.hidden=true;
                use.textContent=studyWord(current.text?'useSaved':'useEmpty');
                use.hidden=false;
                if(doc.activeElement===compare||doc.activeElement===doc.body||doc.activeElement===dialog)use.focus();
            }catch{if(alive)status.textContent=studyWord('failed');}
            finally{compare.disabled=false;}
        });
        const use=act('',async()=>{
            if(!reviewed||use.disabled||save.disabled)return;
            if(input.value!==state.stored&&!doc.defaultView.confirm(studyWord('discardField')))return;
            const start=edits;
            use.disabled=save.disabled=true;
            try{
                const current=await read(reviewed);
                if(!alive||!dialog.open)return;
                if(edits!==start){again('editedField');return;}
                input.value=state.stored=state.baseline=current.text;
                state.expected=current.revision;
                reset();guardDraft();
                if(isDraft){
                    auto.checked=false;auto.disabled=false;save.disabled=true;
                    tryFirst.textContent=studyWord(current.text?'continueDraft':'tryFirst');
                    previewDraft();
                }else{save.disabled=false;findNotes();}
                status.textContent=studyWord('recoveredField');
                input.focus();
            }catch(e){
                if(alive)again(e.status===409?(isDraft?'attemptConflict':'conflict'):'failed');
            }finally{use.disabled=false;}
        });
        function again(message){
            reset();save.disabled=true;compare.hidden=false;
            status.textContent=studyWord(message);
            if(doc.activeElement!==input)compare.focus();
        }
        function reset(){
            reviewed=null;compare.hidden=use.hidden=true;save.textContent=normal;
        }
        reset();
        return {compare,use,reset,again};
    }
    const draftChoice=conflictReader('attempt',attempt,draft,saveDraft,draftStatus);
    const readDraft=draftChoice.compare;
    saveDraft.disabled=true;
    let draftEdits=0;
    draft.oninput=()=>{
        draftEdits++;
        guardDraft();scheduleDraft();
        if(readDraft.hidden&&draftChoice.use.hidden&&!saving){
            saveDraft.disabled=draft.value===attempt.baseline;
            if(saveDraft.textContent===studyWord('attemptSave'))draftStatus.textContent='';
        }
        clearTimeout(previewTimer);
        if(preview.open)previewTimer=setTimeout(previewDraft,180);
    };
    draft.onkeydown=e=>{
        if(!e.isComposing&&e.keyCode!==229&&!e.altKey&&!e.shiftKey&&(e.ctrlKey||e.metaKey)&&e.key.toLowerCase()==='s'){
            e.preventDefault();e.stopPropagation();
            if(!e.repeat&&!saveDraft.disabled&&draftChoice.use.hidden)saveDraft.click();
        }
    };
    scratch.append(el('summary',studyWord('attempt')),el('p',studyWord('hint'),'study-private'),labelDraft,
        saveDraft,readDraft,autoLabel,autoHint,draftStatus,draftChoice.use,preview,guide);
    // Give the student a direct keyboard path into a private attempt,
    // with an explicit choice to reveal the published answer independently.
    const tryFirst=act(studyWord(attempt.baseline?'continueDraft':'tryFirst'),()=>{
        scratch.open=true;
        draft.focus();
        draft.scrollIntoView({block:'nearest'});
    },'study-try');
    statement.append(tryFirst);
    const solution=el('section',null,'study-solution');solution.append(scratch,el('h3',studyWord('solution')));
    const area=el('div');area.dataset.studySteps='1';area.hidden=true;
    const progress=el('p',null,'study-muted');progress.setAttribute('aria-live','polite');
    const details=[],completed=el('p',null,'study-muted'),notice=el('p',null,'study-muted');
    completed.setAttribute('aria-live','polite');notice.setAttribute('aria-live','polite');
    function jump(editor){
        if(!editor)return;
        editor.d.open=true;
        const summary=editor.d.querySelector('summary');
        summary.focus();summary.scrollIntoView({block:'center'});
    }
    const resume=act(studyWord('resume'),()=>jump(editors.find(e=>!e.box.checked)));
    const search=el('input'),hits=el('div',null,'study-actions');
    search.type='search';search.placeholder=studyWord('search');search.setAttribute('aria-label',search.placeholder);
    const include=el('input'),scope=el('label',studyWord('findStep'));
    include.type='checkbox';scope.prepend(include);include.onchange=findNotes;
    function findNotes(){
        hits.replaceChildren();
        const q=wfNorm(search.value.trim());
        if(!q)return;
        for(const e of editors){
            const note=wfNorm(e.input.value).includes(q);
            if(note||(include.checked&&e.words.includes(q)))
                hits.append(act(e.title,()=>{jump(e);if(note)e.input.focus();}));
        }
        if(!hits.childElementCount)hits.textContent=studyWord('notes',0);
    }
    search.oninput=findNotes;
    const update=()=>{
        progress.textContent=studyWord('progress',details.filter(d=>d.open).length,details.length);
        const done=new Set(snapshot.value.done||[]);
        for(const e of editors)e.box.checked=done.has(e.line);
        const n=editors.filter(e=>e.box.checked).length;
        completed.textContent=studyWord('count',n,details.length);resume.disabled=n===details.length;
    };
    const actions=el('div',null,'study-actions');actions.append(act(studyWord('next'),()=>{const next=details.find(d=>!d.open);if(next)next.open=true;update();}),
        act(studyWord('all'),()=>{for(const d of details)d.open=true;update();}),progress,resume,completed,search,scope);area.append(actions,hits,notice);
    for(const [i,step] of parsed.steps.entries()){
        const d=el('details',null,'study-step');d.dataset.studyStep=String(step.line);details.push(d);d.ontoggle=update;
        const title=step.title||studyWord('step')+' '+(i+1);d.append(el('summary',title));
        const stepBody=el('div',null,'study-step-body');
        render(stepBody,step.blocks[0]?.t==='h'?step.blocks.slice(1):step.blocks);
        const notes=el('div',null,'study-notes'),label=el('label',studyWord('note'));
        const input=el('textarea');input.maxLength=4000;input.rows=3;input.dataset.studyNote=String(step.line);
        input.value=snapshot.value.notes.find(n=>n.line===step.line)?.text||'';label.append(input);
        const box=el('input'),mark=el('label',studyWord('done'));
        box.type='checkbox';box.dataset.studyComplete=String(step.line);mark.prepend(box);stepBody.append(mark);
        const editor={line:step.line,expected:snapshot.revision,stored:input.value,baseline:input.value,input,d,title,box};
        editor.words=wfNorm(title+' '+stepBody.querySelector('.md-preview').textContent);
        editors.push(editor);
        input.oninput=()=>{guardDraft();findNotes();if(refresh.hidden&&choice.use.hidden)status.textContent='';};
        input.addEventListener('keydown',e=>{
            if(!e.isComposing&&e.keyCode!==229&&!e.altKey&&!e.shiftKey&&(e.ctrlKey||e.metaKey)&&e.key.toLowerCase()==='s'){
                e.preventDefault();e.stopPropagation();
                if(!e.repeat&&!save.disabled&&refresh.hidden&&choice.use.hidden&&input.value!==editor.baseline)save.click();
            }
        });
        d.querySelector('summary').addEventListener('keydown',e=>{
            if(e.ctrlKey||e.metaKey||e.shiftKey||e.altKey)return;
            const target={ArrowDown:i+1,ArrowUp:i-1,Home:0,End:editors.length-1}[e.key];
            if(!Number.isInteger(target))return;
            e.preventDefault();e.stopPropagation();
            editors[target]?.d.querySelector('summary').focus();
        });
        box.onchange=async()=>{
            const done=box.checked;
            notice.textContent='';box.disabled=true;
            try{
                const next=await wfApi('/api/workflow/study/note',{id:snapshot.id,expected:snapshot.revision,line:step.line,done});
                if(alive)acceptSnapshot(next,null);
            }catch(e){
                if(!alive)return;
                if(e.status===409){
                    try{
                        const latest=await wfApi('/api/workflow/study/read',{id:snapshot.id,field:'done'});
                        if(!alive)return;
                        snapshot.revision=latest.revision;snapshot.value.done=latest.done;
                    }catch{notice.textContent=studyWord('failed');return;}
                    notice.textContent=studyWord('changed');
                }else notice.textContent=wfTr(e.message);
            }finally{if(alive){box.disabled=false;update();}}
        };
        const status=el('p',null,'study-note-status');status.setAttribute('role','status');
        const save=act(studyWord('save'),async()=>{
            save.disabled=true;
            try{const text=input.value;const saved=await wfApi('/api/workflow/study/note',{id:snapshot.id,expected:editor.expected,line:step.line,text});
                if(!alive)return;
                acceptSnapshot(saved,step.line);editor.baseline=editor.stored;
                if(input.value===text)input.value=editor.baseline;
                choice.reset();guardDraft();findNotes();
                status.textContent=studyWord(input.value===editor.baseline?'saved':'pending');
            }catch(e){
                if(!alive)return;
                if(e.status===409)choice.again('conflict');
                else if(!choice.use.hidden)choice.again('failed');
                else status.textContent=wfTr(e.message);
            }
            finally{if(alive&&refresh.hidden)save.disabled=false;}
        });
        const choice=conflictReader(step.line,editor,input,save,status);
        const refresh=choice.compare;
        notes.append(label,el('small',studyWord('line')+' '+step.line),save,refresh,status,choice.use);
        stepBody.append(notes);d.append(stepBody);area.append(d);
    }
    if(!parsed.steps.length)area.append(el('p',studyWord('empty')));
    let statementImages,requestedSolution=false;
    const reveal=act(studyWord('reveal'),()=>{
        area.hidden=!area.hidden;
        reveal.textContent=studyWord(area.hidden?'reveal':'hide');
        reveal.setAttribute('aria-expanded',String(!area.hidden));
        if(!area.hidden&&!requestedSolution&&!onReturn){
            requestedSolution=true;
            // A shared image may still be loading above. Reuse its URL.
            statementImages.then(()=>{
                if(alive&&!area.hidden)wfMarkdownFigures(area,studyRef.figures,route,request,controller.signal,urls);
                else requestedSolution=false;
            });
        }
        if(!area.hidden&&!details.some(d=>d.open)&&details[0])details[0].open=true;
        update();
    },'study-reveal');
    reveal.setAttribute('aria-expanded','false');reveal.dataset.studyReveal='1';solution.append(reveal,area,el('p',studyWord('private'),'study-private'));
    async function bring(version,current){
        // Keep both heads pinned. Copy only into an unchanged editor, never
        // change its expected revision, and never write as a side effect.
        const clean=()=>!saving&&draft.value===attempt.baseline&&readDraft.hidden&&draftChoice.use.hidden;
        if(!clean())return 'needClean';
        if(!doc.defaultView.confirm(studyWord('confirmBring',studySourceLabel({...version,sha:version.sha.slice(0,10)}),
            studySourceLabel({...snapshot.value,sha:ref.sha.slice(0,10)}))))return;
        const expected=attempt.expected,start=draftEdits;
        const source=await wfApi('/api/workflow/study/draft',{id:version.id,expected:version.revision});
        if(!current())return;
        await wfApi('/api/workflow/study/read',{id:snapshot.id,field:'attempt',expected});
        if(!current())return;
        if(start!==draftEdits||expected!==attempt.expected||!clean())return 'needClean';
        if(source.text===draft.value)return 'identical';
        auto.checked=false;clearTimeout(autoTimer);
        scratch.open=true;draft.value=source.text;
        draft.dispatchEvent(new doc.defaultView.Event('input',{bubbles:true}));
        draftStatus.textContent=studyWord('copiedDraft');
        history.open=false;draft.focus();draft.scrollIntoView({block:'center'});
    }
    const history=studyHistory(doc,dialog,snapshot.id,el,act,{repo:ref.repo,path:ref.path,sha:ref.sha},{bring});
    content.append(statement,solution);
    dialog.append(head,meta);
    if(onReturn){
        dialog.append(el('p',studyWord('localSource'),'study-local-source'));
        dialog.addEventListener('close',()=>onReturn(snapshot.revision!==ref.study.revision),{once:true});
    }
    dialog.append(content,history);
    if(review.comments?.length){const feedback=el('section',null,'study-feedback');feedback.append(el('h3',studyWord('feedback')),wfBoardComments(review.comments,'study:'+ref.sha));dialog.append(feedback);}
    dialog.addEventListener('close',()=>{alive=false;doc.defaultView.removeEventListener('beforeunload',warnExit);clearTimeout(autoTimer);clearTimeout(mathTimer);clearTimeout(previewTimer);controller.abort();pdf?.cleanup?.();for(const url of urls.values())URL.revokeObjectURL(url);dialog.remove();},{once:true});
    doc.body.append(dialog);dialog.showModal();update();
    mdMath(dialog).then(result=>{
        if(!alive||result.katex||!result.math)return;
        const notice=el('div',null,'study-math-notice'),message=el('span',studyWord('mathMissing'));
        const install=act(studyWord('mathInstall'),async()=>{
            install.disabled=true;message.textContent=studyWord('installing');const deadline=Date.now()+120000;
            const poll=async()=>{
                try{const state=await api('/api/tex');if(!alive)return;
                    if(state.assets?.katex?.installed){mdKatexPromise=null;for(const e of dialog.querySelectorAll('.md-raw'))e.classList.remove('md-raw');await mdMath(dialog);notice.remove();return;}
                    if(state.assets?.job?.state==='failed'||Date.now()>deadline)throw Error('install');
                    mathTimer=setTimeout(poll,700);
                }catch{if(alive){install.disabled=false;message.textContent=studyWord('mathFailed');}}
            };
            try{await api('/api/assets/install',{});if(alive)poll();}catch{if(alive){install.disabled=false;message.textContent=studyWord('mathFailed');}}
        });
        notice.append(message);
        if(typeof runJob==='function')notice.append(install);
        meta.after(notice);
    });
    if(onReturn)studyImagePicker(dialog,statement,ref,el,act,controller.signal,urls);
    else statementImages=wfMarkdownFigures(statement,studyRef.figures,route,request,controller.signal,urls);
}
