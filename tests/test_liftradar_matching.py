import unittest

from api_connection import find_liftradar_resort

LIFTRADAR_RESORTS = [
    {"id": "stubaier-gletscher", "country": "at", "name": "Stubaier Gletscher",
     "location": {"lat": 46.99, "lon": 11.12}},
    {"id": "golm", "country": "at", "name": "Golm",
     "location": {"lat": 47.06, "lon": 9.83}},
    {"id": "saint-francois", "country": "fr", "name": "Saint-François-Longchamp",
     "location": {"lat": 45.40, "lon": 6.35}},
]


class LiftRadarMatchingTests(unittest.TestCase):
    def test_exact_name_match(self):
        match = find_liftradar_resort("Golm", "Austria", LIFTRADAR_RESORTS)
        self.assertEqual(match["id"], "golm")

    def test_differently_named_resort_matches_by_location(self):
        match = find_liftradar_resort(
            "Stubai Glacier", "Austria", LIFTRADAR_RESORTS, latitude=46.98, longitude=11.15
        )
        self.assertEqual(match["id"], "stubaier-gletscher")

    def test_no_fallback_without_coordinates(self):
        self.assertIsNone(find_liftradar_resort("Stubai Glacier", "Austria", LIFTRADAR_RESORTS))

    def test_generic_shared_word_does_not_match(self):
        match = find_liftradar_resort(
            "Saint Martin de Belleville (Les 3 Vallees)", "France", LIFTRADAR_RESORTS,
            latitude=45.38, longitude=6.50,
        )
        self.assertIsNone(match)

    def test_nearby_resort_in_other_country_does_not_match(self):
        match = find_liftradar_resort(
            "Stubai Glacier", "Italy", LIFTRADAR_RESORTS, latitude=46.98, longitude=11.15
        )
        self.assertIsNone(match)


if __name__ == "__main__":
    unittest.main()
