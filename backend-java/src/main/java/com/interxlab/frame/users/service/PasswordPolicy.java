package com.interxlab.frame.users.service;

import java.security.SecureRandom;
import java.time.Duration;
import java.util.ArrayList;
import java.util.List;
import java.util.Locale;

public final class PasswordPolicy {

    public static final int MIN_LENGTH = 12;
    public static final int TEMP_LENGTH = 12;
    public static final int TEMP_DAYS = 7;
    public static final Duration TEMP_LIFETIME = Duration.ofDays(TEMP_DAYS);

    private static final String TEMP_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789";
    private static final int SIMILAR_MIN = 3;
    private static final SecureRandom RANDOM = new SecureRandom();

    private PasswordPolicy() {
    }

    public static List<String> problems(String password, String username) {
        List<String> found = new ArrayList<>();
        if (password.length() < MIN_LENGTH) {
            found.add("비밀번호는 " + MIN_LENGTH + "자 이상이어야 합니다.");
        }
        if (!password.isEmpty() && password.chars().allMatch(Character::isDigit)) {
            found.add("숫자로만 된 비밀번호는 쓸 수 없습니다.");
        }
        if (kinds(password) < 2) {
            found.add("영문 · 숫자 · 기호 중 두 가지 이상을 섞어 주세요.");
        }
        if (resemblesLogin(password, username)) {
            found.add("로그인 ID 와 비슷한 비밀번호는 쓸 수 없습니다.");
        }
        return found;
    }

    public static String makeTemporary(String username) {
        while (true) {
            StringBuilder out = new StringBuilder(TEMP_LENGTH);
            for (int i = 0; i < TEMP_LENGTH; i++) {
                out.append(TEMP_ALPHABET.charAt(RANDOM.nextInt(TEMP_ALPHABET.length())));
            }
            String candidate = out.toString();
            if (problems(candidate, username).isEmpty()) {
                return candidate;
            }
        }
    }

    public static String makeUnusable() {
        StringBuilder out = new StringBuilder("!");
        for (int i = 0; i < 40; i++) {
            out.append(TEMP_ALPHABET.charAt(RANDOM.nextInt(TEMP_ALPHABET.length())));
        }
        return out.toString();
    }

    private static int kinds(String password) {
        boolean letter = password.chars().anyMatch(Character::isLetter);
        boolean digit = password.chars().anyMatch(Character::isDigit);
        boolean symbol = password.chars().anyMatch(c -> !Character.isLetterOrDigit(c));
        return (letter ? 1 : 0) + (digit ? 1 : 0) + (symbol ? 1 : 0);
    }

    private static boolean resemblesLogin(String password, String username) {
        if (username == null) {
            return false;
        }
        String local = username.split("@", 2)[0].toLowerCase(Locale.ROOT);
        return local.length() >= SIMILAR_MIN && password.toLowerCase(Locale.ROOT).contains(local);
    }
}
