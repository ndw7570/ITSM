package com.interxlab.frame.core.web;

import java.util.Collection;
import java.util.Map;

import org.springframework.core.MethodParameter;
import org.springframework.http.MediaType;
import org.springframework.http.converter.HttpMessageConverter;
import org.springframework.http.converter.json.MappingJackson2HttpMessageConverter;
import org.springframework.http.server.ServerHttpRequest;
import org.springframework.http.server.ServerHttpResponse;
import org.springframework.http.server.ServletServerHttpResponse;
import org.springframework.web.bind.annotation.RestControllerAdvice;
import org.springframework.web.servlet.mvc.method.annotation.ResponseBodyAdvice;

import com.interxlab.frame.core.error.CoreCodes;
import com.interxlab.frame.core.error.ErrorCode;

@RestControllerAdvice(basePackages = "com.interxlab")
public class EnvelopeAdvice implements ResponseBodyAdvice<Object> {

    @Override
    public boolean supports(MethodParameter returnType, Class<? extends HttpMessageConverter<?>> converterType) {
        return MappingJackson2HttpMessageConverter.class.isAssignableFrom(converterType);
    }

    @Override
    public Object beforeBodyWrite(Object body, MethodParameter returnType, MediaType contentType,
                                  Class<? extends HttpMessageConverter<?>> converterType,
                                  ServerHttpRequest request, ServerHttpResponse response) {
        if (body instanceof SuccessBody || body instanceof ErrorBody) {
            return body;
        }
        if (!(response instanceof ServletServerHttpResponse servlet)) {
            throw new IllegalStateException("서블릿 응답이 아니라 상태 코드를 알 수 없습니다");
        }
        int status = servlet.getServletResponse().getStatus();
        if (status < 200 || status >= 300) {
            return body;
        }
        return envelope(body, status);
    }

    public static SuccessBody envelope(Object body, int status) {
        return envelope(body, status, "");
    }

    public static SuccessBody envelope(Object body, int status, String message) {
        ErrorCode code = status == 201 ? CoreCodes.CREATED : CoreCodes.OK;
        int count = body instanceof Collection<?> rows ? rows.size() : 1;
        return new SuccessBody(true, code.name(), code.number(), message, Map.of("count", count), body);
    }
}
