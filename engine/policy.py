"""Source permissions: which URLs may be read, before anything is fetched.

- A domain blocklist (Baymard is on it by Aditya's standing rule: never fetch it automatically).
- robots.txt, checked through an injected checker before a URL is passed to any fetcher.
- Only http(s) URLs with a real host; no IP addresses or localhost.
"""

import ipaddress
import re
from urllib.parse import urlsplit, urlunsplit, parse_qsl, urlencode

BLOCKED_DOMAINS = frozenset({"baymard.com"})
_TRACKING = re.compile(r"^(utm_|fbclid$|gclid$|mc_|ref$|ref_src$)", re.I)


class PolicyRefusal(Exception):
    pass


def host_of(url):
    return (urlsplit(url).hostname or "").lower().rstrip(".")


def normalize_url(url):
    """Canonical form used for de-duplication: lowercase host, no fragment, no tracking parameters."""
    parts = urlsplit(url.strip())
    query = urlencode([(k, v) for k, v in parse_qsl(parts.query, keep_blank_values=True) if not _TRACKING.match(k)])
    path = parts.path or "/"
    if len(path) > 1 and path.endswith("/"):
        path = path[:-1]
    return urlunsplit((parts.scheme.lower(), (parts.hostname or "").lower(), path, query, ""))


def domain_blocked(url, blocked=BLOCKED_DOMAINS):
    host = host_of(url)
    return any(host == d or host.endswith("." + d) for d in blocked)


def url_problem(url, blocked=BLOCKED_DOMAINS):
    """None if the URL may be considered at all; otherwise the reason it may not."""
    parts = urlsplit(url)
    if parts.scheme not in ("http", "https"):
        return "not an http(s) URL"
    host = host_of(url)
    if not host or "." not in host or host == "localhost" or host.endswith(".localhost"):
        return "no public host"
    try:
        ipaddress.ip_address(host)
        return "IP addresses are not allowed"
    except ValueError:
        pass
    if domain_blocked(url, blocked):
        return "domain is on the blocklist"
    return None


def admit(url, robots_allowed, blocked=BLOCKED_DOMAINS):
    """Raise PolicyRefusal unless the URL passes the blocklist, host rules and robots.txt.

    `robots_allowed(url) -> bool` is injected: the live checker fetches robots.txt; tests use a fake.
    """
    problem = url_problem(url, blocked)
    if problem:
        raise PolicyRefusal(f"{url}: {problem}")
    if not robots_allowed(url):
        raise PolicyRefusal(f"{url}: disallowed by robots.txt")
    return normalize_url(url)


# ---- source quality, decided by code from the host name only (no model judgement)

_FORUM_HOSTS = frozenset({"reddit.com", "quora.com", "news.ycombinator.com", "stackexchange.com",
                          "stackoverflow.com", "medium.com", "substack.com"})
_GOV_ACADEMIC = re.compile(r"(\.(gov|edu|mil|int)$)|(\.(gov|edu|ac)\.[a-z]{2}$)")


def quality_tier(url, known=None):
    """One of: "government or academic", "forum or community", or "not classified".

    `known` can map more domains to tiers (industry research, reputable media, vendor) as they are reviewed;
    anything not reviewed stays "not classified" rather than being guessed.
    """
    host = host_of(url)
    for domain, tier in (known or {}).items():
        if host == domain or host.endswith("." + domain):
            return tier
    if _GOV_ACADEMIC.search(host):
        return "government or academic"
    if (any(host == d or host.endswith("." + d) for d in _FORUM_HOSTS)
            or host.split(".")[0] in ("forum", "forums", "community")):
        return "forum or community"
    return "not classified"
