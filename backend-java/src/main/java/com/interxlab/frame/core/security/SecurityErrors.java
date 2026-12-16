package com.interxlab.frame.core.security;

import java.io.IOException;
import java.util.List;

import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;

import org.springframework.security.access.AccessDeniedException;
import org.springframework.security.core.AuthenticationException;
import org.springframework.security.oauth2.server.resource.InvalidBearerTokenException;
import org.springframework.security.web.AuthenticationEntryPoint;
import org.springframework.security.web.access.AccessDeniedHandler;
import org.springframework.stereotype.Component;

import com.interxlab.frame.core.error.CoreCodes;
import com.interxlab.frame.core.error.ErrorCode;
import com.interxlab.frame.core.web.ErrorWriter;

@Component
public class SecurityErrors implements AuthenticationEntryPoint, AccessDeniedHandler {

    private final ErrorWriter writer;

    public SecurityErrors(ErrorWriter writer) {
        this.writer = writer;
    }

    @Override
    public void commence(HttpServletRequest request, HttpServletResponse response, AuthenticationException ex)
            throws IOException {
        ErrorCode code;
        if (ex instanceof CodedAuthenticationException coded) {
            code = coded.code();
        } else if (ex instanceof InvalidBearerTokenException) {
            code = CoreCodes.TOKEN_INVALID;
        } else {
            code = CoreCodes.AUTH_REQUIRED;
        }
        writer.write(request, response, code, null, List.of());
    }

    @Override
    public void handle(HttpServletRequest request, HttpServletResponse response, AccessDeniedException ex)
            throws IOException {
        writer.write(request, response, CoreCodes.PERMISSION_DENIED, null, List.of());
    }
}
