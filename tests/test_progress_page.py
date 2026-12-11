"""docs/progress.toml's check: scripts/progress_page.py's problems()."""
import importlib.util
import pathlib
import sys
import unittest

sys.dont_write_bytecode = True
path = pathlib.Path(__file__).parent.parent / "scripts/progress_page.py"
spec = importlib.util.spec_from_file_location("progress_page", path)
progress = importlib.util.module_from_spec(spec)
spec.loader.exec_module(progress)


def data(**test):
    return {
        "goal": [{"what": "Wake", "state": "met"}],
        "part": [{"name": "Screen", "state": "works"}],
        "test": [{"date": "2026-12-11", "area": "Screen", "what": "Boot", "result": "pass", **test}],
    }


class Problems(unittest.TestCase):
    def test_the_real_file_is_right(self):
        self.assertEqual(progress.problems(progress.tomllib.loads(progress.DATA.read_text())), [])

    def test_a_right_entry_passes(self):
        self.assertEqual(progress.problems(data(pr=3, doc="docs/RAM-BOOT.md#boot")), [])

    def test_unknown_result(self):
        self.assertEqual(progress.problems(data(result="ok")),
                         ["test 1: state 'ok' is not one of pass, partial, fail"])

    def test_area_must_be_a_part(self):
        self.assertEqual(progress.problems(data(area="Radio")),
                         ["test 1: area 'Radio' is not a [[part]] name"])

    def test_tests_stay_oldest_first(self):
        d = data()
        d["test"].append({**d["test"][0], "date": "2026-12-10"})
        self.assertEqual(progress.problems(d),
                         ["test 2: dated 2026-12-10, before the test above it (keep them oldest first)"])

    def test_doc_anchor_must_exist(self):
        self.assertEqual(progress.problems(data(doc="docs/RAM-BOOT.md#nowhere")),
                         ["test 1: docs/RAM-BOOT.md has no heading #nowhere"])


if __name__ == "__main__":
    unittest.main()
