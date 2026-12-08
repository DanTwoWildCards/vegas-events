"""WordPress sites running "The Events Calendar" expose a public REST API at
/wp-json/tribe/events/v1/events. Many local venues and calendars use it.
One adapter, many sites: list each base URL in sources.json.
"""
import datetime as dt
from .common import get_json
from ..model import Event, guess_category


def fetch(base_url, name, days=90, **_):
    url = base_url.rstrip("/") + "/wp-json/tribe/events/v1/events"
    today = dt.date.today()
    out, page = [], 1
    while True:
        data = get_json(url, {
            "start_date": today.isoformat(),
            "end_date": (today + dt.timedelta(days=days)).isoformat(),
            "per_page": 50, "page": page,
        }, check_robots=True, min_gap=2.0)
        for e in data.get("events", []):
            v = e.get("venue") or {}
            if isinstance(v, list):
                v = v[0] if v else {}
            cats = " ".join(c.get("name", "") for c in e.get("categories", []))
            tz = e.get("timezone") or "America/Los_Angeles"
            start = e.get("start_date", "").replace(" ", "T")
            out.append(Event(
                title=_clean(e.get("title", "")), start=start + _offset(start, tz),
                end=e.get("end_date", "").replace(" ", "T"),
                venue=_clean(v.get("venue", "")), address=v.get("address", ""),
                postal_code=v.get("zip", ""), lat=v.get("geo_lat"), lng=v.get("geo_lng"),
                category=guess_category(cats, e.get("title", "")), price=e.get("cost", ""),
                url=e.get("website") or e.get("url", ""),
                image=(e.get("image") or {}).get("url", "") if isinstance(e.get("image"), dict) else "",
                source=name,
            ))
        if page >= data.get("total_pages", 1) or page >= 40:
            break
        page += 1
    return out


def _offset(local_iso, tz):
    try:
        from zoneinfo import ZoneInfo
        d = dt.datetime.fromisoformat(local_iso).replace(tzinfo=ZoneInfo(tz))
        o = d.strftime("%z")
        return o[:3] + ":" + o[3:]
    except Exception:
        return "-08:00"


def _clean(s):
    import html
    return html.unescape(s or "").strip()
