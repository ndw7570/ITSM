package com.interxlab.frame.users.entity;

import java.util.Arrays;

public enum Tier {
    USER("user", 0, "일반사용자"),
    OPERATOR("operator", 1, "운영자"),
    ADMIN("admin", 2, "관리자"),
    SYSTEM_ADMIN("master", 3, "시스템 관리자");

    private final String code;
    private final int rank;
    private final String label;

    Tier(String code, int rank, String label) {
        this.code = code;
        this.rank = rank;
        this.label = label;
    }

    public String code() {
        return code;
    }

    public int rank() {
        return rank;
    }

    public String label() {
        return label;
    }

    public boolean atLeast(Tier other) {
        return rank >= other.rank;
    }

    public static Tier ofCode(String code) {
        return Arrays.stream(values()).filter(t -> t.code.equals(code)).findFirst()
                .orElseThrow(() -> new IllegalArgumentException("없는 등급입니다: " + code));
    }
}
