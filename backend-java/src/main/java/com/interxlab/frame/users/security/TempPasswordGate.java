package com.interxlab.frame.users.security;

import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;

import org.springframework.core.annotation.AnnotatedElementUtils;
import org.springframework.stereotype.Component;
import org.springframework.web.method.HandlerMethod;
import org.springframework.web.servlet.HandlerInterceptor;

import com.interxlab.frame.core.error.CoreCodes;
import com.interxlab.frame.core.error.FrameException;
import com.interxlab.frame.core.security.PublicEndpoints;

@Component
public class TempPasswordGate implements HandlerInterceptor {

    @Override
    public boolean preHandle(HttpServletRequest request, HttpServletResponse response, Object handler) {
        if (!(handler instanceof HandlerMethod method) || PublicEndpoints.isPublic(method) || isOpen(method)) {
            return true;
        }
        if (CurrentUser.get().filter(CurrentUser::mustChangePassword).isPresent()) {
            throw new FrameException(CoreCodes.PASSWORD_CHANGE_REQUIRED);
        }
        return true;
    }

    private static boolean isOpen(HandlerMethod method) {
        return AnnotatedElementUtils.hasAnnotation(method.getMethod(), OpenWithTempPassword.class)
                || AnnotatedElementUtils.hasAnnotation(method.getBeanType(), OpenWithTempPassword.class);
    }
}
