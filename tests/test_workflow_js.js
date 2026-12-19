'use strict';
// Contract test of web/workflow.js without a browser (T008/T009, USER D135): the default exam
// folder, the warning texts, the review summary and the words. Not browser or end-to-end acceptance.
const assert = require('node:assert/strict'), fs = require('node:fs'), vm = require('node:vm'), path = require('node:path');
const web = (f) => fs.readFileSync(path.join(__dirname, '../web', f), 'utf8');
const context = vm.createContext({ console, lang: 'el', JSON, Math, Number, Set, Map, Object, Array, String, RegExp, Date, data: { courses: [] },
  orgCourseKey: (id) => ({ key: id === 'c1' ? '3ο_Εξάμηνο/Σήματα_και_Συστήματα' : '9ο_Εξάμηνο/Άλλο', created: id !== 'c1' }) });
vm.runInContext(web('workflow.js'), context);
const run = (code) => vm.runInContext(code, context);
let checks = 0;
const eq = (a, b, m) => { assert.deepEqual(JSON.parse(JSON.stringify(a)), b, m); checks++; };

// The exam folder: the statement's folder wins, else course key/year/period, else nothing.
eq(run(`wfDefaultFolder({statement: {path: '1o_Εξάμηνο/Γραμμική_Άλγεβρα/2025/KΑΝ/thema.pdf', blob: 'a'}, course_id: 'c1', year: '2024', period: 'ΕΠΑΝ'})`), '1o_Εξάμηνο/Γραμμική_Άλγεβρα/2025/KΑΝ', 'statement folder');
eq(run(`wfDefaultFolder({statement: null, course_id: 'c1', year: '2024', period: 'ΕΠΑΝ'})`), '3ο_Εξάμηνο/Σήματα_και_Συστήματα/2024/ΕΠΑΝ', 'course/year/period');
eq(run(`wfDefaultFolder({statement: {sha256: 'x', name: 'a.pdf'}, course_id: 'c1', year: '?', period: 'ΚΑΝ'})`), '', 'unknown year: the person types it');
eq(run(`wfDefaultFolder(undefined)`), '', 'no document');
context.data.folders = [{ path: '3ο_Εξάμηνο/Σήματα/2025/KΑΝ', course_id: 'c1', year: 2025, period: 'regular-unspecified', raw_period: 'KΑΝ' }];
eq(run(`wfDefaultFolder({course_id: 'c1', year: '2025', period: 'regular-unspecified'})`), '3ο_Εξάμηνο/Σήματα/2025/KΑΝ', 'use the catalogue exam folder as written');
context.ORG_PERIOD_RAW = { 'regular-unspecified': 'ΚΑΝ', resit: 'ΕΠΑΝ' };
eq(run(`wfDefaultFolder({course_id: 'c1', year: '2025', period: 'resit'})`), '3ο_Εξάμηνο/Σήματα_και_Συστήματα/2025/ΕΠΑΝ', 'use the Mplas period for a new folder');
// Warnings with and without a file name; unknown words fall back to the key.
eq(run(`wfWarning('ai_unchecked:main.md')`), 'Μη ελεγμένο κείμενο AI στο main.md: έλεγξέ το ή αφαίρεσε τη σημείωση.', 'warning with file');
eq(run(`wfWarning('cover_names')`), 'Το εξώφυλλο έχει ονόματα: γίνονται δημόσια.', 'warning without file');
for (const w of ['pdf_stale', 'ai_unchecked', 'email', 'local_path', 'cover_names', 'pdf_author', 'statement_private', 'no_statement', 'skipped'])
  for (const l of ['el', 'en']) { context.lang = l; assert.ok(run(`wfWarning(${JSON.stringify(w + ':x')})`).length > 8, w); checks++; }
