"""T007 slice 4 (D120): the course map facts of the workspace projection.

Synthetic Flow Map and Exam Atlas texts in the real formats; no upstream bytes.
"""
import unittest

from desmou.api.workspace import MAP_ROWS, project
from desmou.catalogue.model import Source
from desmou.catalogue.ntua import reconcile

FLOW = ('const RAW = `\n#Λ|Λογισμικό Η/Υ\n3.4.3901.8|Συνθετικό Λογισμικού\n'
        '#Κ|Κορμός 6ου–7ου εξαμήνου\n3.7.3902.7|Συνθετικός Κορμός\n'
        '#Α|Ανθρωπιστικά\n9.1.3903.8|Συνθετική Κοινωνιολογία\n`;')
HEAD = ('period_id,source_year,date,time,course,source_title,semester,category,flow,note,source_id,'
        'source_page,source_cell_id,source_date,source_time,date_status\n')


def row(course, semester, category, flow, n):
    return f'winter,2027,1{n}/01/2027,08:30,{course},{course},{semester},{category},{flow},,s{n},1,c{n},,,official\n'


ATLAS = HEAD + ''.join([
    row('Συνθετικό Λογισμικού', 8, 'Ροή', 'Λ', 1),  # same title as the Flow Map course
    row('Άγνωστο Σήμα', 9, 'Ροή', 'Σ', 2),  # an Exam Atlas title with no guide code
    row('Άγνωστος Κορμός', 5, 'Κορμός', '—', 3),
    row('Άγνωστο Λοιπό', 8, 'Λοιπό', '—', 4),
    row('Άγνωστο Ανθρωπιστικό', 8, 'Ανθρωπιστικό', '—', 5),
    row('Ροή χωρίς γράμμα', 7, 'Ροή', '—', 6),
])


def courses():
    src = lambda kind: Source(kind, 'https://github.com/x/y', 'a' * 40, 'path')
    cat, exams, folders, artifacts, _ = reconcile({'truncated': False, 'tree': []}, FLOW, ATLAS, src('mplas'), src('flow'), src('atlas'))
    return {c['title']: c for c in project(cat, exams, folders, artifacts)['courses']}


class CourseMapFacts(unittest.TestCase):
    def setUp(self):
        self.c = courses()

    def facts(self, title):
        c = self.c[title]
        return c['map_row'], c['map_source']

    def test_flow_map_category_first(self):
        self.assertEqual(self.facts('Συνθετικό Λογισμικού'), ('Λ', 'flow'))
        self.assertEqual(self.c['Συνθετικό Λογισμικού']['atlas_category'], ['Ροή'])
        self.assertEqual(self.c['Συνθετικό Λογισμικού']['atlas_flows'], ['Λ'])
        self.assertEqual(self.facts('Συνθετικός Κορμός'), ('Κ', 'flow'))
        self.assertEqual(self.facts('Συνθετική Κοινωνιολογία'), ('Α', 'flow'))

    def test_exam_atlas_for_titles_without_a_guide_code(self):
        self.assertTrue(self.c['Άγνωστο Σήμα']['unresolved'])
        self.assertEqual(self.facts('Άγνωστο Σήμα'), ('Σ', 'atlas'))
        self.assertEqual(self.facts('Άγνωστος Κορμός'), ('Κ', 'atlas'))
        self.assertEqual(self.facts('Άγνωστο Ανθρωπιστικό'), ('Α', 'atlas'))
        self.assertEqual(self.facts('Άγνωστο Λοιπό'), ('?', 'atlas'))
        self.assertEqual(self.c['Άγνωστος Κορμός']['atlas_flows'], [])  # '—' is no flow

    def test_nothing_is_guessed(self):
        self.assertEqual(self.facts('Ροή χωρίς γράμμα'), ('?', None))

    def test_guide_core_and_languages(self):
        self.assertEqual(self.facts('Γραμμική Άλγεβρα'), ('Κ', 'guide'))
        self.assertEqual(self.facts('Αγγλική Γλώσσα'), ('Γ', 'guide'))

    def test_every_course_has_a_known_row(self):
        self.assertTrue(all(c['map_row'] in MAP_ROWS for c in self.c.values()))
        self.assertEqual(MAP_ROWS[0], 'Κ')
        self.assertEqual(MAP_ROWS[-1], '?')


if __name__ == '__main__':
    unittest.main()
