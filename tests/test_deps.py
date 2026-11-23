import os
import sys
import time
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from hexmap import deps  # noqa: E402


class InstallJobTest(unittest.TestCase):
    def run_job(self, code):
        job = deps.InstallJob([sys.executable, "-c", code])
        job.start()
        deadline = time.time() + 20
        while not job.done and time.time() < deadline:
            time.sleep(0.02)
        return job

    def test_success(self):
        job = self.run_job("print('Collecting pillow'); print('Successfully installed pillow')")
        self.assertTrue(job.succeeded)
        self.assertEqual(job.last_line(), "Successfully installed pillow")

    def test_failure_summary_prefers_error_lines(self):
        job = self.run_job("import sys; print('working'); print('ERROR: No matching "
                           "distribution'); sys.exit(1)")
        self.assertFalse(job.succeeded)
        self.assertIn("ERROR: No matching distribution", job.summary())

    def test_missing_program(self):
        job = deps.InstallJob(["/no/such/python", "-m", "pip"])
        job.start()
        job._thread.join(10)
        self.assertFalse(job.succeeded)
        self.assertTrue(job.summary())

    def test_cancel(self):
        job = deps.InstallJob([sys.executable, "-c", "import time; time.sleep(30)"])
        job.start()
        time.sleep(0.3)
        job.cancel()
        job._thread.join(10)
        self.assertTrue(job.done)
        self.assertFalse(job.succeeded)

    def test_install_command_and_manual_hint(self):
        self.assertEqual(deps.INSTALL_COMMAND[1:], ("-m", "pip", "install", "pillow"))
        self.assertEqual(deps.INSTALL_COMMAND[0], sys.executable)
        self.assertIn("-m pip install pillow", deps.manual_command())


if __name__ == "__main__":
    unittest.main()
