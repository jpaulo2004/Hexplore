"""The offer to install Pillow (Stage 14b): the question, and the requests that start,
follow and cancel the install (hexmap/door_pillow.py). No test runs pip: the install's
command is a stand-in."""

import os
import sys
import time
import unittest
from unittest import mock

import helpers  # noqa: F401  (puts the app on the path)
from stage12_helpers import EngineCase

from hexmap import deps

# Says it is at it, then waits for the file argv[1] before it makes argv[2] (so "Pillow"
# can be found) and ends as pip does; with "fail" it ends as a pip that couldn't.
STAND_IN = """import os, sys, time
print('Collecting pillow', flush=True)
while not os.path.exists(sys.argv[1]):
    time.sleep(0.02)
if sys.argv[2] == 'fail':
    print('Looking further')
    print('ERROR: No matching distribution found for pillow')
    sys.exit(1)
if sys.argv[2] != 'nothing':
    open(sys.argv[2], 'w').close()
print('Successfully installed pillow')
"""


class StandInPip:
    """Pillow missing, and pip's stand-in: `go()` lets it end; "Pillow" is there once it
    has made its file."""

    def __init__(self, folder, outcome="installed"):
        self.gate = os.path.join(folder, "gate")
        self.pillow = os.path.join(folder, "pillow-is-in")
        command = (sys.executable, "-c", STAND_IN, self.gate,
                   self.pillow if outcome == "installed" else outcome)
        self.patches = [mock.patch.object(deps, "INSTALL_COMMAND", command),
                        mock.patch.object(deps, "pillow_available", lambda: os.path.exists(self.pillow))]
        for p in self.patches:
            p.start()

    def go(self):
        open(self.gate, "w").close()

    def stop(self):
        for p in self.patches:
            p.stop()


class PillowOfferTest(EngineCase, unittest.TestCase):
    """What needs Pillow answers with the question; one install at a time, in the
    background, with nothing from the page in its command."""

    def pip(self, outcome="installed"):
        pip = StandInPip(self.tmp, outcome)
        self.addCleanup(pip.stop)
        self.c = self.screen()
        return pip

    def job(self):
        return self.on_engine(lambda e: e.pillow_job)

    def ask(self, op, args=None):
        r = self.c.request(op, args)
        self.assertTrue(r["ok"], r)
        return r.get("value")

    def until_done(self):
        end = time.monotonic() + 20
        while time.monotonic() < end:
            state = self.ask("pillow.follow")
            if state["done"]:
                return state
            time.sleep(0.02)
        self.fail("the install never ended")

    def test_what_needs_pillow_answers_with_the_question(self):
        self.pip()
        question = {"pillow": {"title": "Pillow needed", "running": False,
                               "text": "This feature needs Pillow. Install it now?"}}
        self.assertEqual(self.ask("image.import"), question)
        self.assertEqual(self.ask("tags.photo"), question)
        self.assertIsNone(self.on_engine(lambda e: getattr(e, "pillow_job", None)))   # only asked

    def test_an_install_that_works(self):
        pip = self.pip()
        self.assertFalse(self.ask("pillow.start")["done"])
        end = time.monotonic() + 20
        while self.ask("pillow.follow")["line"] != "Collecting pillow":
            self.assertLess(time.monotonic(), end)
        # The engine answers meanwhile, and the question knows it is running.
        t = time.monotonic()
        self.ask("ping")
        self.assertLess(time.monotonic() - t, 1.0)
        self.assertTrue(self.ask("image.import")["pillow"]["running"])
        pip.go()
        state = self.until_done()
        self.assertTrue(state["ok"])
        self.assertNotIn("failed", state)
        self.assertTrue(self.ask("pillow.start")["ok"])   # nothing more to install

    def test_nothing_from_the_page_goes_into_the_command(self):
        self.pip()
        self.ask("pillow.start", {"command": ["echo", "mine"], "package": "other", "args": ["--user"]})
        self.assertEqual(self.job().command, list(deps.INSTALL_COMMAND))
        self.ask("pillow.cancel")
        self.until_done()

    def test_one_install_at_a_time(self):
        pip = self.pip()
        self.ask("pillow.start")
        job = self.job()
        self.assertFalse(self.ask("pillow.start")["done"])
        other = self.screen()
        self.assertFalse(other.request("pillow.start")["value"]["done"])
        self.assertIs(self.job(), job)
        pip.go()
        self.assertTrue(self.until_done()["ok"])

    def test_a_failure_says_why_and_how_to_do_it_by_hand(self):
        pip = self.pip("fail")
        self.ask("pillow.start")
        pip.go()
        state = self.until_done()
        self.assertEqual(state["failed"], {
            "title": "Pillow install failed",
            "text": "ERROR: No matching distribution found for pillow\n\n"
                    "You can install it yourself from a terminal with:\n\n"
                    f"    {deps.manual_command()}\n\nThen restart the app."})
        self.assertFalse(self.ask("image.import")["pillow"]["running"])
        self.assertFalse(self.ask("pillow.start")["done"])   # it can be tried again

    def test_pip_done_but_pillow_not_there(self):
        pip = self.pip("nothing")
        self.ask("pillow.start")
        pip.go()
        self.assertTrue(self.until_done()["failed"]["text"].startswith(
            "pip finished, but Pillow still can't be imported.\n\n"))

    def test_cancel_stops_pip(self):
        self.pip()
        self.ask("pillow.start")
        self.ask("pillow.cancel")
        state = self.until_done()
        self.assertTrue(state["cancelled"])
        self.assertNotIn("failed", state)
        self.assertIsNotNone(self.job()._proc.poll())

    def test_a_long_line_is_cut_to_70_characters(self):
        from hexmap import door_pillow
        job = deps.InstallJob(["none"])
        job._lines.append("x" * 71)
        self.assertEqual(door_pillow._state(job)["line"], "x" * 67 + "...")
        job._lines.append("y" * 70)
        self.assertEqual(door_pillow._state(job)["line"], "y" * 70)

    def test_closing_hexplore_during_an_install_stops_it(self):
        self.pip()
        self.ask("pillow.start")
        job = self.job()
        t = time.monotonic()
        self.engine.stop()
        job._thread.join(10)
        self.assertLess(time.monotonic() - t, 5)
        self.assertIsNotNone(job._proc.poll())

    def test_cancelled_before_pip_started(self):
        job = deps.InstallJob([sys.executable, "-c", "import time; time.sleep(30)"])
        job.cancel()
        job.start()
        job._thread.join(10)
        self.assertTrue(job.done)
        self.assertFalse(job.succeeded)


if __name__ == "__main__":
    unittest.main()
