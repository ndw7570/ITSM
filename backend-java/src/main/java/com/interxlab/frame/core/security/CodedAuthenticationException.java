package com.interxlab.frame.core.security;

import org.springframework.security.core.AuthenticationException;

import com.interxlab.frame.core.error.ErrorCode;

public class CodedAuthenticationException extends AuthenticationException {

    private final transient ErrorCode code;

    public CodedAuthenticationException(ErrorCode code, String message) {
        super(message);
        this.code = code;
    }

    public ErrorCode code() {
        return code;
    }
}
