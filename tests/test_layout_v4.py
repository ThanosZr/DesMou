import copy
import json
import tempfile
import unittest

from desmou.api.layout import LayoutAPI
from desmou.core.docking import CURRENT_ID, MAX_FLOATS, MAX_WINDOWS, default_layout, migrate, validate


def view(ident, kind='course', ref='synthetic:course', anchor='left', **extra):
    value = {'id': ident, 'kind': kind, 'ref': ref, 'visible': True, 'year': '', 'period': '',
             'page': 1, 'zoom': 100, 'anchor': anchor}
    value.update(extra)
    return value


def example():
    """Areas, one in-app window and one separate OS window with two tabs."""
    pdf = {'snapshot': 'a' * 64, 'path': 'Synthetic/Example.pdf', 'blob': 'b' * 40}
    return {
        'schema_version': 4, 'name': 'Study', 'split': 60, 'bottom': 30, 'maximized': None,
        'active_view': 'doc-1', 'sidebar_visible': True,
        'views': [view('home-1', 'home', None), view('course-1', year='2026', period='regular'),
                  view('doc-1', 'document', pdf, 'right', page=3, zoom=125),
                  view('plan-1', 'planner', None, 'bottom'), view('course-2', ref='synthetic:other')],
        'groups': [
            {'id': 'left', 'place': 'left', 'tabs': ['home-1'], 'active': 'home-1', 'geometry': None},
            {'id': 'right', 'place': 'right', 'tabs': [], 'active': None, 'geometry': None},
            {'id': 'bottom', 'place': 'bottom', 'tabs': ['plan-1'], 'active': 'plan-1', 'geometry': None},
            {'id': 'float-1', 'place': 'float', 'tabs': ['course-1'], 'active': 'course-1',
             'geometry': {'x': 120, 'y': 80, 'width': 640, 'height': 420}},
            {'id': 'window-1', 'place': 'window', 'tabs': ['doc-1', 'course-2'], 'active': 'doc-1',
             'geometry': {'x': -1600, 'y': 40, 'width': 1200, 'height': 900}},
        ],
    }


def json_dump(value):
    return json.dumps(value, ensure_ascii=False)[-400:]


