package com.interxlab.frame.core.web;

import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.util.List;

import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;

import org.springframework.http.MediaType;
import org.springframework.stereotype.Component;

import com.fasterxml.jackson.databind.ObjectMapper;
import com.interxlab.frame.core.error.ErrorCode;
import com.interxlab.frame.core.error.FieldError;

@Component
public class ErrorWriter {

    private final ObjectMapper mapper;
    private final Messages messages;

    public ErrorWriter(ObjectMapper mapper, Messages messages) {
        this.mapper = mapper;
        this.messages = messages;
    }

    public void write(HttpServletRequest request, HttpServletResponse response, ErrorCode code, String message,
                      List<FieldError> errors) throws IOException {
        String requestId = RequestIdFilter.of(request);
        ErrorBody body = new ErrorBody(false, code.name(), code.number(),
                message != null ? message : messages.of(code), errors, requestId);
        response.resetBuffer();
        response.setStatus(code.status());
        response.setHeader(RequestIdFilter.HEADER, requestId);
        response.setContentType(MediaType.APPLICATION_JSON_VALUE);
        response.setCharacterEncoding(StandardCharsets.UTF_8.name());
        mapper.writeValue(response.getOutputStream(), body);
        response.flushBuffer();
    }
}
