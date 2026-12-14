"""
조사를 골라 쓰는가 (QA 발견 12번).

「이(가)」로 적는 것은 쓰는 쪽이 고르기를 포기한 것이고, 읽는 쪽에는 그대로
보인다 — 「소속 직원 3명이(가) 있어」. 받침만 보면 고를 수 있다.
"""
from django.test import SimpleTestCase

from core.text import has_batchim, josa


class BatchimTest(SimpleTestCase):
    def test_a_final_consonant_is_found(self):
        for word in ("직원", "팀장", "발령", "그룹", "책"):
            self.assertTrue(has_batchim(word), word)

    def test_an_open_syllable_has_none(self):
        for word in ("대상자", "파트", "회사", "휴가"):
            self.assertFalse(has_batchim(word), word)

    def test_digits_are_read_as_korean(self):
        """「발령 11」은 「십일」이라 받침이 있다"""
        self.assertTrue(has_batchim("발령 1"))
        self.assertFalse(has_batchim("발령 2"))

    def test_other_letters_fall_back_to_none(self):
        self.assertFalse(has_batchim("HR"))
        self.assertFalse(has_batchim(""))


class JosaTest(SimpleTestCase):
    def test_it_picks_by_the_last_letter(self):
        self.assertEqual(josa("직원", "이/가"), "이")
        self.assertEqual(josa("대상자", "이/가"), "가")
        self.assertEqual(josa("발령", "을/를"), "을")
        self.assertEqual(josa("파트", "을/를"), "를")

    def test_it_returns_only_the_particle(self):
        """말까지 붙여 돌려주면 「무엇을 넣었나」가 글 속에 숨는다"""
        self.assertEqual(josa("팀", "은/는"), "은")

    def test_a_phrase_uses_its_last_word(self):
        """「소속 직원 3명」처럼 긴 말도 끝 글자만 본다"""
        self.assertEqual(josa("소속 직원 3명", "이/가"), "이")
        self.assertEqual(josa("발급된 웰컴 링크 2건", "이/가"), "이")


class InRealMessagesTest(SimpleTestCase):
    """실제로 나가는 문장에 괄호가 남아 있지 않은가"""

    def test_no_message_source_keeps_the_bracket_form(self):
        import pathlib

        bad = []
        for path in (p for app in ("core", "users") for p in pathlib.Path(app).rglob("*.py")):
            if "migrations" in path.parts or "tests" in path.parts or path == pathlib.Path("core/text.py"):
                continue
            text = path.read_text(encoding="utf-8")
            for form in ("이(가)", "을(를)", "은(는)", "과(와)"):
                if form in text:
                    bad.append(f"{path}: {form}")
        self.assertEqual(bad, [], f"조사를 괄호로 적은 자리가 남았다: {bad}")
