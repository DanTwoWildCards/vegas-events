"""Save raw HTML (and robots.txt) of candidate calendar pages so readers can be
written against real markup. Writes snapshots/<slug>.html and snapshots/index.json.

    python tools/snapshot.py URL [URL ...]
"""
import json
import pathlib
import re
import socket
import sys
import urllib.error
import urllib.parse
import urllib.request

socket.setdefaulttimeout(30)
UA = "VegasEventsBot/0.1 (personal event aggregator; respects robots.txt)"
OUT = pathlib.Path("snapshots")


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    try:
        with urllib.request.urlopen(req) as r:
            return r.status, r.geturl(), r.read(4_000_000).decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, url, ""
    except Exception as e:
        return 0, url, f"{type(e).__name__}: {e}"


OUT.mkdir(exist_ok=True)
index = []
for url in sys.argv[1:]:
    p = urllib.parse.urlparse(url)
    slug = re.sub(r"[^a-z0-9]+", "-", (p.netloc + p.path).lower()).strip("-")[:80]
    rs, _, robots = get(f"{p.scheme}://{p.netloc}/robots.txt")
    s, final, html = get(url)
    (OUT / f"{slug}.html").write_text(html)
    (OUT / f"{slug}.robots.txt").write_text(robots if rs == 200 else f"HTTP {rs}")
    index.append({"url": url, "final": final, "status": s, "bytes": len(html), "robots_status": rs, "file": slug})
    print(s, rs, len(html), url, flush=True)
(OUT / "index.json").write_text(json.dumps(index, indent=1))
