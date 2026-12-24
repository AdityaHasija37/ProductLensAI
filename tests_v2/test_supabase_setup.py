"""The Supabase setup checker (python -m app_v2.check_supabase) reports each step and never prints a key.
Run: .venv/bin/python -m unittest tests_v2.test_supabase_setup -v"""

import unittest

from app_v2.check_supabase import run

URL = "https://abcdefghijklmnop.supabase.co"
PUB, SEC = "sb_publishable_PUBVALUE123", "sb_secret_SECVALUE456"
ENV = {"SUPABASE_URL": URL, "SUPABASE_PUBLISHABLE_KEY": PUB, "SUPABASE_SECRET_KEY": SEC}


def fake(tables_exist=True, locked=True, email_on=True, reachable=True):
    calls = []

    def http(method, url, headers, body=None, timeout=15):
        calls.append((method, url, headers))
        if not reachable:
            return 599, None
        if url.endswith("/auth/v1/settings"):
            ok = headers.get("apikey") == PUB
            return (200, {"external": {"email": email_on}, "disable_signup": False, "mailer_autoconfirm": False}) if ok else (401, None)
        if "/rest/v1/" in url:
            if headers.get("apikey") == SEC:
                return (200, []) if tables_exist else (404, {"code": "PGRST205"})
            return (401, {"code": "42501"}) if locked else (200, [])
        return 404, None
    return http, calls


class TestSetupChecker(unittest.TestCase):
    def check(self, env=ENV, **kw):
        lines = []
        http, calls = fake(**kw)
        failed = run(env, http=http, out=lines.append)
        text = "\n".join(lines)
        self.assertNotIn("PUBVALUE", text)
        self.assertNotIn("SECVALUE", text)
        return failed, text, calls

    def test_a_correct_setup_passes(self):
        failed, text, calls = self.check()
        self.assertEqual(failed, 0, text)
        self.assertIn("All checks passed.", text)
        self.assertTrue(all(c[0] == "GET" for c in calls))  # read-only

    def test_missing_settings(self):
        failed, text, _ = self.check(env={"SUPABASE_URL": URL})
        self.assertEqual(failed, 1)
        self.assertIn("SUPABASE_PUBLISHABLE_KEY", text)

    def test_swapped_keys_are_refused(self):
        failed, text, _ = self.check(env=dict(ENV, SUPABASE_PUBLISHABLE_KEY=SEC, SUPABASE_SECRET_KEY=PUB))
        self.assertEqual(failed, 1)
        self.assertIn("secret key", text)

    def test_sql_not_run(self):
        failed, text, _ = self.check(tables_exist=False)
        self.assertEqual(failed, 2)
        self.assertIn("0001_productlens_v2.sql", text)

    def test_tables_open_to_browsers_is_a_failure(self):
        failed, text, _ = self.check(locked=False)
        self.assertEqual(failed, 2)
        self.assertIn("STOP", text)

    def test_email_sign_in_off(self):
        failed, text, _ = self.check(email_on=False)
        self.assertEqual(failed, 1)

    def test_unreachable_project(self):
        failed, text, _ = self.check(reachable=False)
        self.assertEqual(failed, 1)
        self.assertIn("paused", text)


if __name__ == "__main__":
    unittest.main()
