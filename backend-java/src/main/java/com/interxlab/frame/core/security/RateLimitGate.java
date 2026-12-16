package com.interxlab.frame.core.security;

import java.util.OptionalLong;

import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;

import org.springframework.http.HttpHeaders;
import org.springframework.stereotype.Component;
import org.springframework.web.method.HandlerMethod;
import org.springframework.web.servlet.HandlerInterceptor;

import com.interxlab.frame.config.FrameProperties;
import com.interxlab.frame.config.FrameProperties.Rate;
import com.interxlab.frame.core.error.CoreCodes;
import com.interxlab.frame.core.error.FrameException;
import com.interxlab.frame.users.security.CurrentUser;

@Component
public class RateLimitGate implements HandlerInterceptor {

    private final RateLimiter limiter;
    private final Rate anon;
    private final Rate user;
    private final Rate login;

    public RateLimitGate(RateLimiter limiter, FrameProperties properties) {
        this.limiter = limiter;
        this.anon = Rate.parse(properties.rateLimits().anon());
        this.user = Rate.parse(properties.rateLimits().user());
        this.login = Rate.parse(properties.rateLimits().login());
    }

    @Override
    public boolean preHandle(HttpServletRequest request, HttpServletResponse response, Object handler) {
        if (!(handler instanceof HandlerMethod method) || !method.getBeanType().getName().startsWith(RoleGuard.OWN_PACKAGE + ".")) {
            return true;
        }
        RateLimited scope = method.getMethodAnnotation(RateLimited.class);
        OptionalLong wait;
        if (scope != null) {
            if (!RateLimited.LOGIN.equals(scope.value())) {
                throw new IllegalStateException("모르는 횟수 제한 이름입니다: " + scope.value());
            }
            wait = limiter.waitSeconds("login:" + request.getRemoteAddr(), login);
        } else {
            wait = CurrentUser.get()
                    .map(u -> limiter.waitSeconds("user:" + u.id(), user))
                    .orElseGet(() -> limiter.waitSeconds("anon:" + request.getRemoteAddr(), anon));
        }
        if (wait.isPresent()) {
            response.setHeader(HttpHeaders.RETRY_AFTER, String.valueOf(wait.getAsLong()));
            throw new FrameException(CoreCodes.RATE_LIMITED, "요청이 너무 많습니다. " + wait.getAsLong() + "초 뒤 다시 시도해 주세요.");
        }
        return true;
    }
}
