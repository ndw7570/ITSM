package com.interxlab.frame.users.security;

import java.util.Optional;

import org.springframework.security.core.Authentication;
import org.springframework.security.core.context.SecurityContextHolder;

import com.interxlab.frame.core.error.CoreCodes;
import com.interxlab.frame.core.error.FrameException;
import com.interxlab.frame.users.entity.Tier;

public record CurrentUser(long id, String username, String name, Tier tier, String role, boolean mustChangePassword) {

    public static final String ROLE_ALL = "all";

    public static Optional<CurrentUser> get() {
        Authentication authentication = SecurityContextHolder.getContext().getAuthentication();
        if (authentication != null && authentication.getPrincipal() instanceof CurrentUser user) {
            return Optional.of(user);
        }
        return Optional.empty();
    }

    public static CurrentUser require() {
        return get().orElseThrow(() -> new FrameException(CoreCodes.AUTH_REQUIRED));
    }

    public boolean hasFullPower() {
        return tier.atLeast(Tier.ADMIN);
    }

    public boolean isSystemAdmin() {
        return tier == Tier.SYSTEM_ADMIN;
    }
}
