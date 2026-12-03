# SkiSeeker

## Purpose

SkiSeeker is a multi-page Streamlit web app that helps people find a European ski resort that suits them. It was built for the Applied Programming and AI course at NOVA University Lisbon.

The app combines a static resort catalog with live data:

- **Finder** filters and ranks resorts by distance from a starting location, country, ticket price, experience level, run lengths, and snow parks.
- **Live** shows a resort's current lift and snow report, its catalog details, a map, and nearby webcams.
- **Vacation Planner** is a chat-style assistant that turns a description such as "large resort in Austria with a snowpark and current snow" into filters and a ranked list of resorts, optionally with travel suggestions. It parses requests with local rules; no external language model is used.

## Data collection

| Data | Source | How it is obtained |
|---|---|---|
| Resort catalog (location, prices, season, elevation, slopes, lifts, snow parks) | Edited version of the [Ski Resorts dataset on Kaggle](https://www.kaggle.com/datasets/ulrikthygepedersen/ski-resorts) (499 resorts, 25 fields), originally from [ski-resort-stats.com](https://ski-resort-stats.com/) | Downloaded once and stored as `data/resort_database_edited.csv` |
| Open/total lift counts and resort-reported snow | [LiftRadar JSON API](https://liftradar.eu/de/api) | Requested at runtime, no key required. Reports are updated about twice daily. |
| Modeled snow depth and snowfall | [Open-Meteo](https://open-meteo.com/) | Requested at runtime for resort coordinates when snow ranking is used, no key required |
| Coordinates of the user's starting location, and resort regions | [Nominatim](https://nominatim.openstreetmap.org/) (OpenStreetMap), with [Photon](https://photon.komoot.io/) as a fallback | The address the user types, or resort coordinates, are sent for geocoding; results are cached for one day |
| Nearby airports and rail stations | OpenStreetMap via the third-party `overpass.private.coffee` Overpass instance | Departure and resort coordinates are sent when travel suggestions are requested |
| Webcams | [Windy Webcams API](https://api.windy.com/webcams/docs) | The resort location is sent when a Windy API key is configured |
| Map tiles | [CARTO](https://carto.com/) if a key is configured, otherwise OpenStreetMap | Loaded by the user's browser |

## Data persistence

SkiSeeker has no database and does not permanently store anything users enter.

- **Session state:** the starting address, Finder settings, and the Vacation Planner conversation are kept in Streamlit session state, so they survive switching pages. They are lost when the browser session ends.
- **Server-memory cache:** API responses are cached with `st.cache_data` to stay fast and avoid overloading free APIs: resort lists and lift reports for 1 hour, modeled snow for 30 minutes, webcams for 8 minutes, and catalog data for 1 day. The cache is cleared when the app restarts.
- **Usage limits:** to prevent scripted abuse of the external APIs, the Vacation Planner allows one request every 3 seconds and 20 per hour per session, and 30 per minute and 1,000 per day across all users combined (an in-memory counter shared by all sessions, see `rate_limit.py`). Requests are limited to 300 characters and departure locations to 100, checked on the server. These counters reset when the app restarts. Any paid API key should additionally have a hard quota or spending cap set with its provider.
- **Files:** the only stored data is the resort catalog CSV in the repository. API keys live in `.streamlit/secrets.toml`, which is excluded from Git.

Logs, backups, and retention on a hosting platform are controlled by that platform, not by this project.

## User interaction

1. The **Start** page links to the three tools.
2. On **Finder**, enter your home location (default: Lisbon, Portugal), choose an experience level (Beginner, Intermediate, Expert) or adjust the filters, then select **Search** to see matching resorts with distance and key facts.
3. On **Live**, enter your home location and pick a resort to see its lift and snow report, catalog details, a map, and nearby webcams.
4. On **Vacation Planner**, optionally enter a departure location, then describe what you are looking for in the chat. The planner replies with ranked resorts and, with a departure location, a rough suggestion on whether to drive, take the train, or fly, including nearby mapped airports and rail stations.

## Setup

**Requirements:** Python 3.11 (the version used in the dev container) and the packages pinned in `requirements.txt`: Streamlit, folium, streamlit-folium, geopy, requests, pandas, Plotly, and Pillow.

**Installation and running:**

```bash
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
streamlit run "🏡_Start.py"
```

**Configuration (optional):** copy [`.streamlit/secrets.toml.example`](.streamlit/secrets.toml.example) to `.streamlit/secrets.toml` and add your keys. This file is ignored by Git; never commit real keys.

- `X-WINDY-API-KEY` enables webcams. Without it, the rest of the app works and webcams are hidden.
- `CARTO_API_KEY` enables CARTO map tiles. Without it, OpenStreetMap tiles are used. CARTO keys are visible in browser requests, so restrict yours to your app's domain.

LiftRadar, Open-Meteo, and Nominatim need no key.

**Tests:**

```bash
python -m unittest discover -s tests
```

**Deployment on Streamlit Community Cloud:** use `🏡_Start.py` as the main file path, select Python 3.11, and paste your keys into the app's Secrets settings.

## Learning

**What we learned**

- **Building a multi-page Streamlit app:** structuring pages, keeping user input in session state, and caching API results with sensible expiry times.
- **Working with external APIs:** handling missing keys, timeouts, and unavailable services gracefully instead of letting a page fail, and keeping API keys out of the repository with Streamlit secrets.
- **Geodata:** geocoding addresses with Nominatim within its usage policy, computing distances, and showing results on interactive maps.
- **Interpreting data honestly:** separating resort-reported data from model estimates, and stating clearly what the app does not verify.
- **Rule-based chat without a language model:** parsing user preferences locally into filters and rankings that stay grounded in the available data.
- **Testing:** writing focused unit tests and Streamlit `AppTest` checks for planner and webcam logic.

**A challenge and how we approached it**

Webcam images from the Windy API come with access tokens that expire after about ten minutes on the free tier. Caching webcam results for too long left the Live page with broken images, while not caching at all would call the API on every interaction. We set the webcam cache to expire after eight minutes, so images are refreshed shortly before their tokens run out while repeated page views still use the cache.

## Limitations and assistance

**Limitations**

- Resort browsing is limited to countries supported by LiftRadar. Resorts without a current report are labelled accordingly.
- LiftRadar reports open/total lift counts, not the status of each lift.
- Snow data from Open-Meteo is modeled and depends on the model's coverage and elevation.
- Travel suggestions use straight-line distances; routes, timetables, ticket availability, and flights are not checked.
- The resort catalog can be outdated or incomplete. Verify details with the resort before relying on them.
- The Vacation Planner understands only the constraints its rules support; free-form questions outside them are not answered.

**Assistance**

- **AI tools:** an AI coding assistant (Claude Code) was used to help write and review code, tests, and documentation, and to audit the repository before publication. The images (`header.png`, `logo.png`) were generated with AI.
- **External code:** the app is built on the open-source libraries listed in `requirements.txt`.
- **Data:** see the sources under [Data collection](#data-collection).

## Copyright and attribution

Copyright © the SkiSeeker project authors. All rights reserved. No open-source license is granted: you may view and fork this repository on GitHub, but not reuse, modify, or redistribute the code without permission.

The resort catalog is not covered by the statement above; it is based on the Kaggle dataset credited under [Data collection](#data-collection), which is also listed as public domain on [Maven Analytics](https://mavenanalytics.io/data-playground/ski-resorts).

The app displays attribution for OpenStreetMap-derived data and map tiles. Review the current terms of every external data and tile provider before deployment.
