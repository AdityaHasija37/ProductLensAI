import argparse

import uvicorn

from .main import create_app


def main():
    p = argparse.ArgumentParser(prog="python -m app_v2")
    p.add_argument("--host", default="127.0.0.1")
    p.add_argument("--port", type=int, default=8780)
    p.add_argument("--no-academic", action="store_true", help="do not serve the academic demo at /academic/")
    a = p.parse_args()
    uvicorn.run(create_app(academic=not a.no_academic), host=a.host, port=a.port, log_level="info")


if __name__ == "__main__":
    main()
