package com.interxlab.frame.core.security;

import java.lang.reflect.AnnotatedElement;
import java.util.Arrays;
import java.util.List;
import java.util.Optional;

import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;

import org.springframework.core.annotation.AnnotatedElementUtils;
import org.springframework.stereotype.Component;
import org.springframework.web.method.HandlerMethod;
import org.springframework.web.servlet.HandlerInterceptor;

import com.interxlab.frame.config.FrameProperties;
import com.interxlab.frame.core.error.CoreCodes;
import com.interxlab.frame.core.error.FrameException;
import com.interxlab.frame.users.security.CurrentUser;

@Component
public class RoleGuard implements HandlerInterceptor {

    public static final String OWN_PACKAGE = "com.interxlab";

    private final FrameProperties properties;

    public RoleGuard(FrameProperties properties) {
        this.properties = properties;
    }

    @Override
    public boolean preHandle(HttpServletRequest request, HttpServletResponse response, Object handler) {
        if (!(handler instanceof HandlerMethod method) || !method.getBeanType().getName().startsWith(OWN_PACKAGE + ".")) {
            return true;
        }
        if (PublicEndpoints.isPublic(method)) {
            return true;
        }
        CurrentUser user = CurrentUser.get().orElseThrow(() -> new FrameException(CoreCodes.AUTH_REQUIRED));
        boolean allowed = decide(user, method.getMethod())
                .or(() -> decideAction(user, method.getBeanType(), method.getMethod().getName()))
                .or(() -> decide(user, method.getBeanType()))
                .orElse(false);
        if (!allowed) {
            throw new FrameException(CoreCodes.PERMISSION_DENIED);
        }
        return true;
    }

    private Optional<Boolean> decide(CurrentUser user, AnnotatedElement element) {
        AllowedRoles roles = AnnotatedElementUtils.findMergedAnnotation(element, AllowedRoles.class);
        boolean signedIn = AnnotatedElementUtils.hasAnnotation(element, SignedIn.class);
        if (roles != null && signedIn) {
            throw new IllegalStateException(element + " 에 @AllowedRoles 와 @SignedIn 을 같이 달 수 없습니다");
        }
        if (signedIn) {
            return Optional.of(true);
        }
        if (roles == null) {
            return Optional.empty();
        }
        return Optional.of(hasRole(user, Optional.of(roles.value())));
    }

    private Optional<Boolean> decideAction(CurrentUser user, Class<?> type, String action) {
        List<ActionRoles> matches = AnnotatedElementUtils.findMergedRepeatableAnnotations(type, ActionRoles.class).stream()
                .filter(table -> Arrays.asList(table.actions()).contains(action))
                .toList();
        if (matches.size() > 1) {
            throw new IllegalStateException(type.getName() + " 의 @ActionRoles 에 동작 「" + action + "」 이 두 번 있습니다");
        }
        return matches.stream().findFirst().map(table -> hasRole(user, Optional.of(table.roles())));
    }

    boolean hasRole(CurrentUser user, Optional<String[]> allowed) {
        if (allowed.isEmpty() || allowed.get().length == 0) {
            return false;
        }
        if (user.hasFullPower()) {
            return true;
        }
        if (user.role() == null) {
            return false;
        }
        List<String> table = Arrays.asList(allowed.get());
        return table.contains(user.role())
                || (table.contains(AllowedRoles.ANY_ROLE) && properties.roles().containsKey(user.role()));
    }
}
