package com.interxlab.frame.core.web;

import java.io.IOException;
import java.util.List;

import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.http.converter.HttpMessageNotReadableException;
import org.springframework.security.access.AccessDeniedException;
import org.springframework.security.core.AuthenticationException;
import org.springframework.web.ErrorResponse;
import org.springframework.web.HttpMediaTypeNotAcceptableException;
import org.springframework.web.HttpMediaTypeNotSupportedException;
import org.springframework.web.HttpRequestMethodNotSupportedException;
import org.springframework.web.bind.MethodArgumentNotValidException;
import org.springframework.web.bind.MissingServletRequestParameterException;
import org.springframework.web.bind.annotation.ExceptionHandler;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.RestControllerAdvice;
import org.springframework.web.method.annotation.MethodArgumentTypeMismatchException;
import org.springframework.web.servlet.NoHandlerFoundException;
import org.springframework.web.servlet.resource.NoResourceFoundException;

import com.interxlab.frame.core.error.CoreCodes;
import com.interxlab.frame.core.error.ErrorCode;
import com.interxlab.frame.core.error.ErrorCodes;
import com.interxlab.frame.core.error.FieldError;
import com.interxlab.frame.core.error.FrameException;
import com.interxlab.frame.core.security.CodedAuthenticationException;
import com.interxlab.frame.core.text.Names;

@RestControllerAdvice
public class FrameExceptionHandler {

    private static final Logger log = LoggerFactory.getLogger(FrameExceptionHandler.class);

    private final ErrorWriter writer;
    private final ErrorCodes codes;

    public FrameExceptionHandler(ErrorWriter writer, ErrorCodes codes) {
        this.writer = writer;
        this.codes = codes;
    }

    record Resolved(ErrorCode code, String message, List<FieldError> errors) {
        Resolved(ErrorCode code) {
            this(code, null, List.of());
        }
    }

    @ExceptionHandler(Exception.class)
    public void handle(Exception ex, HttpServletRequest request, HttpServletResponse response) throws IOException {
        Resolved resolved = resolve(ex);
        if (resolved.code().status() >= 500) {
            log.error("처리하지 못한 예외 request_id={}", RequestIdFilter.of(request), ex);
        }
        if (ex instanceof HttpRequestMethodNotSupportedException notSupported && notSupported.getSupportedMethods() != null) {
            response.setHeader("Allow", String.join(", ", notSupported.getSupportedMethods()));
        }
        writer.write(request, response, resolved.code(), resolved.message(), resolved.errors());
    }

    private Resolved resolve(Exception ex) {
        if (ex instanceof FrameException frame) {
            return new Resolved(frame.code(), frame.getMessage(), frame.errors());
        }
        if (ex instanceof MethodArgumentNotValidException invalid) {
            List<FieldError> errors = invalid.getBindingResult().getFieldErrors().stream()
                    .map(e -> new FieldError(Names.snake(e.getField()), Names.snake(e.getCode()), e.getDefaultMessage()))
                    .toList();
            return new Resolved(CoreCodes.VALIDATION_FAILED, null, errors);
        }
        if (ex instanceof MethodArgumentTypeMismatchException mismatch) {
            if (mismatch.getParameter().hasParameterAnnotation(PathVariable.class)) {
                return new Resolved(CoreCodes.NOT_FOUND);
            }
            return new Resolved(CoreCodes.INVALID_FILTER_VALUE, null,
                    List.of(new FieldError(mismatch.getName(), "invalid", "값의 형식이 올바르지 않습니다.")));
        }
        if (ex instanceof MissingServletRequestParameterException missing) {
            return new Resolved(CoreCodes.VALIDATION_FAILED, null,
                    List.of(new FieldError(missing.getParameterName(), "required", "꼭 넣어야 합니다.")));
        }
        if (ex instanceof HttpMessageNotReadableException) {
            return new Resolved(CoreCodes.VALIDATION_FAILED);
        }
        if (ex instanceof NoResourceFoundException || ex instanceof NoHandlerFoundException) {
            return new Resolved(CoreCodes.NOT_FOUND);
        }
        if (ex instanceof HttpRequestMethodNotSupportedException) {
            return new Resolved(CoreCodes.METHOD_NOT_ALLOWED);
        }
        if (ex instanceof HttpMediaTypeNotAcceptableException) {
            return new Resolved(CoreCodes.NOT_ACCEPTABLE);
        }
        if (ex instanceof HttpMediaTypeNotSupportedException) {
            return new Resolved(CoreCodes.UNSUPPORTED_MEDIA_TYPE);
        }
        if (ex instanceof AccessDeniedException) {
            return new Resolved(CoreCodes.PERMISSION_DENIED);
        }
        if (ex instanceof CodedAuthenticationException coded) {
            return new Resolved(coded.code());
        }
        if (ex instanceof AuthenticationException) {
            return new Resolved(CoreCodes.AUTH_REQUIRED);
        }
        if (ex instanceof ErrorResponse spring) {
            int status = spring.getStatusCode().value();
            return new Resolved(codes.all().stream()
                    .filter(c -> c.status() == status && status >= 400)
                    .findFirst()
                    .orElse(CoreCodes.SERVER_ERROR));
        }
        return new Resolved(CoreCodes.SERVER_ERROR);
    }
}
