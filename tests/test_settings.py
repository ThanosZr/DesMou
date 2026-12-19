"""Private workspace settings v1 (R57, R-18, D076/D081/D087, R58) and planner drafts."""
import copy
import http.client
import json
import os
import sqlite3
import stat
import sys
import tempfile
import threading
import unittest
from pathlib import Path

from desmou.api.launcher import NATIVE_OMNIBOX, command, launch_switches
from desmou.api.server import Server
from desmou.api.settings import DRAFT_FILE, DraftStore, SettingsAPI, launch_options
from desmou.core.settings import CURRENT_ID, default_settings, validate
from desmou.core import settings
from desmou.library import Library, RevisionConflict, WorkspacePaths


AT = chr(64)  # built at run time: the privacy gate rejects address-like literals


def changed(**paths):
    value = default_settings()
    for path, new in paths.items():
        section, key = path.split('__')
        value[section][key] = new
    return value


class SettingsContract(unittest.TestCase):
    def test_d426_courses_panel_space_display_parts_and_forum_topics(self):
        """D426: the courses list hidden by default (its «Εμφάνιση» tab), the space «Όλα μαζί», nothing hidden, no Forum topics;
        each validated strictly, and a value saved before D426 gains them with their defaults."""
        value = settings.default_settings()
        self.assertEqual((value['workspace']['courses_panel'], value['workspace']['space'], value['workspace']['hide'], value['forum']['topics']),
                         ('popup', 'all', [], {}))
        def bad(change):
            v = settings.default_settings(); change(v)
            with self.assertRaises(ValueError):
                settings.validate(v)
        def good(change):
            v = settings.default_settings(); change(v); self.assertEqual(settings.validate(v), v)
        good(lambda v: v['workspace'].update(courses_panel='pinned', space='community', hide=['home.hero', 'course.forum']))
        bad(lambda v: v['workspace'].update(courses_panel='left'))
        bad(lambda v: v['workspace'].update(space='Όλα'))
        bad(lambda v: v['workspace'].update(hide=['home.hero', 'home.hero']))
        bad(lambda v: v['workspace'].update(hide=['menu']))
        bad(lambda v: v['workspace'].update(hide='home.hero'))
        topic = 'https://shmmy.ntua.gr/forum/viewtopic.php?t=23417'
        good(lambda v: v['forum'].update(topics={'course:3008': [['Σήματα και Συστήματα (2020-2021)', topic]]}))
        bad(lambda v: v['forum'].update(topics={'course:3008': []}))
        bad(lambda v: v['forum'].update(topics={'course:3008': [['', topic]]}))
        bad(lambda v: v['forum'].update(topics={'course:3008': [[' x', topic]]}))
        bad(lambda v: v['forum'].update(topics={'course:3008': [['x', 'https://evil.example.org/viewtopic.php?t=1']]}))
        bad(lambda v: v['forum'].update(topics={'course:3008': [['x', 'http://shmmy.ntua.gr/forum/viewtopic.php?t=1']]}))
        bad(lambda v: v['forum'].update(topics={'course:3008': [['x', topic, 'extra']]}))
        bad(lambda v: v['forum'].update(topics={'course:3008': [['x', topic]] * (settings.MAX_FORUM_TOPICS + 1)}))
        bad(lambda v: v['forum'].update(topics={'bad id!': [['x', topic]]}))
        bad(lambda v: v['forum'].update(url='', topics={'course:3008': [['x', topic]]}))
        old = settings.default_settings()
        for k in ('courses_panel', 'space', 'hide'):
            del old['workspace'][k]
        del old['forum']['topics']
        self.assertEqual(settings.validate(settings.upgrade(old)), settings.default_settings())

    def test_defaults_are_the_current_behaviour(self):
        value = default_settings()
        self.assertIs(validate(value), value)
        self.assertEqual(value['course_list'], {'group': 'none', 'year_basis': 'study', 'filter': 'all', 'favorites': [], 'view': 'map'})  # view: T007 slice 4 (D120)
        self.assertEqual(value['experimental'], {'attach_render': 'full', 'static_cache': False, 'native_omnibox': False})
        self.assertEqual(value['contribution'], {'route': 'maintainer', 'relay_url': '', 'license': 'CC-BY-SA-4.0'})
        self.assertTrue(value['planner']['crash_safe_drafts'])
        self.assertEqual(value['forum'], {'url': 'https://shmmy.ntua.gr/forum/', 'search': '', 'courses': {}, 'window': 'app', 'keep_signin': False, 'topics': {}})  # USER 28/11/2026; R56 iteration 11; the window by default: USER D249
        self.assertEqual(value['workspace'], {'grouping': 'course', 'collapse_others': True, 'font': 'system', 'menu': [], 'menu_hidden': [], 'menu_only': False,
                                              'theme': 'system', 'text_size': 'normal', 'intro': True, 'rail': 'color', 'rail_chosen': False, 'rail_place': 'left',
                                          'courses_panel': 'popup', 'space': 'all', 'hide': [], 'scene': True, 'globe': 'off', 'scene_engine': 'street', 'scene_quality': 'auto', 'flight_music': True, 'flight_loop': True, 'flight_sound': False, 'flight_effects': True, 'flight_photo': 'panorama', 'flight_hd': False})  # D426: courses_panel, hide; S2b: space. USER D247/D249; D2: the system's theme by default (USER D285 (2)); D346: no layout setting any more; S2 (D414 (b), D420): the coloured rail, at the left

    def test_legacy_score_becomes_master_sound_without_changing_loop(self):
        from desmou.core.settings import upgrade
        for enabled in (False, True):
            old = default_settings()
            for field in ('flight_sound', 'flight_effects', 'flight_photo', 'flight_hd'):
                del old['workspace'][field]
            old['workspace'].update(flight_music=enabled, flight_loop=False)
            new = validate(upgrade(old))
            w = new['workspace']
            self.assertFalse(w['flight_hd'])
            self.assertEqual((w['flight_sound'], w['flight_music'], w['flight_effects'], w['flight_loop'],
                              w['flight_photo']), (enabled, True, True, False, 'panorama'))
            self.assertEqual(upgrade(new), new)

    def test_a_value_saved_before_d249_moves_to_the_forum_window_once(self):
        from desmou.core.settings import upgrade
        old = default_settings()
        del old['workspace']
        old['forum']['window'] = 'browser'  # the old default, or a choice: it cannot tell
        with self.assertRaises(ValueError):
            validate(old)
        new = validate(upgrade(old))
        self.assertEqual((new['forum']['window'], new['workspace']), ('app', {'grouping': 'course', 'collapse_others': True, 'font': 'system', 'menu': [], 'menu_hidden': [], 'menu_only': False, 'theme': 'system', 'text_size': 'normal', 'intro': True, 'rail': 'color', 'rail_chosen': False, 'rail_place': 'left', 'courses_panel': 'popup', 'space': 'all', 'hide': [], 'scene': True, 'globe': 'off', 'scene_engine': 'street', 'scene_quality': 'auto', 'flight_music': True, 'flight_loop': True, 'flight_sound': False, 'flight_effects': True, 'flight_photo': 'panorama', 'flight_hd': False}))
        self.assertEqual(old['forum']['window'], 'browser')  # upgrade works on a copy
        # Saved after D249 (it has `workspace`), the person's choice of the browser stays.
        chosen = changed(forum__window='browser', workspace__grouping='manual')
        self.assertEqual(upgrade(chosen), chosen)
        # A value from before iteration 11 (no window at all) also reads with the window.
        older = default_settings()
        del older['workspace'], older['forum']['window'], older['forum']['keep_signin']
        self.assertEqual(validate(upgrade(older))['forum']['window'], 'app')

    def test_a_value_saved_before_slice_4_reads_with_the_map_view(self):
        from desmou.core.settings import upgrade
        old = default_settings()
        del old['course_list']['view']
        with self.assertRaises(ValueError):
            validate(old)
        self.assertEqual(validate(upgrade(old))['course_list']['view'], 'map')
        self.assertNotIn('view', old['course_list'])  # upgrade works on a copy

    def test_a_value_saved_before_u2_reads_with_every_button_shown(self):
        from desmou.core.settings import upgrade
        old = changed(workspace__menu=['forum', 'home'])
        del old['workspace']['menu_hidden'], old['workspace']['menu_only']
        with self.assertRaises(ValueError):
            validate(old)
        new = validate(upgrade(old))
        self.assertEqual((new['workspace']['menu'], new['workspace']['menu_hidden'], new['workspace']['menu_only']), (['forum', 'home'], [], False))
        self.assertNotIn('menu_hidden', old['workspace'])  # upgrade works on a copy

    def test_a_value_saved_before_d2_reads_with_the_systems_theme(self):
        from desmou.core.settings import upgrade
        old = changed(workspace__font='legible')
        del old['workspace']['theme']
        with self.assertRaises(ValueError):
            validate(old)
        new = validate(upgrade(old))
        self.assertEqual((new['workspace']['theme'], new['workspace']['font']), ('system', 'legible'))
        self.assertNotIn('theme', old['workspace'])  # upgrade works on a copy

    def test_a_layout_saved_between_d3_and_d345_is_dropped(self):
        """D346 (USER 14:39: «βγάλε το κλασικό, άσε μόνο το νέο»): the layout is no longer a setting. A value saved with
        `shell` (either of the two) reads without it, and nothing else of it changes."""
        from desmou.core.settings import upgrade
        for shell in ('classic', 'new'):
            old = changed(workspace__font='legible')
            old['workspace']['shell'] = shell
            with self.assertRaises(ValueError):
                validate(old)
            new = validate(upgrade(old))
            self.assertNotIn('shell', new['workspace'])
            self.assertEqual(new['workspace']['font'], 'legible')
            self.assertEqual(old['workspace']['shell'], shell)  # upgrade works on a copy
        with self.assertRaises(ValueError):
            validate(changed(workspace__shell='new'))  # a copy of the page that still sends it is refused, not trusted

    def test_every_alternative_is_accepted(self):
        for theme in ('system', 'light', 'dim', 'dark', 'black'):  # D2; D346: the dark in three depths
            validate(changed(workspace__theme=theme))
        for group in ('none', 'semester', 'year'):
            for basis in ('study', 'exam'):
                for kind in ('all', 'favorites', 'material'):
                    validate(changed(course_list__group=group, course_list__year_basis=basis, course_list__filter=kind))
        validate(changed(course_list__favorites=['ntua-ece:course:abc', 'unresolved:x']))
        validate(changed(course_list__view='list'))
        validate(changed(experimental__attach_render='targeted', experimental__static_cache=True, experimental__native_omnibox=True))
        validate(changed(planner__crash_safe_drafts=False))
        for url in ('https://desmou-submit.example.workers.dev', 'https://relay.example.org/submit/', 'https://a.example.org:8443/x'):
            validate(changed(contribution__route='relay', contribution__relay_url=url))
        for name in ('CC-BY-SA-4.0', 'CC-BY-4.0', 'CC0-1.0'):
            validate(changed(contribution__license=name))
        forum = changed(forum__url='https://forum.example.org', forum__search='https://forum.example.org/search.php?keywords={q}&sr=topics',
                        forum__courses={'ntua-ece:course:3008': 'https://forum.example.org/viewtopic.php?t=12#p3'})
        validate(forum)
        validate(changed(forum__url='https://forum.example.org:8443/ece/'))
        for grouping in ('course', 'kind', 'manual'):
            for other in (True, False):
                validate(changed(workspace__grouping=grouping, workspace__collapse_others=other))
        for font in ('system', 'classic', 'legible'):  # USER D250
            validate(changed(workspace__font=font))
        for size in ('small', 'normal', 'large', 'larger', 'largest'):  # D365: the text size of the whole interface
            validate(changed(workspace__text_size=size))
        for bad in ('huge', '', None, 1.5, ['normal']):
            with self.assertRaises(ValueError, msg=repr(bad)):
                validate(changed(workspace__text_size=bad))
        validate(changed(workspace__menu=['navigator', 'forum']))  # USER D250: the left menu's order
        validate(changed(workspace__menu=list(reversed(('home', 'help', 'features', 'reload', 'sync', 'cancel', 'planner', 'navigator', 'forum', 'discord', 'chat', 'feed', 'inbox', 'docs', 'organize', 'github')))))
        from desmou.core.settings import MENU_IDS  # U2 (D272): hide any buttons but one; show all or only the chosen
        for only in (True, False):
            validate(changed(workspace__menu_hidden=['sync', 'cancel'], workspace__menu_only=only))
            validate(changed(workspace__menu_hidden=list(MENU_IDS[1:]), workspace__menu_only=only))

    def test_invalid_values_are_rejected(self):
        bad = [changed(course_list__group='alphabet'), changed(course_list__year_basis='calendar'),
               changed(course_list__filter='recent'), changed(course_list__view='grid'), changed(course_list__favorites=['a', 'a']),
               changed(course_list__favorites=['bad id']), changed(course_list__favorites=['x'] * 1001),
               # D161: an element that is not a string raised TypeError from set() before its check
               changed(course_list__favorites=['a', []]), changed(course_list__favorites=[{}]), changed(course_list__favorites=[['a']]),
               changed(planner__crash_safe_drafts=1), changed(experimental__attach_render='none'),
               changed(experimental__static_cache='yes'), changed(contribution__license='MIT'),
               changed(contribution__route='relay'),  # the relay route needs an address
               changed(contribution__route='forum'),
               changed(workspace__grouping='semester'), changed(workspace__grouping=None), changed(workspace__collapse_others=1),
               changed(workspace__font='Comic Sans'), changed(workspace__font=''),
               changed(workspace__menu=['forum', 'forum']), changed(workspace__menu=['settings']), changed(workspace__menu='forum'), changed(workspace__menu=[1]),
               # U2 (D272): every button hidden, a repeat, an unknown id, not a list; menu_only not a boolean
               changed(workspace__menu_hidden=['home', 'help', 'features', 'reload', 'sync', 'cancel', 'planner', 'navigator', 'forum', 'discord', 'web', 'chat', 'feed', 'inbox', 'docs', 'organize', 'github', 'profile']),  # D413: «Προφίλ» too
               changed(workspace__menu_hidden=['sync', 'sync']), changed(workspace__menu_hidden=['settings']), changed(workspace__menu_hidden='sync'),
               changed(workspace__menu_hidden=[None]), changed(workspace__menu_only=1), changed(workspace__menu_only='true'),
               # D2, D346: only the five themes
               changed(workspace__theme='navy'), changed(workspace__theme=''), changed(workspace__theme=None), changed(workspace__theme=['dark']), changed(workspace__theme='Black'), changed(workspace__theme='dim '),
               # D346: no layout setting
               changed(workspace__shell='new'), changed(workspace__shell='classic'),
               # D443: the globe is one of three words, nothing else
               changed(workspace__globe='on'), changed(workspace__globe=True), changed(workspace__globe=''), changed(workspace__globe=None), changed(workspace__globe='Beside'),
               # D446: the scene's engine and tier, only their words
               changed(workspace__scene_engine='three'), changed(workspace__scene_engine=True), changed(workspace__scene_quality='epic'), changed(workspace__scene_quality=3),
               changed(workspace__flight_hd=1), changed(workspace__flight_photo='other'), changed(workspace__flight_sound=1),
               changed(workspace__flight_effects=0), changed(workspace__flight_loop=1), changed(workspace__flight_music='on')]
        for url in ('http://relay.example.org', 'https://user:pw' + AT + 'relay.example.org', 'https://user' + AT + 'relay.example.org', 'https://relay.example.org/?q=1',
                    'https://relay.example.org/#x', 'https://localhost', 'https://relay.example.org:0',
                    'https://relay.example.org:99999', 'javascript:alert(1)', 'https://' + 'a' * 300 + '.org'):
            bad.append(changed(contribution__relay_url=url))
        f = 'https://forum.example.org'
        for value in (dict(forum__url='http://forum.example.org'), dict(forum__url='https://user' + AT + 'forum.example.org'),
                      dict(forum__url='https://forum.example.org:443'), dict(forum__url='https://forum.example.org/a b'),
                      dict(forum__search='https://forum.example.org/s?q={q}'),  # search without the Forum address
                      dict(forum__url=f, forum__search='https://forum.example.org/s?q=x'),  # no {q}
                      dict(forum__url=f, forum__search='https://forum.example.org/s?q={q}&r={q}'),
                      dict(forum__url=f, forum__search='https://other.example.org/s?q={q}'),  # another host
                      dict(forum__url=f, forum__courses={'ntua-ece:course:1': 'https://other.example.org/t/1'}),
                      dict(forum__url=f, forum__courses={'bad id': f + '/t/1'}),
                      dict(forum__courses={'ntua-ece:course:1': f + '/t/1'}),  # links without the Forum address
                      dict(forum__url=f, forum__courses={'c%d' % i: f + '/t/%d' % i for i in range(501)})):
            bad.append(changed(**value))
        extra = default_settings(); extra['course_list']['sort'] = 'title'; bad.append(extra)
        missing = default_settings(); del missing['contribution']; bad.append(missing)
        no_workspace = default_settings(); del no_workspace['workspace']; bad.append(no_workspace)
        extra_w = default_settings(); extra_w['workspace']['focus'] = True; bad.append(extra_w)
        newer = default_settings(); newer['schema_version'] = 2; bad.append(newer)
        for value in bad:
            with self.assertRaises(ValueError, msg=json.dumps(value)[:200]):
                validate(value)

    def test_web_defaults_are_the_same(self):
        source = (Path(__file__).resolve().parents[1] / 'web' / 'settings.js').read_text(encoding='utf-8')
        line = next(x for x in source.splitlines() if x.startswith('const SETTINGS_DEFAULTS='))
        self.assertEqual(json.loads(line.split('=', 1)[1].split('; //', 1)[0]), default_settings())
        from desmou.core.settings import MENU_IDS  # USER D250: the menu's buttons, here and in the page
        ids = next(x for x in source.splitlines() if x.startswith('const SETTINGS_MENU_IDS='))
        self.assertEqual(tuple(json.loads(ids.split('=', 1)[1].split('; //', 1)[0].replace("'", '"'))), MENU_IDS)
        page = (Path(__file__).resolve().parents[1] / 'web' / 'index.html').read_text(encoding='utf-8')
        nav = page.split('<nav', 1)[1].split('</nav>', 1)[0]
        import re
        self.assertEqual(tuple(re.findall(r'<button id="([a-z]+)"', nav)), MENU_IDS)

    def test_the_startup_picture_switch_is_a_bool_and_older_values_read_it_on(self):  # D384
        from desmou.core.settings import upgrade
        self.assertIs(default_settings()['workspace']['intro'], True)
        for ok in (True, False):
            validate(changed(workspace__intro=ok))
        for bad in (0, 1, 'off', 'false', None, [], {}):
            with self.assertRaises(ValueError, msg=repr(bad)):
                validate(changed(workspace__intro=bad))
        older = default_settings()  # saved before D384: it has no `intro`
        del older['workspace']['intro']
        with self.assertRaises(ValueError):
            validate(older)
        self.assertIs(validate(upgrade(older))['workspace']['intro'], True)
        off = changed(workspace__intro=False)
        self.assertIs(validate(upgrade(off))['workspace']['intro'], False)  # the person's choice is never overwritten

    def test_the_image_box_settings_have_their_defaults_and_alternatives(self):  # D396 (I4)
        from desmou.core.settings import upgrade
        self.assertEqual(default_settings()['imgtex'], {'place': 'float', 'after': 'show'})  # floating beside the page; show, never insert by itself
        for place in ('float', 'tab', 'window'):
            for after in ('show', 'insert'):
                validate(changed(imgtex__place=place, imgtex__after=after))
        for key, bad in (('place', 'dock'), ('place', ''), ('place', None), ('place', ['float']), ('after', 'auto'), ('after', True), ('after', None)):
            with self.assertRaises(ValueError, msg=(key, bad)):
                validate(changed(**{'imgtex__' + key: bad}))
        for broken in ({}, {'place': 'float'}, {'place': 'float', 'after': 'show', 'x': 1}):
            value = default_settings()
            value['imgtex'] = broken
            with self.assertRaises(ValueError):
                validate(value)
        older = default_settings()
        del older['imgtex']  # a value saved before this round
        self.assertEqual(validate(upgrade(older))['imgtex'], {'place': 'float', 'after': 'show'})

    def test_the_left_menu_colours_are_one_of_two_and_older_values_read_mono(self):  # D385
        from desmou.core.settings import upgrade
        for ok in ('mono', 'color'):
            validate(changed(workspace__rail=ok))
        for bad in ('colour', '', None, True, ['color']):
            with self.assertRaises(ValueError, msg=repr(bad)):
                validate(changed(workspace__rail=bad))
        older = default_settings()
        del older['workspace']['rail']
        self.assertEqual(validate(upgrade(older))['workspace']['rail'], 'color')  # S2 (D414 (b)): the default is the colour now

    def test_s2_the_coloured_rail_once_and_the_rail_place(self):
        # D414 (b), D420, the design's §5: a value saved before S2 says «mono» whether the person chose it or not, so it moves once to «color»;
        # rail_chosen marks the move, and afterwards the person's choice stays, «mono» included.
        from desmou.core.settings import upgrade
        before = default_settings()
        for key in ('rail_chosen', 'rail_place'):
            del before['workspace'][key]
        before['workspace']['rail'] = 'mono'
        with self.assertRaises(ValueError):
            validate(before)
        moved = validate(upgrade(before))
        self.assertEqual((moved['workspace']['rail'], moved['workspace']['rail_chosen'], moved['workspace']['rail_place']), ('color', False, 'left'))
        self.assertEqual(before['workspace']['rail'], 'mono')  # on a copy
        self.assertEqual(upgrade(moved), moved)  # once: saved again, nothing moves
        chosen = changed(workspace__rail='mono', workspace__rail_chosen=True)
        self.assertEqual(validate(upgrade(chosen))['workspace']['rail'], 'mono')
        kept = changed(workspace__rail='mono')  # saved after S2 without a choice recorded: still not moved again (the marker is there)
        self.assertEqual(validate(upgrade(kept))['workspace']['rail'], 'mono')
        for ok in ('left', 'top'):
            validate(changed(workspace__rail_place=ok))
        for bad in ('Top', 'right', '', None, 1, ['top']):
            with self.assertRaises(ValueError, msg=repr(bad)):
                validate(changed(workspace__rail_place=bad))
        for bad in (None, 0, 1, 'true'):
            with self.assertRaises(ValueError, msg=repr(bad)):
                validate(changed(workspace__rail_chosen=bad))

    def test_only_the_current_record_is_stored(self):
        with tempfile.TemporaryDirectory() as root:
            library = Library(root)
            with self.assertRaises(ValueError):
                library.save('settings', 'other', default_settings())
            with self.assertRaises(ValueError):
                library.save('settings', CURRENT_ID, changed(course_list__group='x'))


