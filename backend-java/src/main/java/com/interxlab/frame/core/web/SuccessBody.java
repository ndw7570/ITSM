package com.interxlab.frame.core.web;

import java.util.Map;

public record SuccessBody(boolean success, String code, int codeNo, String message, Map<String, Object> meta, Object results) {
}
