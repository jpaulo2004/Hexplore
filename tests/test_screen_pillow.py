"""The offer to install Pillow in the new screen (Stage 14b, hexmap/screen/pillow.js):
tests in Google Chrome, skipped where Chrome isn't installed. No test runs pip."""

import unittest

import helpers  # noqa: F401
from chrome import CHROME, NO_CHROME, ScreenCase
from stage12_helpers import inventory_map
from test_pillow_offer import StandInPip

from hexmap import deps

WINDOW = "document.querySelector('.hx-install')"


@unittest.skipIf(CHROME is None, NO_CHROME)
class PillowOfferScreenTest(ScreenCase):
    """Yes, No, a success that goes on to the Open window, a failure, Cancel, and a second
    request while one runs, from Import Image... and the tag window's photo."""

    def prepare(self, engine):
        self.hs = inventory_map(engine.doc)
        self.native = engine.native = Asked()

    def pip(self, outcome="installed"):
        pip = StandInPip(self.tmp, outcome)
        self.addCleanup(pip.stop)
        return pip

    def import_image(self):
        self.page.eval("(hexplore.commands.run('file.import_image'), true)")

    def question(self):
        p = self.page
        p.wait("(() => { const d = [...document.querySelectorAll('.hx-shade')].pop(); "
               "return !!d && !!d.querySelector('.hx-dialog-text'); })()")
        return p.eval("""(() => { const d = [...document.querySelectorAll('.hx-shade')].pop();
            return [d.querySelector('.hx-dialog-title').textContent, d.querySelector('.hx-dialog-text').textContent,
              [...d.querySelectorAll('.hx-dialog-buttons button')].map(b => b.textContent)]; })()""")

    def answer(self, label):
        self.page.eval(f"""(() => {{ const d = [...document.querySelectorAll('.hx-shade')].pop();
            [...d.querySelectorAll('.hx-dialog-buttons button')].find(b => b.textContent === {label!r}).click();
            return true; }})()""")

    def test_yes_installs_then_the_open_window_comes_up(self):
        p, pip = self.page, self.pip()
        self.import_image()
        self.assertEqual(self.question(), ["Pillow needed", "This feature needs Pillow. Install it now?",
                                           ["Yes", "No"]])
        self.answer("Yes")
        p.wait(f"!!{WINDOW}")
        self.assertEqual(p.eval(f"[...{WINDOW}.children].slice(0, 3).map(e => e.textContent)"),
                         ["Installing Pillow", "Installing Pillow with pip...",
                          "You can keep working while this runs."])
        p.wait(f"{WINDOW}.querySelector('.hx-install-line').textContent === 'Collecting pillow'")
        self.assertEqual(p.eval(f"{WINDOW}.querySelector('button').textContent"), "Cancel")
        # The map can be used meanwhile: a hex is painted.
        self.assertFalse(p.eval("!!document.querySelector('.hx-shade')"))
        h = self.hs[70]
        p.key("2")
        p.wait("hexplore.frame.tool === 'paint'")
        p.click(*p.eval(f"hexplore.map.centerOf({h[0]}, {h[1]})"))
        p.settle()
        self.assertIsNotNone(self.on_engine(lambda e: e.doc.effective_fill(h)))
        # Asked again, its window shows: no second question, no second install.
        job = self.on_engine(lambda e: e.pillow_job)
        self.import_image()
        p.settle()
        self.assertFalse(p.eval("!!document.querySelector('.hx-shade')"))
        self.assertEqual(p.eval("document.querySelectorAll('.hx-install').length"), 1)
        self.assertIs(self.on_engine(lambda e: e.pillow_job), job)
        self.assertEqual(self.native.asked, [])
        pip.go()
        p.wait(f"!{WINDOW}")
        p.wait("hexplore.link.waiting.size === 0")
        p.settle()
        self.assertEqual(self.native.asked, ["image"])   # the Open window, once

    def test_no_asks_for_nothing(self):
        p = self.page
        self.pip()
        self.import_image()
        self.question()
        self.answer("No")
        p.settle()
        self.assertFalse(p.eval(f"!!{WINDOW} || !!document.querySelector('.hx-shade')"))
        self.assertIsNone(self.on_engine(lambda e: getattr(e, "pillow_job", None)))
        self.assertEqual(self.native.asked, [])

    def test_a_failure_says_how_to_do_it_by_hand(self):
        p, pip = self.page, self.pip("fail")
        self.import_image()
        self.question()
        self.answer("Yes")
        p.wait(f"!!{WINDOW}")
        pip.go()
        p.wait(f"!{WINDOW}")
        self.assertEqual(self.question(), [
            "Pillow install failed",
            "ERROR: No matching distribution found for pillow\n\nYou can install it yourself from a "
            f"terminal with:\n\n    {deps.manual_command()}\n\nThen restart the app.", ["OK"]])
        self.answer("OK")
        p.settle()
        self.assertEqual(self.native.asked, [])

    def test_cancel_stops_it_without_a_word(self):
        p = self.page
        self.pip()
        self.import_image()
        self.question()
        self.answer("Yes")
        p.wait(f"!!{WINDOW}")
        p.eval(f"({WINDOW}.querySelector('button').click(), window.__said = "
               f"{WINDOW}.querySelector('.hx-install-line').textContent, true)")
        self.assertEqual(p.eval("__said"), "Cancelling...")
        p.wait(f"!{WINDOW}")
        p.settle()
        self.assertFalse(p.eval("!!document.querySelector('.hx-shade')"))
        self.assertIsNotNone(self.on_engine(lambda e: e.pillow_job._proc.poll()))
        self.assertEqual(self.native.asked, [])

    def choose_a_photo(self):
        """The tag window, its Advanced ticked, and its photo's Choose... pressed."""
        p = self.page
        p.eval("(hexplore.tagPiece.newTag(null), true)")
        p.wait("!!document.querySelector('.hx-shade .hx-tag-photo-mode')")
        p.eval("""(() => { const d = document.querySelector('.hx-shade');
            d.querySelector('.hx-tag-switch').click();
            const b = d.querySelector('.hx-tag-photo-mode').parentNode.querySelector('button');
            if (b.disabled) throw new Error('Choose... is off');
            b.click(); return true; })()""")

    def test_the_tag_windows_photo_offers_it_too(self):
        p, pip = self.page, self.pip()
        self.choose_a_photo()
        self.assertEqual(self.question()[0], "Pillow needed")
        self.answer("Yes")
        p.wait(f"!!{WINDOW}")
        # Its window is over the tag window, which stays open: Cancel can be reached.
        self.assertTrue(p.eval(f"""(() => {{ const b = {WINDOW}.querySelector('button').getBoundingClientRect();
            return !!document.elementFromPoint(b.left + 5, b.top + 5).closest('.hx-install'); }})()"""))
        pip.go()
        p.wait(f"!{WINDOW}")
        p.wait("hexplore.link.waiting.size === 0")
        p.settle()
        self.assertEqual(self.native.asked, ["photo"])
        self.assertTrue(p.eval("!!document.querySelector('.hx-shade .hx-tag-photo-mode')"))

    def test_the_photo_isnt_asked_for_once_its_window_is_closed(self):
        p, pip = self.page, self.pip()
        self.choose_a_photo()
        self.question()
        self.answer("Yes")
        p.wait(f"!!{WINDOW}")
        self.answer("Cancel")   # the tag window's
        pip.go()
        p.wait(f"!{WINDOW}")
        p.settle()
        self.assertEqual(self.native.asked, [])


class Asked:
    """The system's Open windows: which were asked for; each is cancelled."""

    def __init__(self):
        self.asked = []

    def ask_image_path(self, start=None):
        self.asked.append("image")

    def ask_photo_path(self):
        self.asked.append("photo")


if __name__ == "__main__":
    unittest.main()