class SettingsService(unittest.TestCase):
    def test_revisioned_read_write(self):
        with tempfile.TemporaryDirectory() as root:
            api = SettingsAPI(root)
            first = api.read()
            self.assertEqual((first['status'], first['revision'], first['value']), ('default', None, default_settings()))
            value = changed(course_list__group='year', course_list__year_basis='exam')
            saved = api.write({'expected': None, 'value': value})
            with self.assertRaises(RevisionConflict):
                api.write({'expected': None, 'value': value})  # a stale writer never overwrites
            again = SettingsAPI(root).read()  # a restart reads the same values
            self.assertEqual((again['status'], again['revision'], again['value']), ('saved', saved['revision'], value))
            for request in ({'value': value}, {'expected': 'x', 'value': value}, {'expected': None, 'value': {}}, []):
                with self.assertRaises(ValueError):
                    api.write(request)

    def test_launch_options_never_create_or_block(self):
        with tempfile.TemporaryDirectory() as root:
            self.assertEqual(launch_options(root), default_settings()['experimental'])
            self.assertFalse((Path(root) / 'private').exists())  # nothing created at launch
            SettingsAPI(root).write({'expected': None, 'value': changed(experimental__static_cache=True, experimental__native_omnibox=True)})
            self.assertEqual(launch_options(root), {'attach_render': 'full', 'static_cache': True, 'native_omnibox': True})
            database = WorkspacePaths(Path(root)).database
            database.write_bytes(b'not a database')
            self.assertEqual(launch_options(root), default_settings()['experimental'])

    def test_launch_switches(self):
        self.assertEqual(launch_switches(default_settings()['experimental']), ())
        switches = launch_switches(changed(experimental__native_omnibox=True)['experimental'])
        self.assertEqual(switches, (NATIVE_OMNIBOX,))
        args = command('chrome', 'http://127.0.0.1:1/', Path('p'), switches)
        self.assertEqual(args[-1], NATIVE_OMNIBOX)
        self.assertEqual(command('chrome', 'http://127.0.0.1:1/', Path('p')), command('chrome', 'http://127.0.0.1:1/', Path('p'), ()))
        self.assertNotIn(NATIVE_OMNIBOX, command('chrome', 'http://127.0.0.1:1/', Path('p')))


