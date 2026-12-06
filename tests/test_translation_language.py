"""Regression coverage for explicit Traditional Chinese language tags."""
from __future__ import annotations

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from lyrics_core.lyrics.translation import (  # noqa: E402
    translation_language_matches,
    valid_translation_language,
)


class TranslationLanguageTests(unittest.TestCase):
    def test_zh_hant_accepts_explicit_traditional_tags(self) -> None:
        for tag in ("zh-Hant", "zh-Hant-TW", "zh-TW", "zh-HK", "zh-MO"):
            with self.subTest(tag=tag):
                self.assertTrue(translation_language_matches(tag, "zh-Hant"))

    def test_zh_hant_rejects_simplified_and_bare_tags(self) -> None:
        for tag in ("zh-Hans", "zh-CN", "zh-SG", "zh", "en", "zh-Hant-CN"):
            with self.subTest(tag=tag):
                self.assertFalse(translation_language_matches(tag, "zh-Hant"))

    def test_zh_hans_is_unchanged(self) -> None:
        for tag in ("zh-Hans", "zh-Hans-CN", "zh-CN", "zh-SG"):
            with self.subTest(tag=tag):
                self.assertTrue(translation_language_matches(tag, "zh-Hans"))
        for tag in ("zh-Hant", "zh-TW", "zh-HK", "zh"):
            with self.subTest(tag=tag):
                self.assertFalse(translation_language_matches(tag, "zh-Hans"))

    def test_invalid_tags_are_rejected(self) -> None:
        for tag in ("", "not a tag!", "zh-Hans-", None, "1234"):
            with self.subTest(tag=tag):
                self.assertFalse(valid_translation_language(tag))
                self.assertFalse(translation_language_matches(tag, "zh-Hant"))

    def test_extension_and_private_use_tags_do_not_match(self) -> None:
        for tag in ("zh-Hans-x", "zh-Hant-u-ca-chinese"):
            with self.subTest(tag=tag):
                self.assertTrue(valid_translation_language(tag))
                self.assertFalse(translation_language_matches(tag, "zh-Hant"))
                self.assertFalse(translation_language_matches(tag, "zh-Hans"))


if __name__ == "__main__":
    unittest.main()