context.lang = 'el';
// Every Greek word has an English one and the reverse.
eq(Object.keys(run('wfWords.el')).filter((k) => !(k in run('wfWords.en'))), [], 'el ⊆ en');
eq(Object.keys(run('wfWords.en')).filter((k) => !(k in run('wfWords.el')) && run('wfWords.en')[k] !== ''), [], 'en ⊆ el');
// The summary of an evaluation (desmou.workflow.model.evaluate).
const e = { state: 'IN_REVIEW', reviewers: ['RevA'], required_reviews: 2, coordinator: null, stale: [{ login: 'RevB' }], blocking: [], objections: [{ login: 'X' }] };
eq(run(`wfSummary(${JSON.stringify(e)})`), 'Ελεγκτές 1/2 (@RevA) · Συντονιστής: λείπει · ενέκρινε παλιότερη έκδοση: @RevB · ενστάσεις (όχι ελεγκτές): @X', 'summary');
context.lang = 'en';
eq(run(`wfSummary(${JSON.stringify({ ...e, reviewers: ['A', 'B'], coordinator: 'C', stale: [], objections: [] })})`), 'Reviewers 2/2 (@A, @B) · Coordinator: @C ✓', 'summary en');
// Every refusal text of the backend has a Greek rendering (R12).
context.lang = 'el';
const py = ['desmou/workflow/package.py', 'desmou/api/workflow.py', 'desmou/workflow/key.py', 'desmou/workflow/auth.py'].map((f) => fs.readFileSync(path.join(__dirname, '..', f), 'utf8')).join('\n');
const samples = ['no PDF: compile the LaTeX document or choose the PDF you printed (Print / PDF)', 'choose the exam folder of the repository (e.g. 3ο_Εξάμηνο/Σήματα_και_Συστήματα/2025/ΚΑΝ)',
  'file name not allowed in the repository: a<b>.md (letters, digits, spaces, _ - . ( ) only)', 'sign in to GitHub first', 'no write access to the repository (accept the invitation first)',
  'the files changed since "Prepare"; look at the preview again', 'no key', '1 independent reviewer approval(s) of this revision missing', 'published (merged)',
  'coordinator approval of abc1234 by Coord', 'the key does not match the approved revision on GitHub (changed after the key, or another pull request)',
  // sign-in refusals (D152): the start and the poll of the device code
  'the App has no device flow (owner: enable it)', 'wrong client ID', 'GitHub refused the sign-in (bad_verification_code)', 'the code expired; start again',
  // the sandbox files form (step 4): the roles file's refusals and the kit's own (D171)
  'the roles file names no coordinator', 'the roles file names fewer reviewers than it requires', 'the reviewers must be at least 2 people other than the coordinator', 'invalid roles file'];
