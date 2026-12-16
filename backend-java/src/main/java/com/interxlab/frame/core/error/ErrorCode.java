package com.interxlab.frame.core.error;

public record ErrorCode(String name, int number, int status, String defaultMessage) {

    public String messageKey() {
        return "error." + name;
    }
}
