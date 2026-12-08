"""Lee's Family Forum (formerly Dollar Loan Center), Henderson.
Reads the public, server-rendered "Up Coming Events" list on /events-filter/,
lines like "Dec 9, 2026 7pm Silver Knights vs Condors". robots.txt allows it.
"""
import datetime as dt
import html as H
import re
from .common import get
from ..model import Event, guess_category

URL = "https://leesfamilyforum.com/events-filter/"
VENUE = "Lee's Family Forum"
ROW = re.compile(r"([A-Z][a-z]{2}) (\d{1,2}), (\d{4}) (\d{1,2})(?::(\d\d))?\s*([ap]m)\s+(.+?)"
                 r"(?=\s+[A-Z][a-z]{2} \d{1,2}, \d{4} \d|\s+Previous\b|$)")


def text(page):
    t = re.sub(r"<script.*?</script>|<style.*?</style>", " ", page, flags=re.S)
    t = re.sub(r"<[^>]+>", " ", t)
    return re.sub(r"\s+", " ", H.unescape(t))


def fetch(name="lees-family-forum", **_):
    t = text(get(URL, check_robots=True, min_gap=2.0))
    if "Up Coming Events" in t:
        t = t[t.find("Up Coming Events"):]
    out, seen = [], set()
    for mon, day, year, hh, mm, ap, title in ROW.findall(t):
        h = int(hh) % 12 + (12 if ap == "pm" else 0)
        d = dt.datetime.strptime(f"{mon} {day} {year}", "%b %d %Y").replace(hour=h, minute=int(mm or 0))
        title = title.strip()
        if (d, title) in seen:
            continue
        seen.add((d, title))
        out.append(Event(title=title, start=d.isoformat(), venue=VENUE, address="200 S Green Valley Pkwy",
                         postal_code="89012", category=guess_category(title, "sports" if " vs " in title else ""),
                         url=URL, source=name))
    return out
