# SlopeSeeker

SlopeSeeker is a multi-page ski-resort finder built for the Applied Programming and AI course at NOVA University Lisbon. It demonstrates Streamlit UI development, API integration, geocoding, caching, filtering, ranking, and focused tests.

## Features and how to use the app

- **Finder:** Enter a starting location, then filter resorts by distance, country, ticket price, experience level, run lengths, and snow parks. Select **Search** to see matching resorts.
- **Live:** Choose a resort to view its LiftRadar lift and snow report, resort details from the local catalog, map, and nearby webcams. Windy webcams require an API key; CARTO map tiles are optional.
- **Vacation Planner:** Describe resort preferences in the chat (for example, “large resort in Austria with a snowpark and current snow”). The planner parses supported constraints locally; it does not send prompts to an external language model.

## Data sources, privacy, and persistence

- The resort catalog in `data/resort_database_edited.csv` supplies static resort attributes. It is based on a public Kaggle dataset and may be outdated; see **Copyright and attribution** below.
- Lift and reported snow information is fetched from the [LiftRadar JSON API](https://liftradar.eu/de/api). Its resort reports are updated about twice daily and do not provide individual lift status.
- Snow depth and snowfall estimates are requested from [Open-Meteo](https://open-meteo.com/) for matching resort coordinates when snow ranking is requested. These are model estimates, not resort-reported measurements.
- Home or departure locations are sent to [Nominatim](https://nominatim.openstreetmap.org/) to resolve coordinates. When travel suggestions are requested, the departure and resort coordinates are sent to the third-party `overpass.private.coffee` Overpass instance to look up nearby mapped airports and rail stations. The app uses straight-line distances and does not verify routes, timetables, or commercial flights.
- Nearby webcam requests send the selected resort location to the [Windy Webcams API](https://api.windy.com/webcams/docs) when a Windy key is configured. Map tiles come from [CARTO](https://carto.com/) when its optional key is configured, or OpenStreetMap otherwise. CARTO keys are included in browser requests and should be treated as public, restricted client keys.
- The app has no application database or explicit permanent storage for user input. The address and planner conversation are held in Streamlit session state; API results are cached in server memory for limited periods. Hosting-provider logs, backups, and retention are controlled by the deployment environment and are not configured by this project.

## Limitations

- Resort browsing is limited to countries supported by LiftRadar. Resorts without a current report are labelled accordingly.
- LiftRadar reports open/total lift counts, not status for each lift.
- Snow data is modeled and depends on the coverage and elevation of the Open-Meteo model.
- Nearby transport suggestions are approximate; route geometry, schedules, ticket availability, and commercial flight service are not verified.
- The resort catalog can be stale or incomplete. Verify resort details with the resort before relying on them.

## Local setup

The dev container is configured for Python 3.11. Other Python versions have not been declared as supported.

```bash
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
streamlit run "🏡_Start.py"
```

To run the tests:

```bash
python -m unittest discover -s tests
```

## Optional API configuration

Only Windy webcam lookup requires a key. Create `.streamlit/secrets.toml` locally from [`.streamlit/secrets.toml.example`](.streamlit/secrets.toml.example) and replace its placeholder. This file is ignored by Git; do not commit real keys.

`CARTO_API_KEY` is optional. Without it, the Live map falls back to OpenStreetMap tiles. If you use CARTO, restrict the key to the appropriate domains and usage.

LiftRadar and Open-Meteo do not require keys.

## What we learned

- **Building a multi-page Streamlit app:** structuring pages, keeping user input in session state, and caching API results with sensible expiry times.
- **Working with external APIs:** handling missing keys, timeouts, and unavailable services gracefully instead of letting a page fail, and keeping API keys out of the repository with Streamlit secrets.
- **Geodata:** geocoding addresses with Nominatim within its usage policy, computing distances, and showing results on interactive maps.
- **Interpreting data honestly:** separating resort-reported data from model estimates, and stating clearly what the app does not verify.
- **Rule-based chat without a language model:** parsing user preferences locally into filters and rankings that stay grounded in the available data.
- **Testing:** writing focused unit tests and Streamlit `AppTest` checks for planner and webcam logic.

## Copyright and attribution

Copyright © the SlopeSeeker project authors. All rights reserved. No open-source license is granted: you may view and fork this repository on GitHub, but not reuse, modify, or redistribute the code without permission.

The images (`header.png`, `logo.png`) were generated with AI for this project.

The resort catalog (`data/resort_database_edited.csv`) is not covered by the statement above. It is an edited version of the [Ski Resorts dataset on Kaggle](https://www.kaggle.com/datasets/ulrikthygepedersen/ski-resorts) (499 resorts, 25 fields), whose data originates from [ski-resort-stats.com](https://ski-resort-stats.com/). The same dataset is listed as public domain on [Maven Analytics](https://mavenanalytics.io/data-playground/ski-resorts).

The application displays attribution for OpenStreetMap-derived transport data and map tiles. Review the current terms and attribution requirements of every external data and tile provider before deployment.
