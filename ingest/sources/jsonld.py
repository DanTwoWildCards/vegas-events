"""Read schema.org Event markup (JSON-LD) from a venue's public calendar page.

Most venue sites embed this for Google's event search, so it is the most
reliable "scrape": structured, published on purpose, and stable across
redesigns. Only used where robots.txt allows and no API/feed exists.
"""
import html
import json
import re
from .common import get
from ..model import Event, guess_category

_LD = re.compile(r'<script[^>]+application/ld\+json[^>]*>(.*?)</script>', re.S | re.I)


def fetch(url, name, default_venue="", **_):
    page = get(url, check_robots=True, min_gap=3.0)
    out = []
    for blob in _LD.findall(page):
        try:
            data = json.loads(html.unescape(blob.strip()))
        except ValueError:
            continue
        for item in _walk(data):
            t = item.get("@type")
            types = t if isinstance(t, list) else [t]
            if not any(str(x).endswith("Event") for x in types) or not item.get("startDate"):
                continue
            loc = item.get("location") or {}
            if isinstance(loc, list):
                loc = loc[0] if loc else {}
            addr = loc.get("address") or {}
            if isinstance(addr, str):
                addr = {"streetAddress": addr}
            geo = loc.get("geo") or {}
            offers = item.get("offers") or {}
            if isinstance(offers, list):
                offers = offers[0] if offers else {}
            img = item.get("image")
            if isinstance(img, list):
                img = img[0] if img else ""
            if isinstance(img, dict):
                img = img.get("url", "")
            out.append(Event(
                title=html.unescape(item.get("name", "")), start=item["startDate"],
                end=item.get("endDate", ""), venue=loc.get("name") or default_venue,
                address=addr.get("streetAddress", ""), postal_code=str(addr.get("postalCode", "")),
                lat=geo.get("latitude"), lng=geo.get("longitude"),
                category=guess_category(" ".join(types), item.get("name", "")),
                price=f"${offers['price']}" if offers.get("price") else "",
                url=item.get("url") or offers.get("url") or url, image=img or "", source=name,
            ))
    return out


def _walk(x):
    if isinstance(x, dict):
        yield x
        for v in x.values():
            yield from _walk(v)
    elif isinstance(x, list):
        for v in x:
            yield from _walk(v)
