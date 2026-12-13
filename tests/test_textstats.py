"""Unit tests for :mod:`app.textstats` (stdlib only, no network, no fixtures)."""

from __future__ import annotations

import unittest

from app.textstats import MAX_TOP_WORDS, analyze


class AnalyzeTest(unittest.TestCase):
    def test_counts_lines_words_characters(self) -> None:
        stats = analyze("alpha beta gamma\nalpha beta\nalpha\n")

        self.assertEqual(stats.lines, 3)
        self.assertEqual(stats.words, 6)
        self.assertEqual(stats.characters, 34)
        self.assertEqual(stats.unique_words, 3)

    def test_empty_text_returns_zeroes(self) -> None:
        stats = analyze("")

        self.assertEqual((stats.lines, stats.words, stats.characters, stats.unique_words), (0, 0, 0, 0))
        self.assertEqual(stats.top_words, ())

    def test_lowercases_and_ignores_punctuation(self) -> None:
        stats = analyze("Hello, HELLO! world's")

        self.assertEqual(stats.words, 3)
        self.assertEqual(stats.unique_words, 2)
        self.assertEqual(stats.top_words, (("hello", 2), ("world's", 1)))

    def test_frequency_ties_break_alphabetically(self) -> None:
        stats = analyze("b a a b c", top=2)

        self.assertEqual(stats.top_words, (("a", 2), ("b", 2)))

    def test_top_limits_the_ranking(self) -> None:
        stats = analyze("a b b c c c", top=1)

        self.assertEqual(stats.top_words, (("c", 3),))

    def test_top_out_of_range_is_rejected(self) -> None:
        for invalid in (0, -1, MAX_TOP_WORDS + 1):
            with self.subTest(top=invalid), self.assertRaises(ValueError) as ctx:
                analyze("anything", top=invalid)

            self.assertEqual(str(ctx.exception), f"top must be between 1 and {MAX_TOP_WORDS}, got {invalid}")

    def test_as_dict_is_stable_and_json_ready(self) -> None:
        payload = analyze("a a b", top=2).as_dict()

        self.assertEqual(
            payload,
            {
                "lines": 1,
                "words": 3,
                "characters": 5,
                "unique_words": 2,
                "top_words": [["a", 2], ["b", 1]],
            },
        )


if __name__ == "__main__":
    unittest.main()
