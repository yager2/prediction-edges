import datetime as dt
import unittest
from edge import model, sources as src, track


class T(unittest.TestCase):
    def test_rounding(self):
        self.assertEqual(model.shown(119, 147), 81)
        self.assertEqual(model.shown(119, 148), 80)
        self.assertEqual(model.shown(1, 200), 1)      # 0.5 rounds up

    def test_probabilities(self):
        self.assertAlmostEqual(sum(model.arrivals(147, 40)), 1)
        f = model.fair_yes(119, 28, [70, 77, 80, 82, 90], 43.7)
        v = [f[k] for k in (70, 77, 80, 82, 90)]
        self.assertEqual(v, sorted(v, reverse=True))
        self.assertTrue(f[70] > .99 and f[90] < .01)

    def test_at_close_nothing_moves(self):
        f = model.fair_yes(119, 28, [80, 81], 0)
        self.assertAlmostEqual(f[80], 1)
        self.assertAlmostEqual(f[81], 0)

    def test_refuses_without_evidence(self):
        self.assertEqual(model.fair_yes(3, 2, [50], 10), {})
        self.assertEqual(model.fair_yes(90, 10, [50], 100), {})

    def test_wrong_year_rejected(self):
        c = dt.datetime(2027, 1, 4, 15, tzinfo=dt.timezone.utc)
        self.assertTrue(src.right_film({"released": "2027-01-01"}, c))
        self.assertFalse(src.right_film({"released": "1998-01-01"}, c))

    def test_growth_uses_only_finished_movies(self):
        now = dt.datetime(2027, 1, 5, tzinfo=dt.timezone.utc)
        r = lambda e, c, h, n: dict(event=e, close=c, hours_left=h, fresh=n, rotten=0)
        rows = [r("A", "2027-01-04T15:00:00Z", 40, 100), r("A", "2027-01-04T15:00:00Z", 1, 110),
                r("B", "2027-01-11T15:00:00Z", 40, 50)]
        self.assertEqual(track.growth(rows, 40, now), [.1])

    def test_signal_rules(self):
        go = lambda b, a, f, h: [x[:3] for x in track.signals((b, a, f), [("yes", a, 1, f), ("no", 1 - b, 1, 1 - f)], h)]
        self.assertEqual(go(.94, .95, .96, 20), [("late_favorite", "yes", .95)])
        self.assertEqual(go(.94, .95, .96, 30), [])
        self.assertEqual(go(.59, .60, .75, 40), [("model_edge", "yes", .60)])
        self.assertEqual(go(.80, .95, .99, 20), [])   # spread too wide


if __name__ == "__main__":
    unittest.main()
