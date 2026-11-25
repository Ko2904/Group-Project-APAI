# SlopeSeeker

SlopeSeeker is a ski resort finder developed as a project for the Applied Programming and AI course at NOVA University Lisbon.

The app focuses on European ski resorts in the countries covered by LiftRadar. The Resort Finder filters and ranks catalog resorts by location, distance, daily ticket price, run lengths, and snow park availability. The Live page shows LiftRadar lift counts and resort-reported snow conditions, with webcams when configured.

The Vacation Planner uses a data-grounded chat interface to filter and rank resorts by catalog features, LiftRadar open-lift counts, and modeled snow depth from Open-Meteo. When the public OpenStreetMap query service is available, it can identify nearby mapped airports and rail stations and suggest a travel mode based on approximate straight-line distance; otherwise, it falls back to distance-only advice. It does not use an external language model or provide route, timetable, or flight-availability data. LiftRadar updates its data twice daily; it provides open/total counts, not individual lift statuses.

## Run locally

Install the requirements and start Streamlit:

```bash
pip install -r requirements.txt
streamlit run 🏡_Start.py
```

## Data and API setup

Lift status and resort-reported snow conditions come from the public [LiftRadar JSON API](https://liftradar.eu/de/api). It requires no API key or sign-up. Reports are updated about twice daily, and the Live page shows when the report was last updated. The app currently limits resort browsing to LiftRadar's supported European countries. Resorts without a current report are labelled accordingly.

Vacation Planner snow ranking uses Open-Meteo model estimates at resort coordinates; these are forecasts, not resort-reported measurements. No API key is required.

Webcams use the [Windy Webcams API](https://api.windy.com/webcams/docs) to find cameras within 20 km of the selected resort. This requires an API key. The app refreshes webcam image URLs every eight minutes because free-tier image tokens expire after ten minutes. Create `.streamlit/secrets.toml` locally; Git ignores this file:

```toml
X-WINDY-API-KEY = "your-windy-api-key"
CARTO_API_KEY = "your-carto-api-key"
```

The Live map uses CARTO raster tiles when `CARTO_API_KEY` is configured; otherwise it falls back to OpenStreetMap tiles. CARTO keys are included in browser tile requests, so restrict the key to your local host in the CARTO dashboard.
