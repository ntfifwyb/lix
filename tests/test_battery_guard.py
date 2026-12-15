"""When the phone powers off for a low battery: image/overlay/usr/libexec/lix/battery-guard."""
import importlib.machinery
import importlib.util
import pathlib
import sys
import unittest

sys.dont_write_bytecode = True  # keep image/overlay free of __pycache__
path = pathlib.Path(__file__).parent.parent / "image/overlay/usr/libexec/lix/battery-guard"
loader = importlib.machinery.SourceFileLoader("lix_battery_guard", str(path))
guard = importlib.util.module_from_spec(importlib.util.spec_from_loader("lix_battery_guard", loader))
loader.exec_module(guard)


class Verdict(unittest.TestCase):
    def test_at_the_threshold_off_the_charger_powers_off(self):
        self.assertEqual(guard.verdict(15, False, 15), "off")

    def test_below_the_threshold_off_the_charger_powers_off(self):
        self.assertEqual(guard.verdict(3, False, 15), "off")

    def test_above_the_threshold_stays_on(self):
        self.assertEqual(guard.verdict(16, False, 15), "ok")

    def test_on_the_charger_stays_on_however_low(self):
        self.assertEqual(guard.verdict(2, True, 15), "ok")

    def test_an_unknown_level_stays_on(self):
        self.assertEqual(guard.verdict(None, False, 15), "ok")


class Threshold(unittest.TestCase):
    def test_reads_the_conf_line(self):
        self.assertEqual(guard.threshold("# comment\nLIX_POWEROFF=20\n"), 20)

    def test_quoted_value(self):
        self.assertEqual(guard.threshold('LIX_POWEROFF="12"'), 12)

    def test_missing_or_bad_gives_the_default(self):
        self.assertEqual(guard.threshold(""), 15)
        self.assertEqual(guard.threshold("LIX_POWEROFF=lots"), 15)

    def test_clamped(self):
        self.assertEqual(guard.threshold("LIX_POWEROFF=120"), 100)
        self.assertEqual(guard.threshold("LIX_POWEROFF=-3"), 0)


if __name__ == "__main__":
    unittest.main()
