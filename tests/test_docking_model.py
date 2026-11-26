import copy
import unittest
from desmou.core.docking import default_layout, validate


class DockingModel(unittest.TestCase):
    def example(self):
        value = default_layout()
        reference = {'snapshot': 'a' * 64, 'path': 'Synthetic/Example.pdf', 'blob': 'b' * 40}
        for ident, page, zoom in [('doc-1', 3, 125), ('doc-2', 9, 200)]:
            value['views'].append({'id': ident, 'kind': 'document', 'ref': copy.deepcopy(reference),
                                   'visible': True, 'year': '', 'period': '', 'page': page, 'zoom': zoom})
        value['groups'][0]['tabs'].append('doc-1')
        value['groups'][0]['active'] = 'doc-1'
        value['groups'][1] = {'tabs': ['doc-2'], 'active': 'doc-2'}
        value['active_view'] = 'doc-1'
        return value

    def test_default_is_valid_and_independent(self):
        self.assertEqual(validate(default_layout()), default_layout())
        first = default_layout()
        first['views'][0]['visible'] = False
        self.assertTrue(default_layout()['views'][0]['visible'])

    def test_distinct_views_same_document(self):
        value = validate(self.example())
        a, b = value['views'][1:]
        self.assertEqual(a['ref'], b['ref'])
        self.assertNotEqual((a['page'], a['zoom']), (b['page'], b['zoom']))
        a['page'] = 4
        self.assertEqual(b['page'], 9)
        self.assertIs(validate(value), value)

    def test_hidden_view_retains_position(self):
        value = self.example()
        value['views'][2]['visible'] = False
        value['groups'][1]['active'] = None
        self.assertEqual(validate(value)['groups'][1]['tabs'], ['doc-2'])

    def test_malformed_and_ambiguous_states_rejected(self):
        cases = [
            lambda v: v.update(schema_version=True),
            lambda v: v.update(split=76),
            lambda v: v.update(maximized=True),
            lambda v: v.update(maximized=1),
            lambda v: v.update(active_view='missing'),
            lambda v: v.update(sidebar_visible=1),
            lambda v: v['views'][1].update(id='doc-2'),
            lambda v: v['views'][1].update(page=0),
            lambda v: v['views'][1].update(zoom=1001),
            lambda v: v['views'][1]['ref'].update(path='../Example.pdf'),
            lambda v: v['views'][1]['ref'].update(path='/Example.pdf'),
            lambda v: v['views'][1]['ref'].update(path='A\\Example.pdf'),
            lambda v: v['views'][1]['ref'].update(blob='invalid'),
            lambda v: v['views'][1].update(visible=False),
            lambda v: v['groups'][1]['tabs'].append('doc-1'),
            lambda v: v['groups'][0]['tabs'].remove('home-1'),
            lambda v: v['views'][0].update(private_text='not layout metadata'),
        ]
        for index, corrupt in enumerate(cases):
            with self.subTest(index=index):
                value = self.example()
                corrupt(value)
                with self.assertRaises(ValueError):
                    validate(value)

    def test_view_count_limit(self):
        value = default_layout()
        for i in range(32):
            view = copy.deepcopy(value['views'][0])
            view['id'] = 'extra-' + str(i)
            value['views'].append(view)
            value['groups'][0]['tabs'].append(view['id'])
        with self.assertRaises(ValueError):
            validate(value)


if __name__ == '__main__':
    unittest.main()