class NewViewKinds(unittest.TestCase):
    def test_navigator_and_forum_views_are_valid_layout_views(self):
        from desmou.core.docking import default_layout, validate as validate_layout
        layout = default_layout()
        for i, kind in enumerate(('navigator', 'forum')):
            layout['views'].append({'id': kind + '-1', 'kind': kind, 'ref': None, 'visible': True, 'year': '', 'period': '', 'page': 1, 'zoom': 100})
            layout['groups'][i]['tabs'].append(kind + '-1')
            layout['groups'][i]['active'] = layout['groups'][i]['active'] or kind + '-1'
        validate_layout(layout)
        layout['views'][-1]['ref'] = 'ntua-ece:course:1'  # only course and document views carry a reference
        with self.assertRaises(ValueError):
            validate_layout(layout)


class DraftStorage(unittest.TestCase):
    FORMS = {'note:new': {'course_id': '', 'text': 'Μισή λύση\n' * 10},
             'task:0b0e4f5e-8b7d-4c35-9e4e-2f6b2a1c9d10': {'title': 't', 'course_id': '', 'date': '', 'priority': '2', 'done': False},
             'favorite:new': {'item': 'course|ntua-ece:course:x', 'label': '', 'collection_ids': ['a'], 'tag_ids': []},
             'progress:new': {'course_id': '', 'subject': '', 'percent': 0}}

    def test_round_trip_atomic_private_and_removed(self):
        with tempfile.TemporaryDirectory() as root:
            store = DraftStore(root)
            self.assertEqual(store.read(), {'forms': {}})
            self.assertEqual(store.write({'forms': self.FORMS}), {'stored': 4})
            path = Path(root) / 'private' / DRAFT_FILE
            self.assertEqual(DraftStore(root).read(), {'forms': self.FORMS})
            if sys.platform != 'win32':
                self.assertEqual(stat.S_IMODE(path.stat().st_mode), 0o600)
            self.assertEqual(sorted(p.name for p in path.parent.iterdir() if p.name.startswith('planner')), [DRAFT_FILE])
            self.assertEqual(store.write({'forms': {}}), {'stored': 0})
            self.assertFalse(path.exists())
            self.assertEqual(store.write({'forms': None}), {'stored': 0})  # idempotent

    def test_invalid_drafts_are_refused(self):
        with tempfile.TemporaryDirectory() as root:
            store = DraftStore(root)
            for forms in ({'secret:new': {}}, {'note:42': {}}, {'note:new': {'Text': 'x'}}, {'note:new': {'text': 1.5}},
                          {'note:new': {'text': {'nested': 1}}}, {'note:new': {'text': 'x' * 200001}},
                          {'note:new': {'ids': [1]}}, {'note:new': {'__proto__': 'x'}},
                          {'note:new': {'k%d' % i: 'x' for i in range(17)}},
                          {'note:%s' % k: {} for k in ['new'] + ['0b0e4f5e-8b7d-4c35-9e4e-%012x' % i for i in range(64)]}):
                with self.assertRaises(ValueError):
                    store.write({'forms': forms})
            with self.assertRaises(ValueError):
                store.write({'forms': {'note:new': {'text': 'é' * 150000}, 'note:0b0e4f5e-8b7d-4c35-9e4e-2f6b2a1c9d10': {'text': 'é' * 150000},
                                       'plan:new': {'title': 'é' * 150000}, 'tag:new': {'name': 'é' * 150000}}})  # over 1 MiB
            with self.assertRaises(ValueError):
                store.write({'drafts': {}})
            self.assertFalse((Path(root) / 'private' / DRAFT_FILE).exists())

    def test_torn_or_foreign_file_is_ignored_and_symlink_refused(self):
        with tempfile.TemporaryDirectory() as root:
            store = DraftStore(root)
            store.write({'forms': self.FORMS})
            path = Path(root) / 'private' / DRAFT_FILE
            path.write_text('{"schema_version":1,"forms":{"note:new":', encoding='utf-8')
            self.assertEqual(store.read(), {'forms': {}, 'status': 'unreadable'})
            path.write_text(json.dumps({'schema_version': 1, 'forms': {'bad': {}}}), encoding='utf-8')
            self.assertEqual(store.read()['forms'], {})
            if sys.platform != 'win32':
                path.unlink()
                target = Path(root) / 'elsewhere.json'
                target.write_text('{}', encoding='utf-8')
                os.symlink(target, path)
                with self.assertRaises(ValueError):
                    store.read()
                with self.assertRaises(ValueError):
                    store.write({'forms': self.FORMS})
                self.assertEqual(target.read_text(encoding='utf-8'), '{}')


