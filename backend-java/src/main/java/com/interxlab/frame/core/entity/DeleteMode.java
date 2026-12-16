package com.interxlab.frame.core.entity;

import java.util.List;

import com.interxlab.frame.core.error.CoreCodes;
import com.interxlab.frame.core.error.FieldError;
import com.interxlab.frame.core.error.FrameException;

public enum DeleteMode {
    ALIVE,
    ALL,
    DELETED;

    public static final String PARAM = "soft_delete_mode";

    public static DeleteMode parse(String raw) {
        if (raw == null) {
            return ALIVE;
        }
        return switch (raw) {
            case "all" -> ALL;
            case "deleted" -> DELETED;
            default -> throw new FrameException(CoreCodes.INVALID_FILTER_VALUE, null,
                    List.of(new FieldError(PARAM, "invalid", "all 또는 deleted 만 쓸 수 있습니다.")));
        };
    }

    public boolean includesDeleted() {
        return this != ALIVE;
    }
}
