"""Circa / The D / Golden Gate shared "Upcoming Events" page (public,
server-rendered; robots.txt allows it). Blocks look like:
<h3>Title</h3><div>December 18 | 3-9 PM</div><div>blurb</div> ... BUY TICKETS link.
"""
import datetime as dt
import html as H
import re
from .common import get
from ..model import Event, guess_category

URL = "https://www.circalasvegas.com/upcoming-events/"
BLOCK = re.compile(r'<div class="text">\s*<h3>(.*?)</h3>\s*<(?:div|p)[^>]*>(.*?)</(?:div|p)>(.*?)<div class="col', re.S)
SKIP = re.compile(r"^\s*(now|daily|every|through)\b", re.I)  # ongoing promos, not dated events
WHEN = re.compile(r"([A-Z][a-z]+)\.? (\d{1,2})(?:\s*[-–]\s*\d{1,2})?(?:,? (\d{4}))?"
                  r"\s*(?:\|\s*(\d{1,2})(?::(\d\d))?\s*(?:[-–]\s*\d{1,2}(?::\d\d)?\s*)?([AaPp])\.?[Mm])?")


def _clean(s):
    return re.sub(r"\s+", " ", H.unescape(re.sub(r"<[^>]+>", " ", s))).strip()


def fetch(name="circa", **_):
    page = get(URL, check_robots=True, min_gap=2.0)
    today = dt.date.today()
    out = []
    for title, when, rest in BLOCK.findall(page):
        when = _clean(when)
        m = WHEN.search(when)
        if not m or SKIP.match(when):
            continue
        mon, day, year, hh, mm, ap = m.groups()
        try:
            month = dt.datetime.strptime(mon[:3], "%b").month
        except ValueError:
            continue
        y = int(year) if year else today.year + (1 if month < today.month - 1 else 0)
        h = (int(hh) % 12 + (12 if ap and ap.lower() == "p" else 0)) if hh else 0
        link = re.search(r'href="([^"]+)"[^>]*>\s*(?:BUY|GET|RESERVE|LEARN)', rest, re.I)
        title = _clean(title)
        out.append(Event(title=title, start=dt.datetime(y, month, int(day), h, int(mm or 0)).isoformat(),
                         venue="Circa / Downtown", postal_code="89101", address="8 Fremont St",
                         category=guess_category(title, _clean(rest)[:200]),
                         url=link.group(1) if link else URL, source=name))
    return out
