import unittest
from pathlib import Path

import pandas as pd
from streamlit.testing.v1 import AppTest

from api_connection import LIFTRADAR_COUNTRIES
from vacation_planner import (
    enrich_with_liftradar_lifts,
    filter_resorts,
    get_resort_catalog_entry,
    load_resort_catalog,
    parse_planner_query,
    rank_resorts,
    travel_advice,
)


class VacationPlannerTests(unittest.TestCase):
    def setUp(self):
        self.countries = ("Austria", "France")
        self.resorts = pd.DataFrame(
            [
                {
                    "ID": 1,
                    "Resort": "Alpine Park",
                    "Country": "Austria",
                    "Price": 50,
                    "Total slopes": 120,
                    "Total lifts": 20,
                    "Snowparks": "Yes",
                    "Latitude": 47.0,
                    "Longitude": 12.0,
                },
                {
                    "ID": 2,
                    "Resort": "Big Mountain",
                    "Country": "Austria",
                    "Price": 80,
                    "Total slopes": 200,
                    "Total lifts": 30,
                    "Snowparks": "No",
                    "Latitude": 47.2,
                    "Longitude": 12.2,
                },
                {
                    "ID": 3,
                    "Resort": "French Ridge",
                    "Country": "France",
                    "Price": 40,
                    "Total slopes": 90,
                    "Total lifts": 16,
                    "Snowparks": "Yes",
                    "Latitude": 46.0,
                    "Longitude": 6.0,
                },
            ]
        )

    def test_parses_country_features_thresholds_and_result_count(self):
        criteria = parse_planner_query(
            "Large resort in Austria with a snow park, at least 15 lifts, "
            "at least 60 cm snow; show me 8",
            self.countries,
        )

        self.assertEqual(criteria.countries, ("Austria",))
        self.assertTrue(criteria.snowpark)
        self.assertTrue(criteria.big_resort)
        self.assertEqual(criteria.min_total_lifts, 15)
        self.assertEqual(criteria.min_snow_depth_cm, 60)
        self.assertTrue(criteria.rank_by_snow)
        self.assertEqual(criteria.result_count, 8)

    def test_open_lift_request_parses_live_lift_threshold(self):
        criteria = parse_planner_query("Find resorts in France with 12 open lifts", self.countries)

        self.assertEqual(criteria.min_open_lifts, 12)
        self.assertIsNone(criteria.min_total_lifts)
        reversed_wording = parse_planner_query(
            "Find resorts in France with at least 8 lifts open",
            self.countries,
        )
        self.assertEqual(reversed_wording.min_open_lifts, 8)

    def test_planner_catalog_is_limited_to_liftradar_european_countries(self):
        catalog = load_resort_catalog()
        self.assertNotIn("United States", catalog["Country"].unique())
        self.assertTrue(
            set(catalog["Country"]).issubset(set(LIFTRADAR_COUNTRIES.values()))
        )

    def test_live_resort_details_match_catalog_by_normalized_name_and_country(self):
        entry = get_resort_catalog_entry("Áxamer Lizum", "Austria")

        self.assertIsNotNone(entry)
        self.assertEqual(entry["Price"], 38)
        self.assertIsNone(get_resort_catalog_entry("Axamer Lizum", "France"))
        self.assertIsNone(get_resort_catalog_entry("Schlick 2000", "Austria"))

    def test_filters_using_matching_reported_liftradar_counts(self):
        criteria = parse_planner_query(
            "Austria resorts with at least 10 open lifts",
            self.countries,
        )
        reports = [
            {
                "id": "alpine-park",
                "country": "at",
                "name": "Álpine Park",
                "status": "open",
                "lifts": {"open": 12, "total": 20},
            },
            {
                "id": "big-mountain",
                "country": "at",
                "name": "Big Mountain",
                "status": "open",
                "lifts": {"open": 8, "total": 30},
            },
        ]

        enriched = enrich_with_liftradar_lifts(self.resorts, reports)
        matches = filter_resorts(enriched, criteria, None)

        self.assertEqual(matches["Resort"].tolist(), ["Alpine Park"])
        self.assertEqual(matches.iloc[0]["Open lifts (LiftRadar)"], 12)

    def test_filters_catalog_features_and_ranks_by_snow_depth(self):
        criteria = parse_planner_query(
            "Austria with a snowpark and the most snow",
            self.countries,
        )
        matches = filter_resorts(self.resorts, criteria, (47.0, 12.0))
        snow = {
            "1": {"snow_depth_cm": 80, "snowfall_24h_cm": 3},
            "3": {"snow_depth_cm": 120, "snowfall_24h_cm": 4},
        }

        self.assertEqual(matches["Resort"].tolist(), ["Alpine Park"])
        ranked = rank_resorts(matches, criteria, snow)
        self.assertEqual(ranked.iloc[0]["Snow depth (cm)"], 80)

    def test_long_trip_advice_mentions_nearest_airports(self):
        advice = travel_advice(
            1200,
            {
                "airport": {
                    "name": "Lisbon Airport",
                    "city": "Lisbon",
                    "distance_km": 5,
                }
            },
            {
                "airport": {
                    "name": "Geneva Airport",
                    "city": "Geneva",
                    "distance_km": 4,
                }
            },
        )

        self.assertIn("consider flying", advice)
        self.assertIn("Lisbon Airport", advice)
        self.assertIn("Geneva Airport", advice)

    def test_chat_page_renders_catalog_recommendations(self):
        page = Path(__file__).parents[1] / "pages" / "3_💬_Vacation_Planner.py"
        app = AppTest.from_file(str(page), default_timeout=30).run()
        self.assertFalse(app.exception, app.exception)

        app.text_input[0].set_value("")
        app.run()
        app.chat_input[0].set_value("Recommend five ski resorts in Austria")
        app.run()

        self.assertFalse(app.exception, app.exception)
        self.assertTrue(any("Here are the top" in item.value for item in app.markdown))
        self.assertTrue(app.dataframe)


if __name__ == "__main__":
    unittest.main()
