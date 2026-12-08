"""Run every enabled source, normalize, dedupe, tag area, write events.json.

    python -m ingest.run                 # all enabled sources, next 90 days
    python -m ingest.run --days 30 --out web/events.json
"""
import argparse
import datetime as dt
import importlib
import json
import os
import pathlib
import traceback

from .areas import area_for, AREAS
from .model import CATEGORIES
from . import categorize

ROOT = pathlib.Path(__file__).resolve().parent.parent
# Lower number wins when the same event comes from several sources.
PRIORITY = {"ticketmaster": 0, "seatgeek": 1}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--days", type=int, default=90)
    ap.add_argument("--config", default=str(ROOT / "sources.json"))
    ap.add_argument("--out", default=str(ROOT / "web" / "events.json"))
    args = ap.parse_args()

    config = json.loads(pathlib.Path(args.config).read_text())
    events, report = [], []
    for src in config["sources"]:
        if not src.get("enabled", True):
            continue
        name = src["name"]
        print(f"- {name}")
        try:
            mod = importlib.import_module(f".sources.{src['adapter']}", __package__)
            got = mod.fetch(days=args.days, **{k: v for k, v in src.items() if k not in ("adapter", "enabled", "notes", "tier")})
            events += got
            report.append({"source": name, "ok": True, "count": len(got)})
            print(f"  {len(got)} events")
        except Exception as e:  # one broken source must never sink the run
            traceback.print_exc()
            report.append({"source": name, "ok": False, "error": str(e)[:200]})

    merged = merge_near_duplicates(dedupe(events))
    for e in merged:
        e["area"] = area_for(e["venue"], e["postal_code"], e["address"], e.get("lat"), e.get("lng"))
    print(f"Recategorized {categorize.apply(merged)} recurring non-headliner events as Shows")
    for e in merged:
        for f in ("image", "lat", "lng", "end"):  # not used by the app; keeps events.json small
            e.pop(f, None)
    merged.sort(key=lambda e: (e["start"], e["title"]))

    # Keep the last good data if every source failed (e.g. network outage).
    out = pathlib.Path(args.out)
    if not merged and out.exists():
        print("No events fetched; keeping previous file.")
        return
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({
        "generated": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "areas": AREAS, "categories": CATEGORIES, "sources": report, "events": merged,
    }, indent=1))
    print(f"Wrote {len(merged)} events ({len(events)} before dedupe) to {out}")


def dedupe(events):
    by_key = {}
    for ev in events:
        if not ev.title or not ev.start:
            continue
        k = ev.key()
        rank = PRIORITY.get(ev.source, 5)
        cur = by_key.get(k)
        link = {"name": ev.source, "url": ev.url}
        if cur is None:
            d = ev.to_dict()
            d["sources"], d["_rank"] = [link], rank
            by_key[k] = d
            continue
        cur["sources"].append(link)
        if rank < cur["_rank"]:  # better source: take its core fields, keep the links
            links = cur["sources"]
            cur.update(ev.to_dict())
            cur["sources"], cur["_rank"] = links, rank
        for f in ("image", "price", "postal_code", "lat", "lng", "address"):
            if not cur.get(f):
                cur[f] = getattr(ev, f)
    for d in by_key.values():
        d.pop("_rank", None)

    return list(by_key.values())


def merge_near_duplicates(events):
    """Second pass: the same show listed by two sources under different names,
    e.g. "Chicago (Band)" at "Venetian Theatre at the Venetian Resort" and
    "Chicago Live at The Venetian Theatre" at "The Venetian Resort Las Vegas".
    Same night, same start time, a venue word in common, and one title key a prefix
    of the other."""
    groups = {}
    for e in events:
        groups.setdefault(e["start"][:16], []).append(e)
    out = []
    for group in groups.values():
        kept = []
        for e in sorted(group, key=lambda x: PRIORITY.get(x["source"], 5)):
            tk = categorize.title_key(e["title"])
            vw = categorize.venue_words(e["venue"])
            twin = next((k for k in kept if len(tk) >= 4 and len(k["_tk"]) >= 4
                         and (tk.startswith(k["_tk"]) or k["_tk"].startswith(tk)
                              or len(os.path.commonprefix([tk, k["_tk"]])) >= 8)
                         and vw & categorize.venue_words(k["venue"])), None)
            if twin:
                twin["sources"] += [s for s in e["sources"] if s not in twin["sources"]]
                for f in ("price", "postal_code", "address"):
                    if not twin.get(f):
                        twin[f] = e.get(f)
            else:
                e["_tk"] = tk
                kept.append(e)
        out += kept
    for e in out:
        e.pop("_tk", None)
    return out


if __name__ == "__main__":
    main()
