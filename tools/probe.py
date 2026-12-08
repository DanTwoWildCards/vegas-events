"""Probe each venue calendar page and report how its listings can be read.

    python tools/probe.py tools/venues.json > probe-report.json

For every venue: HTTP status, robots.txt verdict, schema.org Event count,
WordPress events API, iCal links, AEM model.json, Next.js data, ticket-vendor
links and any JSON/API URLs mentioned in the page. Read-only, one request at a
time, honest User-Agent.
"""
import json
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import urllib.robotparser
import socket

socket.setdefaulttimeout(30)  # robots.txt reads have no timeout of their own

UA = "VegasEventsBot/0.1 (personal event aggregator; respects robots.txt)"
VENDORS = ["ticketmaster.com", "livenation.com", "axs.com", "etix.com", "seetickets", "eventbrite",
           "ticketweb", "dice.fm", "tixr.com", "showclix", "universe.com", "vividseats", "seatgeek",
           "cirquedusoleil.com", "ticketsatwork", "front gate", "frontgatetickets"]
LD = re.compile(r'<script[^>]+application/ld\+json[^>]*>(.*?)</script>', re.S | re.I)
API = re.compile(r'["\'](https?://[^"\']+|/[^"\'\s]+)(?:\.json|/api/[^"\']*|/graphql[^"\']*)["\']', re.I)


def fetch(url, accept="*/*"):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": accept})
    try:
        with urllib.request.urlopen(req, timeout=25) as r:
            return r.status, r.geturl(), r.read(3_000_000).decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, url, ""
    except Exception as e:
        return 0, url, f"ERR {type(e).__name__}: {e}"


def robots_ok(url):
    p = urllib.parse.urlparse(url)
    rp = urllib.robotparser.RobotFileParser(f"{p.scheme}://{p.netloc}/robots.txt")
    try:
        rp.read()
        return rp.can_fetch(UA, url)
    except Exception:
        return None


def count_events(html):
    n = 0
    for blob in LD.findall(html):
        n += len(re.findall(r'"@type"\s*:\s*"[A-Za-z]*Event"', blob))
    return n


def probe(v):
    url = v["url"]
    out = {"name": v["name"], "url": url, "robots_ok": robots_ok(url)}
    status, final, html = fetch(url, "text/html")
    out.update(status=status, final_url=final, bytes=len(html))
    if html.startswith("ERR"):
        out["error"] = html[:160]
        html = ""
    low = html.lower()
    out["jsonld_events"] = count_events(html)
    out["ics_links"] = sorted(set(re.findall(r'href="([^"]+(?:\.ics|ical=1|webcal:[^"]*))"', html)))[:3]
    out["vendors"] = {d: low.count(d) for d in VENDORS if d in low}
    out["next_data"] = "__next_data__" in low
    out["nuxt"] = "__nuxt" in low
    out["api_hints"] = sorted({m for m in API.findall(html) if "event" in m.lower() or "show" in m.lower()})[:6]
    origin = "{0.scheme}://{0.netloc}".format(urllib.parse.urlparse(final))
    if "wp-content" in low:
        s, _, body = fetch(origin + "/wp-json/tribe/events/v1/events?per_page=1", "application/json")
        out["tribe_api"] = s == 200 and '"events"' in body
    if final.endswith(".html"):
        s, _, body = fetch(final[:-5] + ".model.json", "application/json")
        out["aem_model_json"] = s == 200 and body.lstrip().startswith("{")
        out["aem_model_bytes"] = len(body) if out["aem_model_json"] else 0
    return out


def main():
    venues = json.load(open(sys.argv[1]))["venues"]
    report = []
    for v in venues:
        r = probe(v)
        report.append(r)
        flags = [k for k in ("jsonld_events", "ics_links", "tribe_api", "aem_model_json", "next_data") if r.get(k)]
        print(f"{r['status']:>3} robots={r['robots_ok']!s:5} ld={r['jsonld_events']:<3} "
              f"{','.join(flags) or '-':30} {','.join(r['vendors']) or '-':30} {r['name']}", file=sys.stderr)
        time.sleep(1.5)
        sys.stdout.flush(); sys.stderr.flush()
    json.dump(report, sys.stdout, indent=1)


if __name__ == "__main__":
    main()
