"""
사람에게 보이는 글을 만드는 자리.

**조사를 「이(가)」로 적지 않는다.** 괄호로 둘 다 적는 것은 쓰는 쪽이 고르기를
포기한 것이고, 읽는 쪽에는 그대로 보인다 — 「소속 직원 3명이(가) 있어」.
받침만 보면 고를 수 있다 (QA 발견 12번).
"""

# 한글 음절 영역. 받침(종성)이 있으면 28 로 나눈 나머지가 0 이 아니다
_HANGUL_FIRST = 0xAC00
_HANGUL_LAST = 0xD7A3

# 숫자로 끝나는 말도 읽을 때는 한글이다 — 「1」은 「일」이라 받침이 있다.
# 「3명」처럼 단위가 붙으면 여기 안 오지만, 「발령 11」 같은 자리가 있다
_DIGIT_BATCHIM = {"0": True, "1": True, "3": True, "6": True, "7": True, "8": True,
                  "2": False, "4": False, "5": False, "9": False}


def has_batchim(word: str) -> bool:
    """마지막 글자에 받침이 있나. 한글도 숫자도 아니면 없는 것으로 본다"""
    if not word:
        return False
    last = word[-1]
    if _HANGUL_FIRST <= ord(last) <= _HANGUL_LAST:
        return (ord(last) - _HANGUL_FIRST) % 28 != 0
    return _DIGIT_BATCHIM.get(last, False)


def josa(word: str, pair: str) -> str:
    """
    말 뒤에 붙일 조사 하나. `pair` 는 「받침있음/없음」 순서다.

        josa("직원", "이/가")   → "이"
        josa("대상자", "이/가") → "가"

    **말 자체는 안 붙인다.** 부르는 쪽이 `f"{name}{josa(name, '이/가')}"` 로
    쓴다 — 붙여 돌려주면 「무엇을 넣었나」가 글 속에 숨는다.
    """
    with_batchim, without = pair.split("/")
    return with_batchim if has_batchim(word) else without
