'use strict';
// Contract test of the plan as an HTML file for the phone (web/planner.js plannerPhoneHtml, USER D213)
// without a browser: every value escaped, nothing that runs or loads, a strict CSP, the exams in date
// order with "today / tomorrow / in n days", tasks done last, both languages.
const assert = require('node:assert/strict'), fs = require('node:fs'), vm = require('node:vm'), path = require('node:path');
const source = fs.readFileSync(path.join(__dirname, '../web/planner.js'), 'utf8');
let checks = 0;
const ok = (v, m) => { assert.ok(v, m); checks++; };
const ctx = vm.createContext({ console, Intl, lang: 'el' });
vm.runInContext(source, ctx);
const make = (args) => vm.runInContext('plannerPhoneHtml(__a)', Object.assign(ctx, { __a: args }));
const now = new Date(2026, 11, 1, 9, 30);
const evil = '<script>alert(1)</script>';
const args = {
  schedule: [
    { id: 'b', course_id: 'c2', date: '2026-12-08', time: '12:00', timezone: 'Europe/Athens', same_day: true },
    { id: 'a', course_id: 'c1', date: '2026-12-02', time: '09:00', timezone: 'Europe/Athens', source_status: 'changed' },
    { id: 'x', course_id: 'c3', date: null, time: null, timezone: 'Europe/Athens' },
    { id: 't', course_id: 'c1', date: '2026-12-01', time: '15:00', timezone: 'Europe/Athens' },
  ],
  plans: [{ title: 'Εξεταστική " & \'', date_from: '2026-12-01', date_to: '2026-12-20' }],
  tasks: [{ title: 'Done one', done: true, priority: 3 }, { title: 'Λύσεις 2024', course_id: 'c1', date: '2026-12-03', priority: 2, done: false }],
  notes: [{ course_id: 'c2', text: 'line 1\nline <2> & ' + evil }],
  courses: { c1: 'Σήματα και Συστήματα', c2: evil, c3: 'Γραμμική Άλγεβρα' },
  language: 'el', now,
};
const html = make(args);
ok(html.startsWith('<!doctype html>') && html.includes('<html lang="el">'), 'a document in Greek');
ok(html.includes(`content="default-src 'none'; style-src 'unsafe-inline'"`), 'strict CSP');
ok(!/<script/i.test(html) && !/\son\w+=/i.test(html) && !/\s(src|href)=/i.test(html), 'nothing runs or loads');
ok(!html.replace('http-equiv', '').includes('http'), 'no address anywhere');
ok(html.includes('&lt;script&gt;alert(1)&lt;/script&gt;'), 'a course name is escaped');
ok(html.includes('line 1<br>line &lt;2&gt; &amp; &lt;script&gt;'), 'a note is escaped, its lines kept');
ok(html.includes('Εξεταστική &quot; &amp; &#39;'), 'quotes escaped');
const order = ['Σήματα και Συστήματα</h3><p>Τρί', 'Σήματα και Συστήματα</h3><p>Τετ', '&lt;script&gt;alert(1)&lt;/script&gt;</h3>', 'Γραμμική Άλγεβρα</h3>'].map((s) => html.indexOf(s));
ok(order.every((v, i) => v > 0 && (i === 0 || v > order[i - 1])), 'exams in date order, unknown last: ' + order);
ok(html.includes('<em>σήμερα</em>') && html.includes('<em>αύριο</em>') && html.includes('<em>σε 7 ημέρες</em>'), 'today, tomorrow, in n days');
ok(html.includes('Η πηγή άλλαξε ή λείπει') && html.includes('Εξετάσεις ίδιας ημέρας'), 'warnings kept');
ok((html.match(/class="exam soon"/g) || []).length === 3, 'the three exams of the coming week stand out');
ok(html.indexOf('Λύσεις 2024') < html.indexOf('Done one') && html.includes('<li class="done">'), 'tasks done last');
ok(html.includes('📅 Εξετάσεις') && html.includes('🗓️ Πλάνα μελέτης') && html.includes('✅ Εργασίες') && html.includes('📝 Σημειώσεις'), 'Greek sections');
const en = make({ ...args, language: 'en', schedule: [], plans: [], tasks: [], notes: [] });
ok(en.includes('<html lang="en">') && en.includes('My plan') && en.includes('No exams selected yet.') && !en.includes('Tasks'), 'English, empty sections left out');
ok(make({ language: 'el', now }).includes('Δεν έχεις επιλέξει ακόμα εξετάσεις.'), 'nothing chosen');
console.log(JSON.stringify({ planner_phone_js: 'passed', checks }));
