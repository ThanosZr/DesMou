"""A conflicted uncoded source key stays addressable but never confirmed."""
import unittest
from desmou.catalogue.model import Catalogue, Course, Source, course_id, stable_id


class SourceKeyConflictTests(unittest.TestCase):
    def test_conflicting_sittings_quarantined(self):
        guide = Course(Source('guide', 'https://example.invalid/guide', 'v1', 'p1'),
                       'code', 'Demo', 6, '3.4.1234.6')
        a = Course(Source('atlas', 'https://example.invalid/atlas', 'v1', 'r1'),
                   'Demo', 'Demo', 6)
        b = Course(Source('atlas', 'https://example.invalid/atlas', 'v1', 'r2'),
                   'Demo', 'Demo', 7)
        other = Course(Source('atlas', 'https://example.invalid/atlas', 'v1', 'r3'),
                       'Other', 'Other', 7)
        target = stable_id('unresolved', 'atlas', 'Demo')
        canonical = course_id(guide.code)
        for rows in ([guide, a, b, other], [other, b, a, guide]):
            cat = Catalogue(rows)
            self.assertEqual(cat.resolve('atlas', 'Demo'), target)
            self.assertEqual(set(cat.courses[target]), {a, b})
            self.assertEqual(cat.courses[canonical], [guide])
            self.assertEqual(set(cat.search('Demo')), {canonical, target})
            self.assertTrue(any(c.kind == 'source-key' and canonical in c.candidates
                                for c in cat.conflicts))
            self.assertEqual(sum(map(len, cat.courses.values())), 4)


if __name__ == '__main__':
    unittest.main()
