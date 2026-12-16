package com.interxlab.frame.core.web;

import java.util.List;

import com.interxlab.frame.core.error.FieldError;

public record ErrorBody(boolean success, String code, int codeNo, String message, List<FieldError> errors, String requestId) {
}
