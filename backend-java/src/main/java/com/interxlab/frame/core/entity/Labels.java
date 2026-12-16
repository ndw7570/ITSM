package com.interxlab.frame.core.entity;

public final class Labels {

    private Labels() {
    }

    public static String of(Class<?> type) {
        Label label = type.getAnnotation(Label.class);
        return label != null ? label.value() : type.getSimpleName();
    }
}