for (const x of samples) { const el = run(`wfTr(${JSON.stringify(x)})`); assert.notEqual(el, x, x); assert.ok(/[α-ω]/i.test(el), x); checks++; }
for (const m of py.matchAll(/(?:Problem\(\d{3}, |problems\.append\(|report\['reason'\] = |ValueError\(|return \d{3}, |return '(?:expired|error)', )'([^'%]{6,})'/g)) {
  const text = m[1]; if (/^invalid |^unsafe |^unexpected |^another |^no such|^short|^no browser|^credential /.test(text)) continue;  // internal, never shown (a ValueError is a bare 400)
  assert.notEqual(run(`wfTr(${JSON.stringify(text)})`), text, 'no Greek rendering: ' + text); checks++;
}
eq(run(`wfTr('the reviewers must be at least 3 people other than the coordinator')`), 'Οι ελεγκτές πρέπει να είναι τουλάχιστον 3 άτομα εκτός από τον συντονιστή (ο συντονιστής δεν μετρά και ως ελεγκτής)', 'the number is kept');
// The owner's guide says what step 4 needs first and what to send after step 8, in both languages (D171).
for (const l of ['el', 'en']) {
  const w = run(`wfWords.${l}`);
  assert.ok(w.s0.includes('.desmou/roles.json') && w.s4.includes(l === 'el' ? 'ο συντονιστής δεν μετρά' : 'a coordinator never counts'), l + ' s0/s4'); checks++;
  assert.ok(w.after.includes('sandbox_readback --pull') && !/github_pat_|ghp_/.test(w.after), l + ' after'); checks++;
  assert.ok(w.s5.includes('Bypass list') && w.s5.includes('Import'), l + ' s5'); checks++;
}
// D387 (slice G1): the steps of sending through the person's own fork, in both languages, and the names kept in the Greek reasons.
for (const l of ['el', 'en']) {
  const w = run(`wfWords.${l}`);
  for (const k of ['appName', 'routeTitle', 'routeWhy', 'rs1', 'rs1h', 'rs1b', 'rs2', 'rs2h', 'rs2b', 'rs3', 'noAppName', 'routeReady', 'checkAgain', 'viaFork']) { assert.ok(typeof w[k] === 'string' && w[k].length > 3, l + ' ' + k); checks++; }
  assert.ok(w.routeReady.includes('{n}') && w.viaFork.includes('{n}'), l + ' fork name placeholder'); checks++;
  assert.ok(w.rs1h.includes('Create fork') && w.rs2h.includes('Install'), l + ' the words on the GitHub pages stay as GitHub writes them'); checks++;
}
eq(run(`wfTr('make your own fork of Org/Sandbox on GitHub, then send again')`), 'Φτιάξε πρώτα το δικό σου fork του Org/Sandbox στο GitHub και μετά ξαναπάτα την αποστολή', 'fork missing');
eq(run(`wfTr('install the GitHub App on your fork Newbie/Sandbox, then send again')`), 'Εγκατάστησε το GitHub App στο fork σου Newbie/Sandbox και μετά ξαναπάτα την αποστολή', 'App missing on the fork');
eq(run(`wfFromFork({head_repo: 'Newbie/Sandbox'}, {config: {repo: 'Org/Sandbox'}})`), ' · από το fork Newbie/Sandbox', 'a head in a fork is said');
eq(run(`wfFromFork({head_repo: 'org/sandbox'}, {config: {repo: 'Org/Sandbox'}})`), '', 'a head in the sandbox itself says nothing');
// D401: what others published. The course title from the folder, the filter that ignores accents and case, the words of the card in both languages.
eq(run(`wfCourseTitle('3ο_Εξάμηνο/Σήματα_και_Συστήματα/2025/ΚΑΝ')`), '3ο Εξάμηνο · Σήματα και Συστήματα', 'course title');
eq(run(`wfCourseTitle('x')`), 'x · ', 'a folder without a course does not throw');
eq(run(`wfNorm('Σήματα')`), 'σηματα', 'accents and case are ignored in the filter');
eq(run(`wfNorm('ΣΉΜΑΤΑ') === wfNorm('σημάτα')`), true, 'the same word with other accents matches');
for (const l of ['el', 'en']) {
  const w = run(`wfWords.${l}`);
  for (const k of ['published', 'pubHint', 'pubFilter', 'pubCount', 'pubNone', 'pubNoMatch', 'pubTruncated', 'pubStatement', 'pubSolution', 'pubProblem', 'pubSources', 'pubOnGitHub', 'pubMore', 'pubError', 'pullsHint', 'mine'])
    { assert.ok(typeof w[k] === 'string' && w[k].length > 2, l + ' ' + k); checks++; }
  assert.ok(w.pubCount.includes('{n}') && w.pubCount.includes('{b}') && w.pubProblem.includes('{n}') && w.pubSources.includes('{n}') && w.pubError.includes('{n}'), l + ' placeholders'); checks++;
}
context.lang = 'el';
eq(run(`wfw('pubCount', 5, 3)`), 'Λύσεις: 5 · εξετάσεις: 3', 'the count says solutions and exams');
for (const x of ['that file is not in the repository any more', 'the file is larger than 10 MiB: open it on GitHub', 'the file is not a PDF', 'that folder is not in the last list'])
  { assert.notEqual(run(`wfTr(${JSON.stringify(x)})`), x, x); checks++; }
context.lang = 'en';
eq(run(`wfTr('sign in to GitHub first')`), 'sign in to GitHub first', 'English stays');
// D404: GitHub's rate limit said in both languages with the time it ends (24 hours), the new refusals in Greek, the bar's words,
// the round letter's colour fixed by the text, the sizes.
const reset = Math.floor(Date.UTC(2026, 11, 8, 22, 20) / 1000);
for (const l of ['el', 'en']) {
  context.lang = l;
  const said = run(`wfTr('GitHub rate limit reached (resets at ${reset})')`);
  const clock = new Date(reset * 1000).toLocaleTimeString(l === 'el' ? 'el-GR' : 'en-GB', {hour: '2-digit', minute: '2-digit', hourCycle: 'h23'});
  assert.ok(said.includes(clock) && !/[πμ]\.μ\./.test(said) && said.includes(l === 'el' ? 'Συνδέσου' : 'Sign in'), l + ' rate limit: ' + said); checks++;
  assert.ok(!said.includes('GitHub rate limit reached'), l + ' the backend\'s words are not shown'); checks++;
  const w = run(`wfWords.${l}`);
  for (const k of ['navLabel', 'navSubmit', 'navMine', 'navPublished', 'navReview', 'navSettings', 'signedOutChip', 'repoChip', 'rateChip', 'rateChipUser', 'rateLimited',
    'rateLimitedUser', 'pubLoading', 'pubNoneHint', 'pubBig', 'pubOne', 'pubMany', 'pubStatementOnly', 'sizeMB', 'sizeKB', 'openTitle', 'onGitHubTitle'])
    { assert.ok(typeof w[k] === 'string' && w[k].length > 1, l + ' ' + k); checks++; }
  assert.ok(w.rateChip.includes('{n}') && w.rateChip.includes('{b}') && w.rateLimited.includes('{n}') && w.pubBig.includes('{n}') && w.pubMany.includes('{n}'), l + ' D404 placeholders'); checks++;
}
context.lang = 'el';
eq(run(`wfTr('the file is larger than 10 MiB: open it on GitHub')`), 'Το αρχείο είναι μεγαλύτερο από 10 MB· άνοιξέ το στο GitHub', 'the size limit in Greek');
eq(run(`wfTr('the PDF is larger than 10 MiB: send one solution per problem (each is its own pull request) or lower the resolution of scanned pages')`),
  'Το PDF είναι μεγαλύτερο από 10 MB· στείλε μία λύση ανά πρόβλημα (η καθεμία με δικό της pull request, «Πρόβλημα» στο έγγραφο) ή μείωσε την ανάλυση των σαρωμένων σελίδων', 'a submission over the limit says how to split it');
eq(run(`wfTr('that file is not in the last list')`), 'Αυτό το αρχείο δεν είναι στην τελευταία λίστα· πάτα «Ανανέωση»', 'a file not in the list');
eq(run(`wfTr('GitHub rate limit reached (resets at 12345678901234)')`), 'GitHub rate limit reached (resets at 12345678901234)', 'a malformed time is not rendered');
eq(run(`wfw('rateChip', 54, 60)`), 'GitHub: απομένουν 54 από 60 αναγνώσεις αυτή την ώρα', 'the readings left');
eq(run(`wfHue('Σήματα και Συστήματα') === wfHue('Σήματα και Συστήματα')`), true, 'the same text, the same colour');
eq(run(`[...new Set(['Σήματα', 'Ηλεκτρομαγνητισμός', 'Φυσική', 'Solver', 'RevA', 'Coord', 'Newbie', 'Ανάλυση'].map(wfHue))].length > 2`), true, 'the colours differ between texts');
eq(run(`['a', 'Σ', '😀x', ''].map(wfHue).every(h => Number.isInteger(h) && h >= 0 && h < WF_AV)`), true, 'always one of the six');
eq(run(`wfSize(900)`), '1 KB', 'a small file');
eq(run(`wfSize(1536 * 1024)`), '1,5 MB', 'MB with a Greek decimal comma');
context.lang = 'en';
eq(run(`wfSize(1536 * 1024)`), '1.5 MB', 'MB in English');
// D407: the solutions repository on the course pages. Only the course's items; a row per published solution and per submission,
// approved first; the filters; the stage's words; a cell's counts; the stamp's line; the words in both languages.
const boardItem = (course, year, period_id, solutions, submissions) => ({ course_id: course, year, period_id, period: 'ΚΑΝ', folder: 'f' + year,
  statement: null, solutions, submissions });
const sol = (stage, problem) => ({ stage, problem: problem || null, path: 'x/lysi.pdf', stamp: stage === 'stamped' ? { solver: 'Solver', reviewers: ['RevA', 'RevB'], coordinator: 'Coord', key: 'K' } : null, comments: [] });
const sub = (stage, number) => ({ stage, number, reviewers: ['RevA'], required: 2, comments: [] });
const board = { items: [boardItem('c1', '2025', 'regular-unspecified', [sol('published'), sol('stamped', '2')], [sub('submitted', 7), sub('changes', 8)]),
  boardItem('c1', '2024', 'resit', [], [sub('review', 3)]), boardItem('c2', '2025', 'regular-unspecified', [sol('stamped')], []), boardItem(null, '2025', 'x', [sol('published')], [])] };
context.board_ = board;
context.selected_ = {items: board.items.map(e => ({...e, solutions: e.solutions.map(
  (s,i) => i ? s : {...s, offline: {saved: 'old', version: 'new'}})}))};
eq(run('wfSavedExams(null)'), [], 'empty selection');
eq(run('wfSavedExams(selected_).map(e=>[e.course_id,e.solutions.length,e.submissions.length])'),
  [['c1',1,0],['c2',1,0],[null,1,0]], 'saved publications across courses including changed and uncatalogued');
eq(run('wfSavedLabel(wfSavedExams(selected_))'), 'Saved across courses · 3', 'total counts problems only');
eq(run('selected_.items[0].submissions.length'), 2, 'a saved view leaves the original board intact');
eq(run(`wfBoardItems(board_, 'c1').map(i => i.year)`), ['2025', '2024'], 'only the course\'s items');
eq(run(`wfBoardItems(board_, null)`), [], 'an item whose course is not known is on no course page');
eq(run(`wfBoardItems(null, 'c1')`), [], 'no board yet');
eq(run(`wfBoardRows(board_.items[0]).map(r => r.kind + ':' + r.stage)`), ['solution:stamped', 'solution:published', 'submission:changes', 'submission:submitted'], 'approved first');
eq(run(`['all', 'stamped', 'unstamped', 'waiting'].map(f => wfBoardRows(board_.items[0]).filter(r => wfBoardKeep(r, f)).length)`), [4, 1, 1, 2], 'the filters');
context.lang = 'el';
eq(run(`wfBoardRows(board_.items[0]).map(wfStageText)`), ['✓ Με σφραγίδα', 'Δημοσιευμένη · χωρίς σφραγίδα', 'Ζητήθηκαν αλλαγές', 'Υποβλήθηκε'], 'the stages in Greek');
eq(run(`wfStageText({stage: 'review', item: {reviewers: ['RevA'], required: 2}})`), 'Υπό έλεγχο · 1/2', 'in review says k/n');
eq(run(`wfBoardCount(wfBoardItems(board_, 'c1'), '2025', 'regular-unspecified')`), { published: 2, waiting: 2 }, 'a cell counts its exam');
eq(run(`wfBoardCount(wfBoardItems(board_, 'c1'), 2024, 'resit')`), { published: 0, waiting: 1 }, 'a year as a number matches too');
eq(run(`wfBoardCount(wfBoardItems(board_, 'c1'), '2023', 'resit')`), { published: 0, waiting: 0 }, 'an empty cell');
eq(run(`wfStampText({solver: 'Solver', reviewers: ['RevA', 'RevB'], coordinator: 'Coord'})`), 'Λύτης @Solver · Έλεγχος @RevA, @RevB · Συντονιστής @Coord', 'the stamp');
eq(run(`wfw('bChip', 4)`), 'Λύσεις · 4', 'the grid chip');
const when = Math.floor(Date.UTC(2026, 11, 9, 13, 5) / 1000);
for (const l of ['el', 'en']) {
  context.lang = l;
  const said = run(`wfWhen(${when})`), clock = new Date(when * 1000).toLocaleTimeString(l === 'el' ? 'el-GR' : 'en-GB', { hour: '2-digit', minute: '2-digit', hourCycle: 'h23' });
  assert.ok(said.endsWith(clock) && !/[πμ]\.μ\.|AM|PM/.test(said), l + ' read at: ' + said); checks++;
  const w = run(`wfWords.${l}`);
  for (const k of ['bTitle', 'bIntro', 'bRead', 'bNever', 'bRefresh', 'bReading', 'bFailed', 'bAll', 'bStampedF', 'bUnstampedF', 'bWaitingF', 'b_stamped', 'b_published', 'b_ready',
    'b_changes', 'b_review', 'b_submitted', 'bSolver', 'bReviewers', 'bCoordinator', 'bKey', 'bNoPull', 'bMergedNoStamp', 'bComments', 'bOld', 'c_APPROVED', 'c_CHANGES_REQUESTED',
    'c_COMMENTED', 'c_DISMISSED', 'bPull', 'bEmpty', 'bEmptyHint', 'bNoMatch', 'bPending', 'bOutdated', 'bSignIn', 'bSignHint', 'bNoCatalogue', 'bChip', 'bChipTitle', 'bTruncated', 'bBig'])
    { assert.ok(typeof w[k] === 'string' && w[k].length > 1, l + ' ' + k); checks++; }
  assert.ok(w.bRead.includes('{n}') && w.b_review.includes('{n}') && w.b_review.includes('{b}') && w.bComments.includes('{n}') && w.bPending.includes('{n}') && w.bIntro.includes('{n}')
    && w.bMergedNoStamp.includes('{n}') && w.bChipTitle.includes('{b}'), l + ' D407 placeholders'); checks++;
  assert.ok(!/git (?:clone|pull|push|commit)/.test(w.bIntro + w.bEmptyHint), l + ' no git command is asked of anyone'); checks++;
}
context.lang = 'el';
// The old board must not be reinstalled by a late response from the previous repository.
(async()=>{
  for(const start of ['wfBoardEnsure(false)','wfBoardRefresh()']){
    let finish;
    context.fakeRequest=()=>new Promise(resolve=>{finish=resolve;});
    const pending=run(`wfApi=fakeRequest; ${start}`);
    eq(run('wf.boardLoading'), true, 'previous read pending');
    run("wfResetBoard();wf.board={repo:'New/Repo',items:[]};wf.boardLoading=true");
    finish({repo:'Old/Repo',items:[]});
    await pending;
    eq(run('[wf.board.repo,wf.boardLoading]'), ['New/Repo',true], 'stale response cannot replace current board or clear its busy flag');
    run('wfResetBoard()');
  }
  {
    const browser = vm.createContext({URL, document:{getElementById:()=>null}});
    vm.runInContext(web('online.js'), browser);
    const target = browser.onlineTarget;
    for(const bad of ['javascript:alert(1)','file:///tmp/test','http://example.org','https://user'+'@example.org/',
       'https://127.0.0.1/','https://localhost/','https://a.internal','https://host.test:1234',
       '//example.org','127.0.0.1/#boot:test:el','a'.repeat(1025)])
       eq(target(bad,'Google'),null,'unsafe address refused');
    eq(target('ntua.gr/study','Google').url,'https://ntua.gr/study','direct');
    eq(target('','DuckDuckGo').url,'https://duckduckgo.com/','blank opens search page');
    for(const engine of ['Google','DuckDuckGo']){
        const u=new URL(target('Σήματα & x + y',engine).url);
        eq(u.hostname,engine==='Google'?'www.google.com':'duckduckgo.com','provider');
        eq([...u.searchParams],[['q','Σήματα & x + y']],'only typed text');
    }
    const login = vm.createContext({lang:'el', setTimeout:()=>0, clearTimeout:()=>{}});
    vm.runInContext(web('workflow.js'),login);
    const calls=[];
    login.wfApi=async (route,body)=>{
        calls.push([route,body||{}]);
        if(route.endsWith('/start'))return {status:'waiting',user_code:'sample'};
        throw Error('browser unavailable');
    };
    await login.wfBeginLogin();
    eq(calls,[['/api/github/login/start',{}],['/api/github/open',{what:'device'}]],'one dispatch, no code');
    eq(vm.runInContext("wf.login.status==='waiting'&&wf.message===wfw('noBrowser')",login),true,'retry remains possible');
  }
  console.log(`workflow: ${checks} checks passed`);
})().catch(error=>{console.error(error);process.exitCode=1;});
