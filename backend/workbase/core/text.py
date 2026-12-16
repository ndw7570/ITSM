HANGUL_FIRST = 0xAC00
HANGUL_LAST = 0xD7A3
HANGUL_FINALS = 28

DIGIT_HAS_BATCHIM = {
    "0": True, "1": True, "3": True, "6": True, "7": True, "8": True,
    "2": False, "4": False, "5": False, "9": False,
}


def has_batchim(word: str) -> bool:
    if not word:
        return False
    last = word[-1]
    if HANGUL_FIRST <= ord(last) <= HANGUL_LAST:
        return (ord(last) - HANGUL_FIRST) % HANGUL_FINALS != 0
    return DIGIT_HAS_BATCHIM.get(last, False)


def josa(word: str, pair: str) -> str:
    with_batchim, without = pair.split("/")
    return with_batchim if has_batchim(word) else without
