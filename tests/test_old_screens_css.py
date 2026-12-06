"""D368 (USER 20:26, «το ui και η αίσθηση ακόμη περιμένω να αλλάξουν»): the older screens wear the feel of the new shell.

Two things are pinned here, both found by reading the page and not by guessing:
1. The rule that gave a *dock panel* its box (border, radius, overflow hidden, display flex, max-height 65vh) was written as `#docks section`, which is
   every `<section>` inside a view as well (the feed's sections, the Discord card, the doctools panel…), so they all looked like cramped panels and
   their own CSS (an id beats a class) never applied. The dock panels are `section.dock-group`, direct children of `#docks`: the selector must say so.
2. The older screens keep their old classes and get their look in one place (web/social.css), and Organize is built from the same head and cards.
"""
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / 'web'


class OldScreensCssTests(unittest.TestCase):
    def test_no_stylesheet_styles_every_section_of_a_view_as_a_dock_panel(self):
        for sheet in sorted(WEB.glob('*.css')):
            with self.subTest(sheet=sheet.name):
                found = re.findall(r'#docks\s+section\b', sheet.read_text(encoding='utf-8'))
                self.assertEqual(found, [], 'a descendant selector `#docks section` reaches the sections inside a view: use `#docks>section`')

    def test_the_dock_panels_are_still_reached(self):
        app = (WEB / 'app.css').read_text(encoding='utf-8')
        social = (WEB / 'social.css').read_text(encoding='utf-8')
        docking = (WEB / 'docking.css').read_text(encoding='utf-8')
        self.assertIn('#docks>section{min-width:0;', app)
        self.assertIn('#docks>section[hidden]{display:none}', app)
        self.assertIn('html[data-shell=new] #docks>section,html[data-shell=new] .dock-group{', social)
        self.assertIn('#docks.dragging>section{', docking)
        index = (WEB / 'index.html').read_text(encoding='utf-8')
        self.assertRegex(index, r'<div id="docks"><section id="strip-page" class="dock-group')  # the markup the selector relies on

    def test_the_older_screens_are_dressed_in_one_place(self):
        social = (WEB / 'social.css').read_text(encoding='utf-8')
        for selector in ('.planner-head{', '.planner-card{', '.discord-card{', '.inbox-forum{', '.inbox-drop{', '.inbox-entry{', '.conn-scroll{', '.org-root{'):
            with self.subTest(selector=selector):
                self.assertIn('html[data-shell=new] ' + selector, social)

    def test_organize_is_a_head_and_cards_with_the_same_ids(self):
        text = (WEB / 'organize.js').read_text(encoding='utf-8')
        start = text.index('function orgDraw(panel) {')
        body = text[start:text.index('\n}\n', start)]
        self.assertIn("root.className = 'org-root'", body)
        self.assertIn("head.className = 'planner-head'", body)
        self.assertEqual(body.count('plannerCard(root,'), 4)  # folders, changes, comments (annOverview), proposal
        for ident in ('org-open-all', 'org-update', 'org-message', 'org-proposal', 'org-copy'):
            with self.subTest(id=ident):
                self.assertIn("'" + ident + "'", body)


if __name__ == '__main__':
    unittest.main()
