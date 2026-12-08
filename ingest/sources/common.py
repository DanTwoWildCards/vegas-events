import json
import time
import urllib.parse
import urllib.request
import urllib.robotparser
import socket

socket.setdefaulttimeout(30)  # robots.txt reads have no timeout of their own
from functools import lru_cache

USER_AGENT = "VegasEventsBot/0.1 (personal event aggregator; respects robots.txt)"
_last_hit = {}


def _polite(host, min_gap=1.0):
    """At most one request per `min_gap` seconds to any one host."""
    wait = _last_hit.get(host, 0) + min_gap - time.time()
    if wait > 0:
        time.sleep(wait)
    _last_hit[host] = time.time()


@lru_cache(maxsize=None)
def _robots(origin):
    # Fetch robots.txt with our own User-Agent: RobotFileParser.read() sends
    # Python's default UA, which some firewalls refuse, and then treats the
    # refusal as "disallow everything".
    rp = urllib.robotparser.RobotFileParser(origin + "/robots.txt")
    req = urllib.request.Request(origin + "/robots.txt", headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            rp.parse(r.read().decode("utf-8", "replace").splitlines())
    except urllib.error.HTTPError as e:
        if e.code in (401, 403):
            rp.disallow_all = True
        else:
            rp.allow_all = True  # no robots.txt: everything allowed
    except Exception:
        return None
    return rp


def allowed(url):
    p = urllib.parse.urlparse(url)
    rp = _robots(f"{p.scheme}://{p.netloc}")
    return True if rp is None else rp.can_fetch(USER_AGENT, url)


def get(url, params=None, check_robots=False, min_gap=1.0, retries=3):
    if params:
        url += ("&" if "?" in url else "?") + urllib.parse.urlencode(params)
    if check_robots and not allowed(url):
        raise PermissionError(f"robots.txt disallows {url}")
    host = urllib.parse.urlparse(url).netloc
    for attempt in range(retries):
        _polite(host, min_gap)
        req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "*/*"})
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return r.read().decode("utf-8", "replace")
        except urllib.error.HTTPError as e:
            if e.code in (429, 502, 503, 504) and attempt < retries - 1:
                time.sleep(5 * (attempt + 1))
                continue
            raise
        except (TimeoutError, urllib.error.URLError) as e:
            if attempt < retries - 1:
                print(f"  retrying after {type(e).__name__}")
                time.sleep(5 * (attempt + 1))
                continue
            raise


def get_json(url, params=None, **kw):
    return json.loads(get(url, params, **kw))
