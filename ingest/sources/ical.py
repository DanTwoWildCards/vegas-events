"""Generic iCalendar (.ics) feed reader. Used for city/county calendars
(City of Las Vegas, Henderson, North Las Vegas, Clark County parks) and any
venue that publishes a subscribe link. Stdlib only; handles the common cases.
"""
import datetime as dt
import re
from zoneinfo import ZoneInfo
from .common import get
from ..model import Event, guess_category

LV = ZoneInfo("America/Los_Angeles")


def fetch(url, name, default_venue="", days=90, **_):
    text = get(url, check_robots=True, min_gap=2.0)
    text = re.sub(r"\r?\n[ \t]", "", text)  # unfold continuation lines
    horizon = dt.datetime.now(LV) + dt.timedelta(days=days)
    out = []
    for block in text.split("BEGIN:VEVENT")[1:]:
        f = {}
        for line in block.split("END:VEVENT")[0].splitlines():
            if ":" in line:
                k, v = line.split(":", 1)
                f.setdefault(k.split(";")[0].upper(), (k, v))
        start = _dt(f.get("DTSTART"))
        if not start or start < dt.datetime.now(LV) - dt.timedelta(hours=6) or start > horizon:
            continue
        loc = _unesc(f.get("LOCATION", ("", ""))[1])
        venue = loc.split(",")[0] if loc else default_venue
        out.append(Event(
            title=_unesc(f.get("SUMMARY", ("", ""))[1]), start=start.isoformat(),
            end=(_dt(f.get("DTEND")) or start).isoformat(), venue=venue, address=loc,
            category=guess_category(f.get("CATEGORIES", ("", ""))[1], f.get("SUMMARY", ("", ""))[1]),
            url=f.get("URL", ("", ""))[1] or url, source=name,
        ))
    return out


def _dt(kv):
    if not kv:
        return None
    k, v = kv
    v = v.strip()
    try:
        if len(v) == 8:
            return dt.datetime.strptime(v, "%Y%m%d").replace(tzinfo=LV)
        if v.endswith("Z"):
            return dt.datetime.strptime(v, "%Y%m%dT%H%M%SZ").replace(tzinfo=dt.timezone.utc).astimezone(LV)
        m = re.search(r"TZID=([^;:]+)", k)
        tz = ZoneInfo(m.group(1)) if m else LV
        return dt.datetime.strptime(v, "%Y%m%dT%H%M%S").replace(tzinfo=tz)
    except Exception:
        return None


def _unesc(s):
    return s.replace("\\,", ",").replace("\\;", ";").replace("\\n", " ").replace("\\\\", "\\").strip()
