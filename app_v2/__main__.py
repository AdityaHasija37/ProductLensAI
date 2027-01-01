import argparse
import logging
import os
from pathlib import Path

import uvicorn

from .accounts import SupabaseAuth, SupabaseConfig, SupabaseRepo
from .main import create_app


def load_dotenv(path):
    """Read KEY=VALUE lines from a local .env (git-ignored) without printing anything."""
    env = dict(os.environ)
    if path.is_file():
        for line in path.read_text().splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                env.setdefault(k.strip(), v.strip().strip('"').strip("'"))
    return env


def accounts_from_env(env):
    cfg = SupabaseConfig.from_env(env)
    if not cfg:
        return None
    return {"auth": SupabaseAuth(cfg), "repo": SupabaseRepo(cfg), "public": cfg.public()}


class DropQueryStrings(logging.Filter):
    """Access logs keep the path but never the query string: sign-in links carry one-time codes there."""

    def filter(self, record):
        args = record.args
        if isinstance(args, tuple) and len(args) >= 3 and isinstance(args[2], str) and "?" in args[2]:
            record.args = args[:2] + (args[2].split("?", 1)[0] + "?…",) + args[3:]
        return True


def main():
    p = argparse.ArgumentParser(prog="python -m app_v2")
    p.add_argument("--host", default="127.0.0.1")
    p.add_argument("--port", type=int, default=8780)
    p.add_argument("--no-academic", action="store_true", help="do not serve the academic demo at /academic/")
    a = p.parse_args()
    accounts = accounts_from_env(load_dotenv(Path(__file__).resolve().parent.parent / ".env"))
    print(f"accounts: {'on (Supabase)' if accounts else 'off (no SUPABASE_* settings)'}")
    config = uvicorn.Config(create_app(academic=not a.no_academic, accounts=accounts), host=a.host, port=a.port,
                            log_level="info")  # configures logging, so the filter is added after it
    logging.getLogger("uvicorn.access").addFilter(DropQueryStrings())
    uvicorn.Server(config).run()


if __name__ == "__main__":
    main()
