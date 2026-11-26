import json
from pathlib import Path
import unittest
from dataclasses import replace
from desmou.catalogue.model import Alias, Catalogue, Course, Source, course_id, exam_id, search_key, title_key
from desmou.catalogue.adapters import exam_atlas, flow_map, mplas, official_guide
from desmou.catalogue.ntua import core_courses, historical_conflicts, reviewed_aliases
from desmou.portable import loads, dumps, MAX_BYTES

ROOT = Path(__file__).resolve().parents[1]

def ref(kind='synthetic'):
    return Source(kind, 'https://example.invalid/source', 'v1', 'input', '2025-26')

class CatalogueTests(unittest.TestCase):
    def test_normalization_is_not_identity(self):
        self.assertEqual(title_key('ΆΛΦΑ'), title_key('Α\u0301λφα'))
        self.assertEqual(search_key('Άλφα'), search_key('αλφα'))
        self.assertNotEqual(title_key('Άλφα'), title_key('Aλφα'))
        rows = [Course(ref('guide'), 'a', 'Άλφα', 6, '3.4.1234.6'), Course(ref('guide'), 'b', 'Αλφα', 6, '3.4.1235.6')]
        cat = Catalogue(rows)
        self.assertEqual(len(cat.search('αλφα')), 2)
        self.assertTrue(any(x.kind == 'search-collision' for x in cat.conflicts))

    def test_alias_and_unmapped(self):
        guide = Course(ref('guide'), 'a', 'Δοκιμή', 6, '3.4.1234.6', taught=False)
        atlas = Course(ref('atlas'), 'old', 'Δοκιμή Α', 6)
        cat = Catalogue([guide, atlas])
        self.assertTrue(cat.resolve('atlas', 'old').startswith('unresolved:'))
        alias = Alias('atlas', 'old', course_id(guide.code), ref('guide'))
        cat = Catalogue([atlas, guide], [alias])
        self.assertEqual(cat.resolve('atlas', 'old'), course_id(guide.code))
        self.assertFalse(guide.taught)
        self.assertEqual(cat.aliases, (alias,))
        self.assertEqual(cat.mapping, Catalogue([guide, atlas], [alias]).mapping)

    def test_ambiguous_and_wrong_semester(self):
        a = Course(ref('guide'), 'a', 'Δοκιμή', 6, '3.4.1234.6')
        b = Course(ref('guide'), 'b', 'Δοκιμή', 7, '3.4.1235.7')
        x = Course(ref('atlas'), 'x', 'Δοκιμή', 6)
        self.assertTrue(Catalogue([a,b,x]).resolve('atlas','x').startswith('unresolved:'))
        self.assertTrue(Catalogue([a,replace(x,semester=8)]).resolve('atlas','x').startswith('unresolved:'))
        self.assertEqual(Catalogue([a,x]).resolve('atlas','x'),course_id(a.code))

    def test_reviewed_core(self):
        rows = core_courses()
        self.assertEqual(len(rows),48)
        self.assertEqual(len({course_id(r.code) for r in rows}),48)
        self.assertEqual([r.code for r in rows if r.taught is False], ['3.6.3243.4'])
        cat=Catalogue(rows+[Course(ref('atlas'),'Θεωρία Πιθανοτήτων & Στατιστική','Θεωρία Πιθανοτήτων & Στατιστική',3)],reviewed_aliases())
        self.assertEqual(cat.resolve('atlas','Θεωρία Πιθανοτήτων & Στατιστική'),'ntua-ece:course:3282')
        self.assertTrue(cat.courses['ntua-ece:course:3243'])

    def test_code_conflicts_preserved(self):
        a = Course(ref('guide'), 'a', 'Δοκιμή', 6, '3.4.1234.6', taught=False)
        b = Course(ref('flow'), 'b', 'Δοκιμή', 7, '3.4.1234.7', taught=True)
        cat = Catalogue([a,b])
        self.assertEqual(len(cat.courses[course_id(a.code)]),2)
        self.assertTrue({'field-semester','field-taught','field-code'} <= {x.kind for x in cat.conflicts})

    def test_reused_code_with_changed_title_is_quarantined(self):
        old = Course(ref('guide'), 'old', 'Παλαιός τίτλος', 4, '3.1.1234.4')
        new = Course(ref('guide'), 'new', 'Νέος τίτλος', 5, '3.1.1234.5')
        atlas = Course(ref('atlas'), 'exam', new.title, 5)
        alias = Alias('atlas', 'exam', course_id(new.code), ref('guide'))
        cat = Catalogue([old, new, atlas], [alias])
        self.assertNotEqual(cat.resolve('guide', 'old'), cat.resolve('guide', 'new'))
        self.assertTrue(all(cat.resolve(kind, key).startswith('unresolved:') for kind, key in [('guide', 'old'), ('guide', 'new'), ('atlas', 'exam')]))
        self.assertNotIn(course_id(new.code), cat.courses)
        self.assertTrue(any(c.kind == 'ambiguous-code-reuse' for c in cat.conflicts))

    def test_actual_guide_code_reuse(self):
        cat = Catalogue(core_courses() + historical_conflicts())
        for short, old, new in [('3340', '3.1.3340.4', '3.1.3340.5'), ('3342', '3.1.3342.5', '3.1.3342.4')]:
            a, b = cat.resolve('guide', old), cat.resolve('guide', new)
            self.assertNotEqual(a, b)
            self.assertTrue(a.startswith('unresolved:') and b.startswith('unresolved:'))
            self.assertTrue(any(c.kind == 'ambiguous-code-reuse' and c.key.endswith(short) for c in cat.conflicts))

    def test_mplas(self):
        p = '1o_Εξάμηνο/Δοκιμαστικό_Μάθημα'
        q = '1ο_Εξάμηνο/Δοκιμαστικό_Μάθημα'
        rows = [{'path':x,'type':'tree'} for x in (p,q,p+'/2026/KΑΝ',q+'/2026/UNKNOWN')]
        rows += [{'path':p+'/2026/KΑΝ/.gitkeep','type':'blob'}, {'path':q+'/2026/UNKNOWN/demo.pdf','type':'blob','sha':'a'*40}]
        tree = {'truncated':False,'tree':rows}
        courses,folders,artifacts,warnings = mplas(tree,ref('mplas'))
        self.assertEqual(len(courses),2)
        self.assertEqual(len(folders),2)
        self.assertEqual(artifacts[0].path,q+'/2026/UNKNOWN/demo.pdf')
        self.assertEqual(artifacts[0].period,'unknown')
        self.assertEqual(folders[0].period,'regular-unspecified')
        self.assertTrue(warnings)
        self.assertEqual(len(Catalogue(courses).courses),2)
        for bad in ({**tree,'truncated':True},{**tree,'tree':rows+rows[:1]},{**tree,'tree':[{'path':'../a','type':'tree'}]}):
            with self.assertRaises(ValueError): mplas(bad,ref('mplas'))

    def test_guide_and_flow(self):
        text='const RAW = `\n#Υ|Δοκιμή\n3.4.1234.6|Άλφα\n3.4.1235.7|Βήτα|‡\n`;'
        rows=flow_map(text,ref('flow'))
        guide=official_guide('code,title,semester,category,taught,page\n3.4.1234.6,Άλφα,6,Υ,yes,50\n',ref('guide'))
        cat=Catalogue(rows+guide)
        self.assertEqual(len(cat.courses),2)
        self.assertEqual(rows[1].taught,False)
        self.assertEqual(guide[0].source.locator,'input:page:50')
        with self.assertRaises(ValueError): flow_map('runSomething()',ref('flow'))
        with self.assertRaises(ValueError): official_guide('code,title,semester,category,taught,page\n3.4.1234.6,Άλφα,7,Υ,yes,50\n',ref('guide'))

    def test_atlas_periods_and_observations(self):
        header='period_id,source_year,date,time,course,source_title,semester,category,flow,note,source_id,source_page,source_cell_id,source_date,source_time,date_status\n'
        rows='winter,2027,18/01/2027,08:30,Άλφα,Άλφα Α,6,Ροή,Υ,,demo,1,c1,,,inferred-year\nwinter,2027,18/01/2027,12:00,Άλφα,Άλφα Β,6,Ροή,Υ,,demo,1,c2,,,\nspring,2027,,,Άλφα,Άλφα,6,Ροή,Υ,unknown,demo,2,c3,,,\n'
        courses,exams=exam_atlas(header+rows,ref('atlas'))
        cat=Catalogue(courses+[Course(ref('guide'),'x','Άλφα',6,'3.4.1234.6'),Course(ref('guide'),'y','Βήτα',7,'3.4.1235.7')])
        self.assertEqual(len(cat.courses),2)
        self.assertEqual(exams[0].identity(cat),exams[1].identity(cat))
        self.assertNotEqual(exams[0].observation_id,exams[1].observation_id)
        self.assertNotEqual(exams[0].identity(cat),exams[2].identity(cat))
        self.assertIsNone(exams[2].date)
        self.assertEqual(exams[0].date_status,'inferred-year')
        self.assertEqual(exams[0].identity(cat),exam_id('ntua-ece:course:1234',2027,'winter'))
        with self.assertRaises(ValueError): exam_atlas(header+rows.replace('18/01/2027','31/02/2027'),ref('atlas'))

class PortableTests(unittest.TestCase):
    def test_golden_cases(self):
        raw=(ROOT/'fixtures/portable_v1.json').read_text(encoding='utf-8')
        cases=json.loads((ROOT/'fixtures/portable_v1_cases.json').read_text(encoding='utf-8'))
        for case in cases:
            with self.subTest(case=case['name']):
                data=(raw.replace(case['replace'],case['with'],1) if case['replace'] else raw).encode('utf-8')
                if case['valid']:
                    b=loads(data)
                    self.assertEqual(loads(dumps(b)),b)
                else:
                    with self.assertRaises(ValueError): loads(data)

    def test_limits(self):
        for data in (b' '* (MAX_BYTES+1), b'['*33+b'0'+b']'*33, b'\xff', b'{"a":NaN}', b'\xef\xbb\xbf{}'):
            with self.subTest(length=len(data)),self.assertRaises(ValueError): loads(data)

if __name__=='__main__': unittest.main()
