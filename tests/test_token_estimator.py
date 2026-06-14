import unittest

from context_monster.token_estimator import estimate_text_tokens


class TokenEstimatorTests(unittest.TestCase):
    def test_empty_text(self):
        self.assertEqual(estimate_text_tokens(""), 0)

    def test_plain_text_estimate(self):
        self.assertGreaterEqual(estimate_text_tokens("one two three four"), 5)

    def test_code_estimate_is_higher_than_short_text_floor(self):
        code = "function add(a, b) { return a + b; }\n" * 20
        self.assertGreater(estimate_text_tokens(code), 100)

    def test_cjk_text(self):
        self.assertGreaterEqual(estimate_text_tokens("你好世界" * 10), 40)


if __name__ == "__main__":
    unittest.main()

