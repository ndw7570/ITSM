package com.interxlab.frame.core.security;

import jakarta.servlet.ServletException;
import jakarta.servlet.http.HttpServletRequest;

import org.springframework.core.annotation.AnnotatedElementUtils;
import org.springframework.security.web.util.matcher.RequestMatcher;
import org.springframework.web.method.HandlerMethod;
import org.springframework.web.servlet.HandlerExecutionChain;
import org.springframework.web.servlet.mvc.method.annotation.RequestMappingHandlerMapping;

public class PublicEndpoints implements RequestMatcher {

    private final RequestMappingHandlerMapping mapping;

    public PublicEndpoints(RequestMappingHandlerMapping mapping) {
        this.mapping = mapping;
    }

    public static boolean isPublic(HandlerMethod method) {
        return AnnotatedElementUtils.hasAnnotation(method.getMethod(), Public.class)
                || AnnotatedElementUtils.hasAnnotation(method.getBeanType(), Public.class);
    }

    @Override
    public boolean matches(HttpServletRequest request) {
        HandlerExecutionChain chain;
        try {
            chain = mapping.getHandler(request);
        } catch (ServletException noMatch) {
            return true;
        } catch (Exception ex) {
            throw new IllegalStateException("요청에 맞는 처리기를 찾다가 실패했습니다", ex);
        }
        if (chain == null) {
            return true;
        }
        return chain.getHandler() instanceof HandlerMethod method && isPublic(method);
    }
}
