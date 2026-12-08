"""The normalized event record every source adapter produces."""
from dataclasses import dataclass, field, asdict
import datetime as dt
import hashlib
import re
from zoneinfo import ZoneInfo

LV = ZoneInfo("America/Los_Angeles")

CATEGORIES = ["Concerts", "Shows", "Comedy", "Sports", "Family", "Festivals & Seasonal", "Nightlife", "Other"]


@dataclass
class Event:
    title: str
    start: str                 # ISO 8601 with offset, e.g. 2026-12-08T19:30:00-08:00
    venue: str
    source: str                # adapter name, e.g. "ticketmaster"
    url: str                   # where the user buys tickets / reads more
    end: str = ""
    address: str = ""
    postal_code: str = ""
    lat: float | None = None
    lng: float | None = None
    category: str = "Other"
    price: str = ""
    image: str = ""
    area: str = ""
    sources: list = field(default_factory=list)  # filled in by dedupe

    def __post_init__(self):
        # Every start/end becomes Las Vegas local time with offset, so "date"
        # is the night the show happens, whatever zone the source used.
        self.start, self.end = to_local(self.start), to_local(self.end)

    @property
    def date(self):
        return self.start[:10]

    def key(self):
        """Dedupe key: same venue + same day + similar title."""
        return "|".join([_norm(self.venue)[:20], self.date, _norm(self.title)[:24]])

    def id(self):
        return hashlib.sha1(self.key().encode()).hexdigest()[:12]

    def to_dict(self):
        d = asdict(self)
        d["id"] = self.id()
        d["date"] = self.date
        return d


def to_local(s):
    if not s:
        return ""
    try:
        d = dt.datetime.fromisoformat(s.replace("Z", "+00:00"))
    except ValueError:
        return s
    d = d.replace(tzinfo=LV) if d.tzinfo is None else d.astimezone(LV)
    return d.isoformat()


_STOP = re.compile(r"\b(the|at|presents|live|in concert|las vegas|tickets?)\b")


def _norm(s):
    s = (s or "").lower()
    s = _STOP.sub(" ", s)
    return re.sub(r"[^a-z0-9]+", "", s)


def guess_category(*labels):
    text = " ".join(l for l in labels if l).lower()
    rules = [
        ("Comedy", ["comedy", "comedian", "stand-up", "improv"]),
        ("Sports", ["sport", "sports", "lacrosse", "volleyball", "wrestling", "nll", "nhl", "nfl", "nba", "wnba", "mls", "ncaa", "pbr", "nascar", "f1", "motocross", "supercross", "monster jam", "rugby", "tennis", "golf", "football", "hockey", "basketball", "baseball", "soccer", "rodeo", "boxing", "ufc", "mma", "racing", "golden knights", "raiders", "aces"]),
        ("Concerts", ["concerts", "music", "concert", "rock", "pop music", "country", "hip-hop", "jazz", "r&b", "edm", "dance/electronic"]),
        ("Shows", ["theatre", "theater", "show", "shows", "dinner show", "musical", "magic", "magician", "cirque", "broadway", "residency", "performance", "performances", "arts"]),
        ("Family", ["family", "kids", "children"]),
        ("Festivals & Seasonal", ["festival", "holiday", "seasonal", "christmas", "fair", "market"]),
        ("Nightlife", ["nightclub", "dayclub", "dj", "nightlife"]),
    ]
    for cat, words in rules:
        if any(re.search(r"(?<![a-z])" + re.escape(w.strip()) + r"(?![a-z])", text) for w in words):
            return cat
    return "Other"
