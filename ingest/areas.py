"""Map a venue to a section of the Las Vegas valley.

Order of precedence:
  1. Explicit venue override (VENUE_AREAS) -- for venues whose ZIP is misleading.
  2. ZIP code lookup (ZIP_AREAS).
  3. Lat/long bounding boxes (rough fallback when no ZIP is published).
  4. "Other / Unknown".
"""
import re

AREAS = [
    "The Strip",
    "Downtown / Fremont",
    "Off-Strip / Paradise",
    "Summerlin",
    "Henderson",
    "North Las Vegas",
    "Southwest",
    "Northwest",
    "East Las Vegas",
    "Boulder City",
    "Other / Unknown",
]

_ZIPS = {
    "The Strip": "89109 89158",
    "Downtown / Fremont": "89101 89104 89106",
    "Off-Strip / Paradise": "89102 89103 89118 89119 89120 89121 89154 89169 89170",
    "Summerlin": "89134 89135 89138 89144 89145",
    "Henderson": "89002 89011 89012 89014 89015 89044 89052 89074",
    "North Las Vegas": "89030 89031 89032 89081 89084 89085 89086",
    "Southwest": "89113 89123 89139 89141 89147 89148 89178 89179 89183",
    "Northwest": "89107 89108 89128 89129 89130 89131 89143 89146 89149 89166",
    "East Las Vegas": "89110 89115 89122 89142 89156",
    "Boulder City": "89005",
}
ZIP_AREAS = {z: area for area, zips in _ZIPS.items() for z in zips.split()}

# Lowercase substring of the venue name -> area. Use for venues whose ZIP
# would put them in the wrong bucket, or that never publish an address.
VENUE_AREAS = {
    "sphere": "The Strip",
    "t-mobile arena": "The Strip",
    "allegiant stadium": "The Strip",  # 89118, but locals think of it as the Strip
    "las vegas convention center": "The Strip",
    "fremont street": "Downtown / Fremont",
    "smith center": "Downtown / Fremont",
    "downtown las vegas events center": "Downtown / Fremont",
    "red rock casino": "Summerlin",
    "las vegas ballpark": "Summerlin",
    "green valley ranch": "Henderson",
    "dollar loan center": "Henderson",
    "lee's family forum": "Henderson",
    "south point": "Southwest",
    "durango casino": "Southwest",
    "aliante": "North Las Vegas",
    "thomas & mack": "Off-Strip / Paradise",
}

# (area, lat_min, lat_max, lng_min, lng_max): coarse fallback only.
BOXES = [
    ("Downtown / Fremont", 36.155, 36.180, -115.160, -115.130),
    ("The Strip", 36.085, 36.150, -115.180, -115.160),
    ("Summerlin", 36.130, 36.230, -115.360, -115.270),
    ("Henderson", 35.950, 36.090, -115.120, -114.900),
    ("North Las Vegas", 36.190, 36.320, -115.200, -115.030),
    ("Southwest", 35.980, 36.100, -115.330, -115.180),
]

_zip_re = re.compile(r"\b(89\d{3})\b")


def area_for(venue_name="", postal_code="", address="", lat=None, lng=None):
    name = (venue_name or "").lower()
    for key, area in VENUE_AREAS.items():
        if key in name:
            return area
    z = (postal_code or "").strip()[:5]
    if not z:
        m = _zip_re.search(address or "")
        z = m.group(1) if m else ""
    if z in ZIP_AREAS:
        return ZIP_AREAS[z]
    if lat is not None and lng is not None:
        lat, lng = float(lat), float(lng)
        for area, a, b, c, d in BOXES:
            if a <= lat <= b and c <= lng <= d:
                return area
    return "Other / Unknown"
