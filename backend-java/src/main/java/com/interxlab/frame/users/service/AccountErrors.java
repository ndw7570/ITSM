package com.interxlab.frame.users.service;

import java.util.List;

import com.interxlab.frame.core.error.CoreCodes;
import com.interxlab.frame.core.error.FieldError;
import com.interxlab.frame.core.error.FrameException;

final class AccountErrors {

    private AccountErrors() {
    }

    static FrameException denied(String message) {
        return new FrameException(CoreCodes.PERMISSION_DENIED, message);
    }

    static FrameException conflict(String message) {
        return new FrameException(CoreCodes.STATE_CONFLICT, message);
    }

    static FrameException invalid(String field, String code, String message) {
        return new FrameException(CoreCodes.VALIDATION_FAILED, null, List.of(new FieldError(field, code, message)));
    }

    static FrameException invalid(String field, List<String> messages) {
        return new FrameException(CoreCodes.VALIDATION_FAILED, null,
                messages.stream().map(m -> new FieldError(field, "invalid", m)).toList());
    }

    static String required(String value, String field) {
        if (value == null || value.isBlank()) {
            throw invalid(field, "required", "꼭 넣어야 합니다.");
        }
        return value;
    }
}
