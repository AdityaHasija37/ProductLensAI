"""Check a Supabase setup for ProductLens 2.0, without ever printing a key.

    .venv/bin/python -m app_v2.check_supabase

Reads SUPABASE_URL, SUPABASE_PUBLISHABLE_KEY and SUPABASE_SECRET_KEY from the environment or the git-ignored .env,
then checks:
  1. all three settings are present, and the two keys aren't swapped (a secret key must never reach browsers);
  2. sign-in answers with the publishable key, and email sign-in is on;
  3. the secret key can read the two tables (the SQL setup has been run);
  4. the publishable key, which every browser has, can NOT read either table (the lock-down works).
It only reads: nothing is created, changed or deleted. Exit code 0 means every check passed.
"""

import sys
from pathlib import Path

from .accounts import SupabaseConfig, urllib_http

ENV = Path(__file__).resolve().parent.parent / ".env"
TABLES = ("research", "shares")


def key_kind(key):
    if key.startswith("sb_publishable_"):
        return "publishable key"
    if key.startswith("sb_secret_"):
        return "secret key"
    if key.count(".") == 2 and key.startswith("eyJ"):
        return "legacy JWT key"
    return "unrecognised key"


def run(env, http=urllib_http, out=print):
    """Returns the number of failed checks."""
    failed = 0

    def report(ok, text, fix=None):
        nonlocal failed
        out(f"{'PASS' if ok else 'FAIL'}  {text}")
        if not ok:
            failed += 1
            if fix:
                out(f"      → {fix}")

    names = ("SUPABASE_URL", "SUPABASE_PUBLISHABLE_KEY", "SUPABASE_SECRET_KEY")
    missing = [n for n in names if not env.get(n, "").strip()]
    if missing:
        report(False, "settings present: missing " + ", ".join(missing),
               "add them to ProductLensAI/.env (copy .env.example); see docs/v2/SUPABASE-SETUP.md step 5")
        return failed
    try:
        cfg = SupabaseConfig.from_env(env)
    except ValueError as e:
        report(False, f"settings valid: {e}")
        return failed
    host = cfg.url.split("//", 1)[1]
    report(True, f"settings present for {host} (publishable: {key_kind(cfg.publishable_key)}, "
                 f"secret: {key_kind(cfg.secret_key)})")

    status, body = http("GET", f"{cfg.url}/auth/v1/settings", {"apikey": cfg.publishable_key})
    if status == 599:
        report(False, "sign-in service reachable", "check SUPABASE_URL and your internet connection; "
                                                  "a paused free project also fails here (restore it in the dashboard)")
        return failed
    report(status == 200, "sign-in service accepts the publishable key",
           "copy the publishable key again from Settings > API Keys")
    if status == 200 and isinstance(body, dict):
        report(bool((body.get("external") or {}).get("email")), "email sign-in is switched on",
               "Authentication > Sign In / Providers > Email: turn it on")
        if body.get("disable_signup"):
            report(False, "new users can sign up", "turn on 'Allow new users to sign up' in Authentication settings")
        out(f"NOTE  'Confirm email' is {'off' if body.get('mailer_autoconfirm') else 'on'}; either works")

    secret = {"apikey": cfg.secret_key}
    if not cfg.secret_key.startswith("sb_secret_"):
        secret["Authorization"] = f"Bearer {cfg.secret_key}"
    for table in TABLES:
        status, _ = http("GET", f"{cfg.url}/rest/v1/{table}?select=created_at&limit=1", secret)
        report(status == 200, f"table '{table}' exists and the secret key can read it",
               "run supabase/migrations/0001_productlens_v2.sql in the SQL Editor" if status in (404, 400)
               else "copy the secret key again from Settings > API Keys")

    for table in TABLES:
        status, _ = http("GET", f"{cfg.url}/rest/v1/{table}?select=created_at&limit=1",
                         {"apikey": cfg.publishable_key})
        report(status in (401, 403, 404), f"browsers can't read '{table}' with the public key",
               "STOP: the table is readable by anyone. Run the whole SQL file again; it switches row level "
               "security on and removes public access")

    out("NOTE  Not checkable from here: Site URL, Redirect URLs and email delivery. Check them by signing in "
        "(docs/v2/SUPABASE-SETUP.md step 7).")
    out("All checks passed." if not failed else f"{failed} check(s) failed.")
    return failed


def main():
    from .__main__ import load_dotenv
    return 1 if run(load_dotenv(ENV)) else 0


if __name__ == "__main__":
    sys.exit(main())
