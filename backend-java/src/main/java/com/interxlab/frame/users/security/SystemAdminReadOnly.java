package com.interxlab.frame.users.security;

import java.util.Set;

import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;

import org.springframework.stereotype.Component;
import org.springframework.web.method.HandlerMethod;
import org.springframework.web.servlet.HandlerInterceptor;

import com.interxlab.frame.core.error.CoreCodes;
import com.interxlab.frame.core.error.FrameException;

@Component
public class SystemAdminReadOnly implements HandlerInterceptor {

    public static final String WHY = "시스템 관리자 계정은 권한 부여와 조회만 할 수 있습니다. 업무는 본인 업무 계정으로 처리해 주세요.";

    private static final Set<String> SAFE_METHODS = Set.of("GET", "HEAD", "OPTIONS", "TRACE");
    private static final String OPEN_PACKAGE = "com.interxlab.frame.users.";

    @Override
    public boolean preHandle(HttpServletRequest request, HttpServletResponse response, Object handler) {
        if (SAFE_METHODS.contains(request.getMethod())) {
            return true;
        }
        if (handler instanceof HandlerMethod method && method.getBeanType().getName().startsWith(OPEN_PACKAGE)) {
            return true;
        }
        if (CurrentUser.get().filter(CurrentUser::isSystemAdmin).isPresent()) {
            throw new FrameException(CoreCodes.SYSTEM_ADMIN_READONLY, WHY);
        }
        return true;
    }
}
