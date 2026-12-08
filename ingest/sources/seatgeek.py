"""SeatGeek Platform API (client_id from seatgeek.com/account/develop).

Adds AXS-ticketed and resale-only events that Ticketmaster lacks
(e.g. some Venetian, Wynn, Resorts World and Sphere listings).
"""
import datetime as dt
import os
from .common import get_json
from ..model import Event, guess_category

API = "https://api.seatgeek.com/2/events"


def fetch(days=90, **_):
    cid = os.environ.get("SEATGEEK_CLIENT_ID")
    if not cid:
        print("  seatgeek: SEATGEEK_CLIENT_ID not set, skipping")
        return []
    out = []
    today = dt.date.today()
    # The API stops paging around 5,000 results, so ask for two weeks at a time.
    for offset in range(0, days, 14):
        out += _window(cid, today + dt.timedelta(days=offset), today + dt.timedelta(days=min(offset + 14, days)))
    return [e for e in out if e.start]


def _window(cid, a, b):
    out, page = [], 1
    while True:
        data = get_json(API, {
            "client_id": cid, "lat": 36.1147, "lon": -115.1728, "range": "35mi",
            "datetime_local.gte": a.isoformat(),
            "datetime_local.lt": b.isoformat(),
            "per_page": 100, "page": page, "sort": "datetime_local.asc",
        }, min_gap=0.5)
        for e in data.get("events", []):
            v = e.get("venue", {})
            loc = v.get("location", {})
            tax = " ".join(t.get("name", "") for t in e.get("taxonomies", []))
            low = (e.get("stats") or {}).get("lowest_price")
            out.append(Event(
                title=e.get("title", ""), start=e.get("datetime_local") or "",
                venue=v.get("name", ""), address=v.get("address", ""),
                postal_code=v.get("postal_code", ""), lat=loc.get("lat"), lng=loc.get("lon"),
                category=guess_category(e.get("type", ""), tax), price=f"${low}+" if low else "",
                url=e.get("url", ""), image=(e.get("performers") or [{}])[0].get("image") or "",
                source="seatgeek",
            ))
        meta = data.get("meta", {})
        if page * 100 >= meta.get("total", 0) or page >= 50:
            break
        page += 1
    return out
