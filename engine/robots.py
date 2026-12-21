"""robots.txt checks, done by ProductLens itself before a URL is handed to any fetcher.

The fetch of robots.txt is injected (`fetch_robots(origin) -> (status, text)`), so tests never touch the network.
Rules: 404 means no restrictions; 401/403, other errors, timeouts and unreadable files all mean "do not fetch".
Both our own user agent and Anthropic's fetcher user agent must be allowed.
"""

from urllib.parse import urlsplit
from urllib.robotparser import RobotFileParser

USER_AGENTS = ("ProductLensAI", "Claude-User")


def _urllib_fetch(origin, timeout=8):
    import urllib.error
    import urllib.request
    req = urllib.request.Request(origin + "/robots.txt", headers={"User-Agent": "ProductLensAI/2.0 (robots check)"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, r.read(500_000).decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, ""


class RobotsChecker:
    def __init__(self, fetch_robots=_urllib_fetch, user_agents=USER_AGENTS):
        self.fetch_robots, self.user_agents, self.cache = fetch_robots, user_agents, {}

    def _parser(self, origin):
        if origin not in self.cache:
            try:
                status, text = self.fetch_robots(origin)
            except Exception:
                status, text = None, ""
            if status == 404:
                self.cache[origin] = "allow_all"
            elif status == 200:
                rp = RobotFileParser()
                rp.parse(text.splitlines())
                self.cache[origin] = rp
            else:
                self.cache[origin] = "deny_all"
        return self.cache[origin]

    def __call__(self, url):
        parts = urlsplit(url)
        p = self._parser(f"{parts.scheme}://{parts.netloc}")
        if p == "allow_all":
            return True
        if p == "deny_all":
            return False
        return all(p.can_fetch(ua, url) for ua in self.user_agents)
