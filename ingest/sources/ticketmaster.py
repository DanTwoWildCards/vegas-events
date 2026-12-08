"""Ticketmaster Discovery API v2 (free key: developer.ticketmaster.com).

Covers most Strip casino showrooms, arenas (T-Mobile, Allegiant, MGM Grand
Garden, Dolby Live, Michelob Ultra Arena), Sphere and many off-Strip venues.
Limits: 5,000 calls/day, 5 req/s, and no paging past item 1,000 per query,
so we query one week at a time.
"""
import datetime as dt
import os
from .common import get_json
from ..model import Event, guess_category

API = "https://app.ticketmaster.com/discovery/v2/events.json"
CENTER = "36.1147,-115.1728"   # Strip, near Flamingo Rd
RADIUS_MI = 35                 # whole valley incl. Henderson, Boulder City


def fetch(days=90, **_):
    key = os.environ.get("TICKETMASTER_API_KEY")
    if not key:
        print("  ticketmaster: TICKETMASTER_API_KEY not set, skipping")
        return []
    out = []
    start = dt.datetime.utcnow().replace(microsecond=0)
    for week in range(0, days, 7):
        a = start + dt.timedelta(days=week)
        b = a + dt.timedelta(days=7)
        page = 0
        while True:
            data = get_json(API, {
                "apikey": key, "latlong": CENTER, "radius": RADIUS_MI, "unit": "miles",
                "startDateTime": a.isoformat() + "Z", "endDateTime": b.isoformat() + "Z",
                "size": 200, "page": page, "sort": "date,asc", "locale": "*",
            }, min_gap=0.25)
            for e in data.get("_embedded", {}).get("events", []):
                ev = _convert(e)
                if ev:
                    out.append(ev)
            info = data.get("page", {})
            page += 1
            if page >= info.get("totalPages", 0) or (page + 1) * 200 > 1000:
                break
    return out


def _convert(e):
    dates = e.get("dates", {}).get("start", {})
    start = dates.get("dateTime")  # UTC
    if not start:
        if not dates.get("localDate"):
            return None
        start = dates["localDate"] + "T" + dates.get("localTime", "00:00:00")
    venues = e.get("_embedded", {}).get("venues", [{}])
    v = venues[0] if venues else {}
    loc = v.get("location", {})
    cls = (e.get("classifications") or [{}])[0]
    seg = cls.get("segment", {}).get("name", "")
    genre = cls.get("genre", {}).get("name", "")
    prices = e.get("priceRanges") or []
    price = f"${prices[0]['min']:.0f}+" if prices and prices[0].get("min") else ""
    imgs = sorted(e.get("images", []), key=lambda i: i.get("width", 0))
    cat = {"Sports": "Sports", "Music": "Concerts"}.get(seg) or guess_category(seg, genre, e.get("name"))
    return Event(
        title=e.get("name", ""), start=start, venue=v.get("name", ""),
        address=(v.get("address") or {}).get("line1", ""), postal_code=v.get("postalCode", ""),
        lat=loc.get("latitude"), lng=loc.get("longitude"),
        category=cat, price=price, url=e.get("url", ""),
        image=imgs[len(imgs) // 2]["url"] if imgs else "", source="ticketmaster",
    )