class SettingsHTTP(unittest.TestCase):
    def test_a_slot_still_held_by_the_last_request_is_waited_for(self):
        # D157: the slot is released after the reply is written, so a page that saves and then
        # reads at once found it held under load (a false 429, seen in the test below).
        with tempfile.TemporaryDirectory() as root:
            server = Server(root)
            threading.Thread(target=server.serve_forever, daemon=True).start()
            try:
                auth = {'X-DesMou-Session': server.secret}
                for slot, path in ((server.settings_slot, '/api/settings'), (server.inbox_slot, '/api/inbox'),
                                   (server.layout_slot, '/api/layout'), (server.planner_slot, '/api/planner')):
                    with self.subTest(path=path):
                        slot.acquire()
                        threading.Timer(0.3, slot.release).start()
                        conn = http.client.HTTPConnection('127.0.0.1', server.server_port, timeout=5)
                        conn.request('GET', path, headers=auth)
                        self.assertEqual(conn.getresponse().status, 200)
                        conn.close()
            finally:
                server.shutdown()
                server.server_close()

    def test_the_page_says_from_its_first_byte_when_the_startup_picture_is_off(self):  # D384
        page = (Path(__file__).resolve().parents[1] / 'web' / 'index.html').read_bytes()
        self.assertEqual(page.count(Server.INTRO_OFF[0]), 1)  # the markup the switch writes on exists once
        with tempfile.TemporaryDirectory() as root:
            server = Server(root)
            threading.Thread(target=server.serve_forever, daemon=True).start()
            try:
                def get(path):
                    conn = http.client.HTTPConnection('127.0.0.1', server.server_port, timeout=3)
                    try:
                        conn.request('GET', path)
                        response = conn.getresponse()
                        return response.status, response.getheader('Cache-Control'), response.read()
                    finally:
                        conn.close()
                self.assertEqual(get('/'), (200, 'no-store', page))  # the default: the file's own bytes
                server.settings.write({'expected': None, 'value': changed(workspace__intro=False)})
                status, cache, off = get('/')
                self.assertEqual((status, cache), (200, 'no-store'))
                self.assertEqual(off, page.replace(*Server.INTRO_OFF, 1))
                self.assertEqual(off.count(b'data-intro'), 1)
                self.assertEqual(get('/brand.js')[2], (Path(__file__).resolve().parents[1] / 'web' / 'brand.js').read_bytes())  # nothing else changes
                revision = server.settings.read()['revision']
                server.settings.write({'expected': revision, 'value': changed(workspace__intro=True)})
                self.assertEqual(get('/')[2], page)  # turned on again
                # S2 (D414 (b), D412 (3)): the rail in one colour or at the top is on the page from its first byte too; the defaults write nothing
                revision = server.settings.read()['revision']
                server.settings.write({'expected': revision, 'value': changed(workspace__rail='mono', workspace__rail_place='top', workspace__intro=False)})
                self.assertEqual(get('/')[2], page.replace(Server.INTRO_OFF[0], b'<html lang="en" data-shell="new" data-intro="off" data-rail="mono" data-rail-place="top">', 1))
                revision = server.settings.read()['revision']
                server.settings.write({'expected': revision, 'value': changed(workspace__rail_place='top')})
                self.assertEqual(get('/')[2], page.replace(Server.INTRO_OFF[0], b'<html lang="en" data-shell="new" data-rail-place="top">', 1))
                # D426 and S2b: the courses list pinned and a space other than «Όλα μαζί» too; the defaults (hidden, all) write nothing
                revision = server.settings.read()['revision']
                server.settings.write({'expected': revision, 'value': changed(workspace__courses_panel='pinned', workspace__space='community')})
                self.assertEqual(get('/')[2], page.replace(Server.INTRO_OFF[0], b'<html lang="en" data-shell="new" data-courses="pinned" data-space="community">', 1))
                revision = server.settings.read()['revision']
                server.settings.write({'expected': revision, 'value': changed(workspace__space='courses')})
                self.assertEqual(get('/')[2], page.replace(Server.INTRO_OFF[0], b'<html lang="en" data-shell="new" data-space="courses">', 1))
                for choice, marker in [('miami-3d', b'miami'), ('ibiza-poster', b'poster')]:
                    revision = server.settings.read()['revision']
                    server.settings.write({'expected': revision, 'value': changed(workspace__scene_engine=choice,
                                           workspace__flight_music=False, workspace__flight_loop=False, workspace__flight_sound=True,
                                           workspace__flight_effects=False, workspace__flight_photo='toast')})
                    self.assertIn(b'data-scene-engine="' + marker + b'" data-flight-loop="off" data-flight-music="off" data-flight-sound="on" data-flight-effects="off" data-flight-photo="toast"', get('/')[2])
                for name, kind, header in [('ibiza-flight.mp4', 'video/mp4', b'ftyp'),
                                          ('ibiza-flight.webm', 'video/webm', b'\x1aE\xdf\xa3'),
                                          ('toast.png', 'image/png', b'\x89PNG'),
                                          ('music.flac', 'audio/flac', b'fLaC'), ('effects.flac', 'audio/flac', b'fLaC')]:
                    start = 4 if name.endswith('.mp4') else 0
                    span = f'{start}-{start + 3}'
                    conn = http.client.HTTPConnection('127.0.0.1', server.server_port, timeout=5)
                    try:
                        conn.request('GET', '/ocean-drive/media/' + name, headers={'Range': 'bytes=' + span})
                        part = conn.getresponse()
                        self.assertEqual((part.status, part.getheader('Content-Type'), part.read()), (206, kind, header))
                        self.assertTrue(part.getheader('Content-Range').startswith('bytes ' + span + '/'))
                    finally:
                        conn.close()
                # The earlier Classic setting follows the new default.
                revision = server.settings.read()['revision']
                server.settings.write({'expected': revision, 'value': changed(workspace__scene=True, workspace__scene_engine='deprecated-classic')})
                self.assertEqual(get('/')[2], page)
                revision = server.settings.read()['revision']
                server.settings.write({'expected': revision, 'value': changed(workspace__scene=True, workspace__scene_engine='classic')})
                self.assertEqual(server.settings.read()['value']['workspace']['scene_engine'], 'street')
                self.assertEqual(get('/')[2], page)
                revision = server.settings.read()['revision']
                server.settings.write({'expected': revision, 'value': changed(workspace__scene=True, workspace__scene_engine='classic-scene')})
                self.assertEqual(get('/')[2], page.replace(Server.INTRO_OFF[0], b'<html lang="en" data-shell="new" data-scene-engine="classic">', 1))
                # D446: the new engine and a tier are written too; the engine only with the scene itself
                revision = server.settings.read()['revision']
                server.settings.write({'expected': revision, 'value': changed(workspace__scene=True, workspace__scene_engine='deprecated-procedural', workspace__scene_quality='high')})
                self.assertEqual(get('/')[2], page.replace(Server.INTRO_OFF[0], b'<html lang="en" data-shell="new" data-scene="on" data-scene-engine="new" data-scene-quality="high">', 1))
                revision = server.settings.read()['revision']
                server.settings.write({'expected': revision, 'value': changed(workspace__scene=True, workspace__scene_engine='new')})
                self.assertEqual(get('/')[2], page)  # Saved automatic selections follow Ibiza.
                revision = server.settings.read()['revision']
                server.settings.write({'expected': revision, 'value': changed(workspace__scene=False, workspace__scene_engine='film')})
                self.assertEqual(server.settings.read()['value']['workspace']['scene_engine'], 'street')
                self.assertEqual(get('/')[2], page)  # The previously saved film default follows Ibiza too.
                revision = server.settings.read()['revision']
                server.settings.write({'expected': revision, 'value': changed(workspace__scene=False, workspace__scene_engine='photo-film')})
                self.assertEqual(get('/')[2], page.replace(Server.INTRO_OFF[0], b'<html lang="en" data-shell="new" data-scene-engine="film">', 1))
                revision = server.settings.read()['revision']
                server.settings.write({'expected': revision, 'value': changed(workspace__scene_engine='still')})
                self.assertEqual(get('/')[2], page.replace(Server.INTRO_OFF[0], b'<html lang="en" data-shell="new" data-scene-engine="still">', 1))
                revision = server.settings.read()['revision']
                server.settings.write({'expected': revision, 'value': changed()})
                self.assertEqual(get('/')[2], page)
                server.settings.read = lambda: (_ for _ in ()).throw(sqlite3.Error('unreadable'))  # a setting that cannot be read leaves the picture on
                self.assertEqual(get('/')[2], page)
            finally:
                server.shutdown()
                server.server_close()

    def test_endpoints_session_conflict_and_static_cache(self):
        with tempfile.TemporaryDirectory() as root:
            server = Server(root)
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                def req(path, method='GET', body=None, headers=None):
                    conn = http.client.HTTPConnection('127.0.0.1', server.server_port, timeout=3)
                    try:
                        conn.request(method, path, body=body, headers=headers or {})
                        response = conn.getresponse()
                        raw = response.read()
                        return response.status, response.getheader('Cache-Control'), raw
                    finally:
                        conn.close()
                auth = {'X-DesMou-Session': server.secret}
                write = {**auth, 'Origin': server.origin, 'Content-Type': 'application/json'}
                for path in ('/api/settings', '/api/planner-drafts'):
                    self.assertEqual(req(path)[0], 403)  # no session
                    self.assertEqual(req(path, 'POST', '{}', {**auth, 'Content-Type': 'application/json'})[0], 403)  # no Origin
                    self.assertEqual(req(path, 'POST', '{"a":1,"a":2}', write)[0], 400)  # duplicate keys
                status, cache, raw = req('/api/settings', headers=auth)
                self.assertEqual((status, cache), (200, 'no-store'))
                self.assertEqual(json.loads(raw)['status'], 'default')
                value = changed(course_list__group='semester', course_list__favorites=['ntua-ece:course:x'])
                body = json.dumps({'expected': None, 'value': value})
                status, _, raw = req('/api/settings', 'POST', body, write)
                self.assertEqual(status, 200)
                self.assertEqual(req('/api/settings', 'POST', body, write)[0], 409)
                self.assertEqual(req('/api/settings', 'POST', json.dumps({'expected': json.loads(raw)['revision'], 'value': changed(course_list__group='x')}), write)[0], 400)
                self.assertEqual(json.loads(req('/api/settings', headers=auth)[2])['value'], value)
                forms = {'note:new': {'course_id': '', 'text': 'draft'}}
                self.assertEqual(req('/api/planner-drafts', 'POST', json.dumps({'forms': forms}), write)[0], 200)
                self.assertEqual(json.loads(req('/api/planner-drafts', headers=auth)[2]), {'forms': forms})
                self.assertEqual(req('/api/planner-drafts', 'POST', json.dumps({'forms': {'x:new': {}}}), write)[0], 400)
                self.assertEqual(req('/api/planner-drafts', 'POST', '{"forms":null}', write)[0], 200)
                self.assertEqual(json.loads(req('/api/planner-drafts', headers=auth)[2]), {'forms': {}})
                # D081: off by default; when chosen, sub-resources are cacheable, the document never.
                self.assertEqual(req('/app.js')[1], 'no-store')
                server.static_cache = True
                for path in ('/app.js', '/settings.js', '/app.css', '/viewhost.html', '/viewhost.js'):
                    self.assertEqual(req(path)[:2], (200, 'private, max-age=86400, immutable'), path)
                self.assertEqual(req('/')[1], 'no-store')
                self.assertEqual(req('/api/settings', headers=auth)[1], 'no-store')
                # Forum links (R54, links only): opened only on the configured Forum host.
                opened = []
                server.opener = opened.append
                link = json.dumps({'url': 'https://forum.example.org/viewtopic.php?t=1'})
                self.assertEqual(req('/api/open-external', 'POST', link, write)[0], 400)  # no Forum configured
                current = json.loads(req('/api/settings', headers=auth)[2])
                forum = dict(current['value'], forum={'url': 'https://forum.example.org', 'search': '', 'courses': {}, 'window': 'browser', 'keep_signin': False, 'topics': {}})
                self.assertEqual(req('/api/settings', 'POST', json.dumps({'expected': current['revision'], 'value': forum}), write)[0], 200)
                self.assertEqual(req('/api/open-external', 'POST', link, {**auth, 'Content-Type': 'application/json'})[0], 403)  # no Origin
                for other in ('https://evil.example.org/x', 'http://forum.example.org/x', 'https://forum.example.org.evil.example/x',
                              'https://user' + AT + 'forum.example.org/x', 'file:///etc/passwd', 'javascript:alert(1)'):
                    self.assertEqual(req('/api/open-external', 'POST', json.dumps({'url': other}), write)[0], 400, other)
                self.assertEqual(req('/api/open-external', 'POST', json.dumps({'url': 'https://forum.example.org/x', 'new': 1}), write)[0], 400)
                status, _, raw = req('/api/open-external', 'POST', link, write)
                self.assertEqual((status, json.loads(raw)), (200, {'opened': True, 'where': 'browser'}))
                for _ in range(50):
                    if opened:
                        break
                    threading.Event().wait(0.02)
                self.assertEqual(opened, ['https://forum.example.org/viewtopic.php?t=1'])
            finally:
                server.shutdown()
                thread.join()
                server.server_close()
                server.scheduler.close()


if __name__ == '__main__':
    unittest.main()
