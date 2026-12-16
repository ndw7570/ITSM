package com.interxlab.frame.core.error;

import java.util.List;

public class FrameException extends RuntimeException {

    private final ErrorCode code;
    private final List<FieldError> errors;

    public FrameException(ErrorCode code) {
        this(code, null, List.of());
    }

    public FrameException(ErrorCode code, String message) {
        this(code, message, List.of());
    }

    public FrameException(ErrorCode code, String message, List<FieldError> errors) {
        super(message);
        this.code = code;
        this.errors = List.copyOf(errors);
    }

    public ErrorCode code() {
        return code;
    }

    public List<FieldError> errors() {
        return errors;
    }
}
