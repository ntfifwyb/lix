"""When the phone sleeps and lights its screen: image/overlay/usr/libexec/lix/sleep's decide()."""
import importlib.machinery
import importlib.util
import pathlib
import sys
import unittest

sys.dont_write_bytecode = True  # keep image/overlay free of __pycache__
path = pathlib.Path(__file__).parent.parent / "image/overlay/usr/libexec/lix/sleep"
loader = importlib.machinery.SourceFileLoader("lix_sleep", str(path))
sleep = importlib.util.module_from_spec(importlib.util.spec_from_loader("lix_sleep", loader))
loader.exec_module(sleep)
NEVER = float("inf")


def decide(event, screen_on=True, since_wake=60, idle=300, deadline=1100):
    return sleep.decide(event, screen_on, since_wake, 1000, idle, deadline)


class Decide(unittest.TestCase):
    def test_side_button_sleeps_a_lit_phone(self):
        self.assertEqual(decide("power"), (True, False, NEVER))

    def test_side_button_lights_a_dark_phone(self):
        self.assertEqual(decide("power", screen_on=False), (False, True, 1300))

    def test_the_press_that_woke_it_lights_the_screen(self):
        self.assertEqual(decide("power", screen_on=False, since_wake=1), (False, True, 1300))

    def test_the_press_that_woke_it_does_not_sleep_again(self):
        self.assertEqual(decide("power", since_wake=1), (False, True, 1300))

    def test_touch_restarts_the_idle_time(self):
        self.assertEqual(decide("input"), (False, True, 1300))

    def test_idle_time_passed_sleeps(self):
        self.assertEqual(decide("timeout"), (True, False, NEVER))

    def test_a_wake_stays_dark_and_sleeps_again_soon(self):
        self.assertEqual(decide("woke", screen_on=False, since_wake=0), (False, False, 1003))

    def test_a_charger_event_after_a_wake_does_not_light_it(self):
        self.assertEqual(decide("input", screen_on=False, since_wake=1), (False, False, 1100))

    def test_refused_sleep_retries_soon_with_the_screen_dark(self):
        self.assertEqual(decide("failed", screen_on=False, since_wake=0), (False, False, 1003))

    def test_idle_zero_sleeps_only_on_the_side_button(self):
        self.assertEqual(decide("input", idle=0), (False, True, NEVER))
        self.assertEqual(decide("power", screen_on=False, idle=0), (False, True, NEVER))


if __name__ == "__main__":
    unittest.main()
