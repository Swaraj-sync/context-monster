import unittest

from context_monster.thresholds import classify_usage, is_topic_drift, monster_size, task_similarity


class ThresholdTests(unittest.TestCase):
    def test_stage_boundaries(self):
        self.assertEqual(classify_usage(10, 100).stage, "tiny")
        self.assertEqual(classify_usage(25, 100).stage, "watch")
        self.assertEqual(classify_usage(50, 100).stage, "prepare")
        self.assertEqual(classify_usage(70, 100).stage, "compact")
        self.assertEqual(classify_usage(82, 100).stage, "urgent")
        self.assertEqual(classify_usage(92, 100).stage, "clear")

    def test_monster_size_is_monotonic(self):
        sizes = [monster_size(value / 10) for value in range(11)]
        self.assertEqual(sizes, sorted(sizes))
        self.assertGreater(sizes[-1], sizes[0])

    def test_topic_similarity(self):
        self.assertGreater(task_similarity("build login flow", "fix login form"), 0)
        self.assertTrue(is_topic_drift("build login flow", "plan a vacation itinerary"))

    def test_topic_drift_forces_clear_after_min_usage(self):
        risk = classify_usage(30, 100, task_changed=True)
        self.assertEqual(risk.stage, "clear")
        self.assertEqual(risk.action, "start_new_thread")


if __name__ == "__main__":
    unittest.main()

