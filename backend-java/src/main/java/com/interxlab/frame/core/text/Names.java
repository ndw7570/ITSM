package com.interxlab.frame.core.text;

public final class Names {

    private Names() {
    }

    public static String snake(String name) {
        if (name == null) {
            return null;
        }
        return name.replaceAll("([a-z0-9])([A-Z])", "$1_$2").toLowerCase();
    }
}
