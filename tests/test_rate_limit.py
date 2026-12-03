import unittest
from pathlib import Path
from unittest import mock

from streamlit.testing.v1 import AppTest

import rate_limit
from rate_limit import SlidingWindowLimiter


class FakeClock:
    def __init__(self):
        self.now = 1000.0

    def __call__(self):
        return self.now


class SlidingWindowLimiterTests(unittest.TestCase):
    def test_blocks_after_limit_and_recovers_after_window(self):
        clock = FakeClock()
        limiter = SlidingWindowLimiter([(2, 60)], clock=clock)

        self.assertIsNone(limiter.try_acquire())
        clock.now += 10
        self.assertIsNone(limiter.try_acquire())
        self.assertAlmostEqual(limiter.try_acquire(), 50)

        clock.now += 50
        self.assertIsNone(limiter.try_acquire())

    def test_longest_blocking_window_determines_wait(self):
        clock = FakeClock()
        limiter = SlidingWindowLimiter([(1, 3), (2, 3600)], clock=clock)

        self.assertIsNone(limiter.try_acquire())
        self.assertAlmostEqual(limiter.retry_after(), 3)
        clock.now += 3
        self.assertIsNone(limiter.try_acquire())
        clock.now += 3
        self.assertAlmostEqual(limiter.retry_after(), 3594)

    def test_refused_attempts_are_not_counted(self):
        clock = FakeClock()
        limiter = SlidingWindowLimiter([(1, 10)], clock=clock)

        self.assertIsNone(limiter.try_acquire())
        for _ in range(5):
            self.assertIsNotNone(limiter.try_acquire())
        clock.now += 10
        self.assertIsNone(limiter.try_acquire())


class PlannerRateLimitAppTests(unittest.TestCase):
    page = Path(__file__).resolve().parents[1] / "pages" / "3_💬_Vacation_Planner.py"

    def setUp(self):
        rate_limit._global_limiter.clear()

    def tearDown(self):
        rate_limit._global_limiter.clear()

    def _send(self, app, text):
        app.chat_input[0].set_value(text)
        app.run()
        self.assertFalse(app.exception, app.exception)

    def _messages(self, app):
        return [item.value for item in app.markdown]

    def test_rapid_second_request_hits_session_cooldown(self):
        app = AppTest.from_file(str(self.page), default_timeout=30).run()
        app.text_input[0].set_value("")
        app.run()

        self._send(app, "Recommend five ski resorts in Austria")
        self._send(app, "Recommend five ski resorts in France")

        self.assertTrue(any("sending requests too quickly" in text for text in self._messages(app)))

    def test_global_limit_applies_across_sessions(self):
        with mock.patch.object(rate_limit, "GLOBAL_MAX_PER_MINUTE", 1):
            rate_limit._global_limiter.clear()
            for session_number in range(2):
                app = AppTest.from_file(str(self.page), default_timeout=30).run()
                app.text_input[0].set_value("")
                app.run()
                self._send(app, "Recommend five ski resorts in Austria")

        self.assertTrue(any("reached its usage limit" in text for text in self._messages(app)))

    def test_overlong_query_is_rejected_server_side(self):
        with mock.patch.object(rate_limit, "_global_limiter") as global_limiter:
            refusal = rate_limit.check_planner_request("x" * (rate_limit.MAX_QUERY_CHARS + 1), "")
        self.assertIn("under", refusal)
        global_limiter.assert_not_called()


if __name__ == "__main__":
    unittest.main()
