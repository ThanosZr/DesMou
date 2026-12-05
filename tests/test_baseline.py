import importlib
import json
from pathlib import Path
import subprocess
import sys
import tomllib
import unittest

import desmou

ROOT = Path(__file__).resolve().parents[1]
ENGINES = "core catalogue library sync workflow documents extensions materials search community security workers api".split()


class BaselineTests(unittest.TestCase):
    def test_version_matches_metadata(self):
        metadata = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]
        self.assertEqual(desmou.__version__, metadata["version"])
        self.assertEqual(metadata["dependencies"], [])

    def test_entrypoint_version(self):
        p = subprocess.run([sys.executable, "run.py", "--version"], cwd=ROOT, capture_output=True, text=True, encoding="utf-8", check=True, timeout=10)
        self.assertEqual(p.stdout.strip(), desmou.__version__)

    def test_module_entrypoint(self):
        p = subprocess.run([sys.executable, "-X", "utf8", "-m", "desmou", "--status", "--lang", "el"], cwd=ROOT, capture_output=True, text=True, encoding="utf-8", check=True, timeout=10)
        self.assertIn("Βάση εφαρμογής", p.stdout)
        self.assertIn("T002", p.stdout)

    def test_old_module_name_still_starts(self):
        # R1 (D311): `python -m desmou` is a bridge to the same start, so no guide or shortcut breaks.
        p = subprocess.run([sys.executable, "-X", "utf8", "-m", "desmou", "--status", "--lang", "el"], cwd=ROOT, capture_output=True, text=True, encoding="utf-8", check=True, timeout=10)
        self.assertIn("Βάση εφαρμογής", p.stdout)
        v = subprocess.run([sys.executable, "-m", "desmou", "--version"], cwd=ROOT, capture_output=True, text=True, encoding="utf-8", check=True, timeout=10)
        self.assertEqual(v.stdout.strip(), desmou.__version__)
        import desmou
        self.assertEqual(desmou.__version__, desmou.__version__)

    def test_package_renamed(self):
        # R1 (D311): the code lives in desmou/; desmou/ holds only the two files of the bridge.
        self.assertTrue((ROOT / "desmou" / "__init__.py").is_file())
        tracked = subprocess.run(["git", "ls-files", "desmou"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.split()
        if tracked:  # a source folder with Git (the CI, a clone)
            self.assertEqual(sorted(tracked), ["desmou/__init__.py", "desmou/__main__.py"])
        metadata = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
        self.assertEqual(metadata["project"]["name"], "desmou")

    def test_invalid_language(self):
        p = subprocess.run([sys.executable, "run.py", "--lang", "invalid"], cwd=ROOT, capture_output=True, timeout=10)
        self.assertEqual(p.returncode, 2)

    def test_engine_namespaces(self):
        for name in ENGINES:
            with self.subTest(name=name):
                self.assertIsNotNone(importlib.import_module(f"desmou.{name}").__doc__)

    def test_observed_snapshot_consistency(self):
        data = json.loads((ROOT / "fixtures/upstream_snapshot.json").read_text(encoding="utf-8"))
        self.assertEqual(data["kind"], "observed_aggregate")
        self.assertFalse(data["truncated"])
        self.assertNotEqual(data["commit"], data["tree"])
        courses = sum(s["courses"] for s in data["semesters"])
        self.assertEqual(courses, 39)
        self.assertEqual(sum(data["years"].values()), 78)
        periods = sum(data["periods"].values())
        self.assertEqual(periods, 156)
        self.assertEqual(data["trees"], len(data["semesters"]) + courses + sum(data["years"].values()) + periods)
        self.assertEqual(data["placeholders"], periods + 1)
        self.assertEqual(data["blobs"], data["placeholders"] + data["pdfs"] + 1)
        self.assertEqual(data["pdfs"], 0)

    def test_synthetic_paths_preserve_mixed_scripts(self):
        data = json.loads((ROOT / "fixtures/synthetic_tree.json").read_text(encoding="utf-8"))
        self.assertEqual(data["kind"], "synthetic")
        paths = data["paths"]
        self.assertEqual(len(paths), len(set(paths)))
        self.assertNotEqual(paths[0], paths[1])
        self.assertEqual(paths[0][1], "o")
        self.assertEqual(paths[1][1], "ο")
        self.assertEqual(paths[0].split("/")[3][0], "K")
        self.assertEqual(paths[1].split("/")[3][0], "Κ")
        self.assertTrue(all(p.endswith("/.gitkeep") for p in paths))

    def test_required_docs(self):
        names = "ARCHITECTURE DECISIONS_01 NEXT_STEPS OPTIMIZATION PCL_ENGINE_MAP PROJECT_INSTRUCTIONS REQUIREMENTS SOURCES TESTING TOOL_REGISTRY VERSIONS_01 T001_BASELINE T002_FOUNDATION".split()
        for name in names:
            with self.subTest(name=name):
                self.assertTrue((ROOT / f"docs/DESMOU_{name}.md").read_text(encoding="utf-8").startswith("#"))


if __name__ == "__main__":
    unittest.main()