class LayoutV4(unittest.TestCase):
    def test_valid_placements_and_legacy_versions(self):
        value = example()
        self.assertIs(validate(value), value)
        self.assertEqual(validate(default_layout())['schema_version'], 2)
        hidden = example()
        hidden['views'][4]['visible'] = False
        self.assertEqual(validate(hidden)['groups'][4]['tabs'], ['doc-1', 'course-2'])
        maximized = example()
        maximized.update(maximized='float-1', active_view='course-1')
        self.assertIs(validate(maximized), maximized)

    def test_documents_view_of_one_course(self):
        # USER D249: Documents · Editor of one course (its id as the ref) or of all (None).
        for ref in (None, 'ntua-ece:course:3008', 'unresolved:994ded63-82d9-5f26-a371-3507f0457680'):
            value = example()
            value['views'].append(view('docs-1', 'docs', ref))
            value['groups'][0]['tabs'].append('docs-1')
            self.assertIs(validate(value), value)
        for ref in ('', 'bad id', '../x', 7, {'course': 'x'}, ['x']):
            value = example()
            value['views'].append(view('docs-1', 'docs', ref))
            value['groups'][0]['tabs'].append('docs-1')
            with self.assertRaises(ValueError, msg=repr(ref)):
                validate(value)

    def test_sidebar_width_is_optional_and_bounded(self):
        # USER D173 (D175): the course sidebar is dragged wider or narrower; old layouts have no width.
        for width in (180, 270, 560):
            value = example()
            value['sidebar_width'] = width
            self.assertIs(validate(value), value)
        for width in (179, 561, 270.5, '270', True, None):
            value = example()
            value['sidebar_width'] = width
            with self.assertRaises(ValueError, msg=repr(width)):
                validate(value)
        legacy = default_layout()
        legacy['sidebar_width'] = 270  # only layout v4 has it
        with self.assertRaises(ValueError):
            validate(legacy)
        self.assertNotIn('sidebar_width', migrate(default_layout()))

    def test_tab_strip_and_tab_groups(self):
        """USER D188: one tab strip at the top with tab groups; old layouts have none."""
        def with_strip(shown=True, tab_groups=None, active='course-2'):
            value = example()
            value['views'].append(view('chat-1', 'chat', None))
            value['groups'][4]['tabs'] = ['doc-1']
            value['groups'].append({'id': 'strip', 'place': 'strip', 'tabs': ['course-2', 'chat-1'], 'active': active, 'geometry': None})
            value['strip'] = {'shown': shown, 'groups': [{'id': 'tg-1', 'name': 'Εξετάσεις', 'color': 'blue', 'collapsed': False, 'views': ['course-2', 'chat-1']}]
                              if tab_groups is None else tab_groups}
            if shown:
                value['active_view'] = active
            return value
        self.assertIsNotNone(validate(with_strip()))
        self.assertIsNotNone(validate(with_strip(shown=False)))
        self.assertIsNotNone(validate(with_strip(tab_groups=[])))
        unnamed = with_strip(tab_groups=[{'id': 'tg-1', 'name': '', 'color': 'grey', 'collapsed': True, 'views': ['chat-1']}])
        self.assertIsNotNone(validate(unnamed))
        # The workspace keeps its maximized area under a shown strip tab.
        kept = with_strip()
        kept['maximized'] = 'bottom'
        self.assertIsNotNone(validate(kept))
        no_strip = example()
        self.assertNotIn('strip', validate(no_strip))
        bad = []
        v = with_strip(); v['strip']['groups'][0]['color'] = 'black'; bad.append(v)
        v = with_strip(); v['strip']['groups'][0]['views'] = ['home-1']; bad.append(v)  # not a strip tab
        v = with_strip(); v['strip']['groups'][0]['views'] = []; bad.append(v)
        v = with_strip(); v['strip']['groups'].append(dict(v['strip']['groups'][0], id='tg-2')); bad.append(v)  # a view in two groups
        v = with_strip(); v['strip']['groups'][0]['name'] = 'x' * 41; bad.append(v)
        v = with_strip(); v['strip']['groups'][0]['name'] = 'a\nb'; bad.append(v)
        v = with_strip(); v['strip']['groups'][0]['collapsed'] = 0; bad.append(v)
        v = with_strip(); v['strip']['shown'] = 1; bad.append(v)
        v = with_strip(); v['strip']['extra'] = 1; bad.append(v)
        v = with_strip(); v['active_view'] = 'home-1'; bad.append(v)  # a shown strip tab has the focus
        v = with_strip(); v['maximized'] = 'strip'; bad.append(v)
        v = with_strip(); v['groups'][5]['geometry'] = {'x': 0, 'y': 0, 'width': 400, 'height': 300}; bad.append(v)
        v = with_strip(); v['groups'][5]['id'] = 'strip-2'; bad.append(v)
        v = with_strip(); v['groups'].append(dict(v['groups'][5], tabs=['plan-1'], active='plan-1')); v['groups'][2]['tabs'] = []; v['groups'][2]['active'] = None; bad.append(v)  # two strips
        v = with_strip(); v['groups'][5]['tabs'] = []; v['groups'][5]['active'] = None; v['groups'][4]['tabs'] = ['doc-1', 'course-2', 'chat-1']; v['strip']['groups'] = []; v['strip']['shown'] = False; bad.append(v)  # empty strip saved
        v = example(); v['strip'] = {'shown': False, 'groups': []}; bad.append(v)  # a strip field without a strip
        v = with_strip(); v['strip']['groups'] = [dict(v['strip']['groups'][0], id='tg-%d' % i, views=['chat-1' if i == 0 else 'course-2']) for i in range(2)] * 9; bad.append(v)
        for value in bad:
            with self.assertRaises(ValueError, msg=json_dump(value)):
                validate(value)
        legacy = default_layout()
        legacy['strip'] = {'shown': False, 'groups': []}
        with self.assertRaises(ValueError):
            validate(legacy)

    def test_migration_from_v2_and_v3(self):
        legacy = default_layout()
        legacy['views'].append({'id': 'c', 'kind': 'course', 'ref': 'synthetic:course', 'visible': True,
                                'year': '2026', 'period': 'regular', 'page': 1, 'zoom': 100})
        legacy['groups'][1] = {'tabs': ['c'], 'active': 'c'}
        legacy.update(maximized=1, active_view='c')
        moved = migrate(legacy)
        self.assertEqual(moved['schema_version'], 4)
        self.assertEqual([g['id'] for g in moved['groups']], ['left', 'right', 'bottom'])
        self.assertEqual(moved['groups'][1]['tabs'], ['c'])
        self.assertEqual(moved['maximized'], 'right')
        self.assertTrue(all(v['anchor'] == 'left' for v in moved['views']))
        self.assertEqual(legacy['schema_version'], 2, 'migration must not mutate the stored value')
        v3 = copy.deepcopy(legacy)
        v3.update(schema_version=3, maximized=None, floating=[{'id': 'c', 'x': -100, 'y': 0, 'width': 800, 'height': 600}])
        self.assertEqual(migrate(v3)['groups'][1]['tabs'], ['c'])
        self.assertIs(migrate(example())['schema_version'], 4)

    def test_rejects_ambiguous_or_unsafe_v4(self):
        cases = [
            lambda v: v.pop('bottom'),
            lambda v: v.update(bottom=80),
            lambda v: v.update(floating=[]),
            lambda v: v['views'][1].update(anchor='float'),
            lambda v: v['views'][1].pop('anchor'),
            lambda v: v['groups'].pop(2),
            lambda v: v['groups'][0].update(id='right'),
            lambda v: v['groups'][1].update(place='float'),
            lambda v: v['groups'][0].update(geometry={'x': 0, 'y': 0, 'width': 400, 'height': 300}),
            lambda v: v['groups'][3].update(id='left'),
            lambda v: v['groups'][3].update(place='screen'),
            lambda v: v['groups'][3].update(geometry=None),
            lambda v: v['groups'][3]['geometry'].update(width=10),
            lambda v: v['groups'][3]['geometry'].update(x=True),
            lambda v: v['groups'][4]['geometry'].update(height=99999),
            lambda v: v['groups'][4]['geometry'].update(url='http://example.invalid'),
            lambda v: v['groups'][4].update(tabs=[], active=None),
            lambda v: v['groups'][4]['tabs'].append('home-1'),
            lambda v: v['groups'][4].update(active='course-1'),
            lambda v: v['groups'].append(copy.deepcopy(v['groups'][3])),
            lambda v: v.update(maximized='window-1'),
            lambda v: v.update(maximized='missing'),
            lambda v: v.update(maximized='float-1'),  # focus must match the maximized group
            lambda v: v.update(active_view='course-2'),
            lambda v: v['views'][0].update(private_text='not layout metadata'),
        ]
        for index, corrupt in enumerate(cases):
            with self.subTest(index=index):
                value = example()
                corrupt(value)
                with self.assertRaises(ValueError):
                    validate(value)

    def test_extra_group_limits(self):
        value = example()
        base = len(value['views'])
        for i in range(MAX_FLOATS):  # one float already exists: this adds MAX_FLOATS more
            value['views'].append(view(f'f{i}'))
            value['groups'].append({'id': f'float-x{i}', 'place': 'float', 'tabs': [f'f{i}'], 'active': f'f{i}',
                                    'geometry': {'x': i, 'y': i, 'width': 300, 'height': 200}})
        self.assertLessEqual(base, 32)
        with self.assertRaises(ValueError):
            validate(value)
        value = example()
        for i in range(MAX_WINDOWS):
            value['views'].append(view(f'w{i}'))
            value['groups'].append({'id': f'window-x{i}', 'place': 'window', 'tabs': [f'w{i}'], 'active': f'w{i}',
                                    'geometry': {'x': 0, 'y': 0, 'width': 800, 'height': 600}})
        with self.assertRaises(ValueError):
            validate(value)

    def test_layout_service_round_trip_v4_preset_and_current(self):
        with tempfile.TemporaryDirectory() as root:
            service = LayoutAPI(root)
            row = service.write({'id': CURRENT_ID, 'expected': None, 'value': example()})
            preset = example()
            preset['name'] = 'Two windows'
            service.write({'id': '00000000-0000-4000-8000-000000000001', 'expected': None, 'value': preset})
            result = LayoutAPI(root).read()
            self.assertEqual(result['status'], 'saved')
            self.assertEqual(result['current'], example())
            self.assertEqual(result['revision'], row['revision'])
            self.assertEqual(result['presets'][0]['value']['groups'][4]['geometry']['x'], -1600)


if __name__ == '__main__':
    unittest.main()
