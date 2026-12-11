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
        "stack": [{"layer": "Kernel", "what": "7.3"}],
        "finding": [{"title": "Touch", "body": "CRC", "links": ["patches/touch-idle-packet.patch"]}],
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

    def test_finding_links_must_resolve(self):
        d = data()
        d["finding"][0]["links"] = ["docs/RAM-BOOT.md#nowhere", "https://github.com/a/b/issues/1"]
        self.assertEqual(progress.problems(d),
                         ["finding 1: link docs/RAM-BOOT.md has no heading #nowhere"])

    def test_stack_needs_its_fields(self):
        d = data()
        d["stack"][0].pop("what")
        self.assertEqual(progress.problems(d), ["stack 1: missing what"])


class Links(unittest.TestCase):
    def test_issue_urls_read_as_repo_number(self):
        self.assertIn(">orchard#404<", progress.link("https://github.com/OrchardLinux/orchard/issues/404"))

    def test_repo_paths_link_to_main(self):
        self.assertIn('/blob/main/docs/INSTALL.md#x">INSTALL.md<', progress.link("docs/INSTALL.md#x"))


if __name__ == "__main__":
    unittest.main()
