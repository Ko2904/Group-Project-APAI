import unittest

from api_connection import get_windy_live_player_url


class WindyWebcamTests(unittest.TestCase):
    def test_extracts_windy_live_player_url(self):
        live_url = "https://webcams.windy.com/webcams/public/embed/player/123/live"

        self.assertEqual(
            get_windy_live_player_url({"player": {"live": live_url}}),
            live_url,
        )

    def test_rejects_non_windy_or_missing_live_player_url(self):
        self.assertIsNone(
            get_windy_live_player_url(
                {"player": {"live": "https://example.com/player"}}
            )
        )
        self.assertIsNone(get_windy_live_player_url({"player": {}}))


if __name__ == "__main__":
    unittest.main()
