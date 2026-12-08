"""Category clean-up that needs the whole dataset, run after de-duplication.

Rule (Dan, 2026-12-08): a recurring event (3+ nights at the same venue in
the window) that is tagged Concerts but is not a concert by the named
performer becomes Shows. A named headliner's residency (Donny Osmond,
Eagles at Sphere) stays Concerts; tributes, production shows, revues,
magic and mentalist acts move to Shows.

categories.json holds hand overrides: title substring -> category. They win
over every rule, for any event, recurring or not.
"""
import json
import pathlib
import re
from collections import Counter

ROOT = pathlib.Path(__file__).resolve().parent.parent
RECURRING = 3
PRODUCTION = re.compile(
    r"tribute|experience|\bthe music of\b|\bsalute\b|\blegends?\b|\b(?:ikons|icons)\b|\brevue\b|"
    r"extreme|\bvinyl\b|rock vault|\bmagic|magician|mentalist|illusion|\bwonder\b|cirque|"
    r"\bshow\b|\bthe king\b|\blive!|holiday classics|naughty or nice|impersonat|\bawakening\b", re.I)
_STOP = {"the", "at", "las", "vegas", "resort", "casino", "hotel", "and", "theater", "theatre",
         "showroom", "live", "spa", "suites", "all", "suite", "in", "of", "&"}


def load_overrides():
    p = ROOT / "categories.json"
    if not p.exists():
        return []
    rules = json.loads(p.read_text()).get("overrides", {})
    return [(k.lower(), v) for k, v in rules.items()]


def venue_words(venue):
    v = (venue or "").lower().replace("’", "").replace("'", "")
    return {w for w in re.findall(r"[a-z0-9]+", v) if w not in _STOP}


def venue_key(venue):
    words = sorted(venue_words(venue))
    return words[0] if words else ""


def title_key(title):
    t = re.sub(r"\b(live|at|in|las vegas|tickets?)\b.*$", "", (title or "").lower())
    return re.sub(r"[^a-z0-9]+", "", t)[:24]


def apply(events):
    overrides = load_overrides()
    runs = Counter((title_key(e["title"]), venue_key(e["venue"])) for e in events)
    moved = 0
    for e in events:
        low = e["title"].lower()
        hit = next((cat for key, cat in overrides if key in low), None)
        if hit:
            e["category"] = hit
            continue
        if (e["category"] == "Concerts" and runs[(title_key(e["title"]), venue_key(e["venue"]))] >= RECURRING
                and PRODUCTION.search(e["title"])):
            e["category"] = "Shows"
            moved += 1
    return moved
