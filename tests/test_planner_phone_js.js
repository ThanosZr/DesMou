'use strict';
// Contract test of the plan as an HTML file for the phone (web/planner.js plannerPhoneHtml, USER D213)
// without a browser: every value escaped, nothing that runs or loads, a strict CSP, the exams in date
// order with "today / tomorrow / in n days", tasks done last, both languages.
const assert = require('node:assert/strict'), fs = require('node:fs'), vm = require('node:vm'), path = require('node:path');
const source = fs.readFileSync(path.join(__dirname, '../web/planner.js'), 'utf8');
let checks = 0;
const ok = (v, m) => { assert.ok(v, m); checks++; };
const ctx = vm.createContext({ console, Intl, lang: 'el', TextEncoder });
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
// USER D293, D294 (P3 (a)): the same plan as a calendar file (RFC 5545) for any calendar.
const ics = (a) => vm.runInContext('plannerIcs(__a)', Object.assign(ctx, { __a: a }));
const cal = ics({
  schedule: args.schedule,
  plans: [{ entity_id: 'p1', value: { title: 'Εξεταστική, μέρος; α\\β', date_from: '2026-12-01', date_to: '2026-12-20' } },
          { entity_id: 'p2', value: { title: 'Μία μέρα', date_from: '2026-12-05' } }, { entity_id: 'p3', value: { title: 'Χωρίς αρχή' } }],
  tasks: [{ entity_id: 't1', value: { title: 'Done one', done: true, date: '2026-12-04' } }, { entity_id: 't2', value: { title: 'Λύσεις 2024', course_id: 'c1', date: '2026-12-03', done: false } },
          { entity_id: 't3', value: { title: 'Χωρίς ημερομηνία', done: false } }, { entity_id: 't4', value: { title: 'Λάθος', date: '2026-02-30', done: false } }],
  courses: args.courses, language: 'el', now: new Date(Date.UTC(2026, 11, 5, 15, 30, 12)) });
const lines = cal.split('\r\n');
ok(cal.endsWith('\r\n') && !/[^\r]\n/.test(cal), 'CRLF line ends only');
ok(lines[0] === 'BEGIN:VCALENDAR' && lines.includes('VERSION:2.0') && lines[lines.length - 2] === 'END:VCALENDAR', 'one calendar');
ok(lines.every((l) => Buffer.byteLength(l, 'utf8') <= 75), 'lines folded at 75 octets (UTF-8)');
const unfolded = cal.replace(/\r\n /g, '').split('\r\n');
const events = unfolded.join('\n').split('BEGIN:VEVENT').slice(1).map((e) => e.split('END:VEVENT')[0]);
ok(events.length === 3 + 2 + 1, 'three dated exams, two plans with a start, one open dated task: ' + events.length);
// A UID never changes: a phone calendar that has it would show every event twice, so the domain stays the one before the rename (character codes).
const uidDomain = String.fromCharCode(107, 121, 107, 108, 111, 109, 97);
ok(unfolded.includes('UID:exam-a@' + uidDomain) && unfolded.includes('UID:plan-p1@' + uidDomain) && unfolded.includes('UID:task-t2@' + uidDomain), 'each UID is its record\'s id and keeps its earlier domain (a new import updates)');
ok(unfolded.includes('DTSTAMP:20261205T153012Z'), 'DTSTAMP in UTC');
const examA = events.find((e) => e.includes('UID:exam-a@'));
ok(examA.includes('DTSTART:20261202T090000') && examA.includes('DURATION:PT3H') && examA.includes('SUMMARY:Εξέταση · Σήματα και Συστήματα') && examA.includes('DESCRIPTION:Οι 3 ώρες'), 'an exam: floating local time, 3 hours, said so');
ok(!unfolded.some((l) => l.includes('UID:exam-x@')), 'an exam with no date is left out');
const p1 = events.find((e) => e.includes('UID:plan-p1@'));
ok(p1.includes('DTSTART;VALUE=DATE:20261201') && p1.includes('DTEND;VALUE=DATE:20261221') && p1.includes('SUMMARY:Μελέτη · Εξεταστική\\, μέρος\; α\\\\β'), 'a plan: whole days, end exclusive, text escaped');
ok(events.find((e) => e.includes('UID:plan-p2@')).includes('DTEND;VALUE=DATE:20261206'), 'a plan of one day');
ok(events.find((e) => e.includes('UID:task-t2@')).includes('SUMMARY:Εργασία · Λύσεις 2024 (Σήματα και Συστήματα)') && !unfolded.some((l) => /UID:task-t[134]@/.test(l)), 'tasks: open and dated only, a real date only');
ok(!cal.includes('<script>') || unfolded.some((l) => l.startsWith('SUMMARY:Εξέταση · <script>alert(1)</script>')), 'text is data in a calendar file (no markup is run there)');
const calEn = ics({ schedule: [{ id: 'n', course_id: 'c1', date: '2027-01-18', time: '' }], language: 'en', courses: { c1: 'Signals' }, now });
ok(calEn.includes('X-WR-CALNAME:DesMou · My plan') && calEn.includes('SUMMARY:Exam · Signals') && calEn.includes('DTSTART;VALUE=DATE:20270118') && calEn.includes('DTEND;VALUE=DATE:20270119'), 'English; an unknown time is the whole day');
console.log(JSON.stringify({ planner_phone_js: 'passed', checks }));
