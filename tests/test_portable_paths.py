import os
import re
import unittest
from pathlib import Path

# Windows cannot check out these names with any extension (the iteration 04 aux.html
# broke the Windows checkout). Also reject characters invalid on Windows/macOS.
RESERVED = re.compile(r'^(con|prn|aux|nul|com[0-9]|lpt[0-9])(\..*)?$', re.IGNORECASE)
INVALID = re.compile(r'[<>:"\\|?*\x00-\x1f]|[ .]$')


class PortablePaths(unittest.TestCase):
    def test_repository_paths_check_out_on_every_desktop_os(self):
        root = Path(__file__).resolve().parents[1]
        bad, seen = [], {}
        for directory, dirs, files in os.walk(root):
            dirs[:] = [d for d in dirs if d not in ('.git', '__pycache__', 'node_modules')]
            for name in dirs + files:
                rel = os.path.relpath(os.path.join(directory, name), root)
                if RESERVED.match(name) or INVALID.search(name):
                    bad.append(rel)
                folded = rel.lower()
                if folded in seen and seen[folded] != rel:
                    bad.append(rel + ' (case collision with ' + seen[folded] + ')')
                seen[folded] = rel
        self.assertEqual(bad, [])


if __name__ == '__main__':
    unittest.main()
