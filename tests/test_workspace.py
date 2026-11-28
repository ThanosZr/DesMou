import tempfile
import unittest
from dataclasses import dataclass
from types import SimpleNamespace as NS
from unittest.mock import patch
from desmou.api.workspace import project, read_catalogue


@dataclass(frozen=True, order=True)
class Source:
    kind: str


@dataclass(frozen=True)
class Material:
    course_key: str
    path: str
    year: int
    period: str


@dataclass(frozen=True)
class Exam:
    course_key: str
    date: str | None
    time: str | None
    observation_id = 'synthetic-observation'
    def identity(self, cat):
        return 'synthetic-exam' if cat.resolve('atlas', self.course_key) else None


class WorkspaceProjection(unittest.TestCase):
    def test_no_invented_artifacts_and_preserve_unknown(self):
        row = NS(source=Source('flow'), title='Synthetic title', semester=2)
        official = NS(source=Source('guide'), title='Synthetic official', semester=3)
        cat = NS(courses={'unresolved:sample':[row, official]}, resolve=lambda kind,key: 'unresolved:sample' if key=='key' else None)
        result = project(cat, [Exam('key',None,None), Exam('unknown',None,None)], [Material('key','folder',2026,'resit')], [])
        self.assertEqual(result['courses'][0]['title'], 'Synthetic official')
        self.assertEqual(result['courses'][0]['semesters'], [2,3])
        self.assertTrue(result['courses'][0]['unresolved'])
        self.assertIsNone(result['exams'][1]['course_id'])
        self.assertIsNone(result['exams'][0]['date'])
        self.assertEqual(result['artifacts'], [])
        self.assertEqual(len(result['folders']), 1)

    def test_read_last_snapshot_no_transport(self):
        service = NS(cache=NS(head=lambda: ('synthetic', {'x':1})), catalogue=lambda manifest: (NS(courses={}), [], [], [], []))
        with patch('desmou.api.workspace.SyncService', return_value=service):
            self.assertEqual(read_catalogue('synthetic')['snapshot'], 'synthetic')

    def test_artifact_id_distinguishes_paths_and_content(self):
        from desmou.catalogue.adapters import Artifact
        from desmou.catalogue.model import Source
        source = Source('synthetic', 'https://example.invalid/material', 'rev', 'locator')
        cat = NS(courses={}, resolve=lambda kind, key: 'synthetic-course')
        artifacts = [Artifact(path, 'course', 2026, 'resit', 'resit', blob, source)
                     for path, blob in [('a.pdf', 'a'*40), ('b.pdf', 'a'*40), ('a.pdf', 'b'*40)]]
        first = project(cat, [], [], artifacts)['artifacts']
        replay = project(cat, [], [], artifacts)['artifacts']
        self.assertEqual(first, replay)
        self.assertEqual(len({row['artifact_id'] for row in first}), 3)
        self.assertTrue(all(row['course_id'] == 'synthetic-course' for row in first))

    def test_empty_snapshot(self):
        with tempfile.TemporaryDirectory() as root:
            with patch('desmou.api.workspace.SyncService', return_value=NS(cache=NS(head=lambda: (None,None)))):
                self.assertEqual(read_catalogue(root), {'snapshot':None,'courses':[],'exams':[],'folders':[],'artifacts':[],'flows':{}})


    def test_actual_empty_cache_does_not_construct_transport(self):
        with tempfile.TemporaryDirectory() as root:
            with patch('desmou.sync.PublicTransport', side_effect=AssertionError('offline read initialized transport')):
                self.assertEqual(read_catalogue(root), {'snapshot':None,'courses':[],'exams':[],'folders':[],'artifacts':[],'flows':{}})

    def test_transport_created_once_on_demand(self):
        from desmou.sync import SyncService
        with tempfile.TemporaryDirectory() as root:
            with patch('desmou.sync.PublicTransport', return_value=object()) as factory:
                service = SyncService(root)
                factory.assert_not_called()
                self.assertIs(service.transport, service.transport)
                factory.assert_called_once_with()


if __name__=='__main__': unittest.main()
