package com.interxlab.frame.core.text;

import java.util.Set;

public final class Josa {

    private static final char HANGUL_FIRST = 0xAC00;
    private static final char HANGUL_LAST = 0xD7A3;
    private static final int RIEUL = 8;
    private static final Set<Character> DIGIT_BATCHIM = Set.of('0', '1', '3', '6', '7', '8');
    private static final Set<Character> DIGIT_RIEUL = Set.of('1', '7', '8');

    private Josa() {
    }

    public static boolean hasBatchim(String word) {
        if (word == null || word.isEmpty()) {
            return false;
        }
        char last = word.charAt(word.length() - 1);
        if (last >= HANGUL_FIRST && last <= HANGUL_LAST) {
            return (last - HANGUL_FIRST) % 28 != 0;
        }
        return DIGIT_BATCHIM.contains(last);
    }

    public static boolean endsWithRieul(String word) {
        if (word == null || word.isEmpty()) {
            return false;
        }
        char last = word.charAt(word.length() - 1);
        if (last >= HANGUL_FIRST && last <= HANGUL_LAST) {
            return (last - HANGUL_FIRST) % 28 == RIEUL;
        }
        return DIGIT_RIEUL.contains(last);
    }

    public static String of(String word, String pair) {
        String[] parts = pair.split("/");
        if (parts.length != 2) {
            throw new IllegalArgumentException(pair + ": 조사는 「받침 있을 때/없을 때」 꼴로 적습니다");
        }
        if (parts[0].equals("으로") && endsWithRieul(word)) {
            return parts[1];
        }
        return hasBatchim(word) ? parts[0] : parts[1];
    }
}
