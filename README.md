# Vegas Valley Tonight

Collects published entertainment listings across the Las Vegas valley and serves a
date + area-of-town filter app.

- `ingest/` - Python (stdlib only). `python -m ingest.run` runs every enabled source in
  `sources.json`, normalizes to Las Vegas local time, de-duplicates, tags area and
  category, and writes `web/events.json`.
- `ingest/sources/` - adapters: `ticketmaster`, `seatgeek`, `tribe_events` (WordPress
  "The Events Calendar" REST), `ical`, `jsonld` (schema.org Event on venue pages).
- `ingest/areas.py` - venue override -> ZIP -> lat/lng mapping to 10 areas.
- `web/` - static app (`index.html` loads `events.json`).
- `.github/workflows/refresh.yml` - refreshes every 6 hours and deploys `web/` to GitHub Pages.

## Setup

1. Settings -> Pages -> Source: **GitHub Actions**.
2. Settings -> Secrets and variables -> Actions -> add `TICKETMASTER_API_KEY` and
   `SEATGEEK_CLIENT_ID`.
3. Actions -> "Refresh events and deploy" -> Run workflow.

A source with no key is skipped, and a failing source never stops the run.

## Adding a source

Add an entry to `sources.json` using an existing adapter (`tribe_events` needs
`base_url`; `ical` and `jsonld` need `url`). Only enable scraped pages where
robots.txt and the site's terms allow it.
