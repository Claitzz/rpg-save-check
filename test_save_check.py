"""Exercise the command users invoke, in a fresh directory for each case."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().with_name("save_check.py")
BASE = {"version": 1, "campaign": "harbor/main", "history": [
    {"scene": 1, "revision": 4}, {"scene": 2, "revision": 5}
]}
DELTA = {"version": 1, "campaign": "harbor/main", "base_revision": 5,
         "scene": 3, "revision": 6}


class SaveCheckTests(unittest.TestCase):
    def invoke(self, *items):
        with tempfile.TemporaryDirectory() as folder:
            files = []
            for number, item in enumerate(items):
                path = Path(folder) / f"{number}.json"
                path.write_text(item if isinstance(item, str) else json.dumps(item),
                                encoding="utf-8")
                files.append(str(path))
            return subprocess.run([sys.executable, "-B", str(SCRIPT), *files],
                                  capture_output=True, text=True, check=False)

    def assert_bad(self, token, *items):
        result = self.invoke(*items)
        self.assertEqual(result.returncode, 1, result)
        self.assertIn(token, result.stderr)
        self.assertNotIn("Traceback", result.stderr)

    def test_valid_order(self):
        result = self.invoke(BASE, DELTA, dict(DELTA, base_revision=6, scene=4, revision=7))
        self.assertEqual(result.returncode, 0, result)
        self.assertIn("scene 4 / REV 7", result.stdout)

    def test_duplicate_scene_in_base(self):
        self.assert_bad("duplicate scene", dict(BASE, history=BASE["history"] + [
            {"scene": 2, "revision": 6}]))

    def test_duplicate_revision_in_base(self):
        self.assert_bad("duplicate revision", dict(BASE, history=BASE["history"] + [
            {"scene": 3, "revision": 5}]))

    def test_missing_history_revision(self):
        self.assert_bad("expected revision 5", dict(BASE, history=[
            {"scene": 1, "revision": 4}, {"scene": 2, "revision": 6}]))

    def test_missing_delta_revision(self):
        self.assert_bad("expected revision 6", BASE, dict(DELTA, revision=7))

    def test_duplicate_delta(self):
        self.assert_bad("duplicate scene", BASE, DELTA, DELTA)

    def test_wrong_parent_and_branch(self):
        self.assert_bad("expected base_revision 5", BASE, dict(DELTA, base_revision=4))
        self.assert_bad("campaign mismatch", BASE, dict(DELTA, campaign="harbor/fork"))

    def test_duplicate_json_keys_and_invalid_number(self):
        self.assert_bad("duplicate JSON key", BASE, '{"version":1,"version":2}')
        self.assert_bad("invalid JSON constant", BASE, '{"x":NaN}')

    def test_non_integer_is_not_revision(self):
        self.assert_bad("revision must be an integer", BASE, dict(DELTA, revision=True))

    def test_invalid_json_and_schema(self):
        self.assert_bad("version must be 1", dict(BASE, version=True))
        self.assert_bad("history must be a non-empty list", dict(BASE, history=[]))
        self.assert_bad("line 1 column", "{")
