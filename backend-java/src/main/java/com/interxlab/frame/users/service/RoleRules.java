package com.interxlab.frame.users.service;

import java.util.ArrayList;
import java.util.List;

import org.springframework.stereotype.Component;

import com.interxlab.frame.config.FrameProperties;
import com.interxlab.frame.users.entity.Tier;
import com.interxlab.frame.users.security.CurrentUser;

@Component
public class RoleRules {

    private static final String ALL_LABEL = "전체";

    private final FrameProperties properties;

    public RoleRules(FrameProperties properties) {
        this.properties = properties;
    }

    public List<String> seatRoles() {
        return List.copyOf(properties.roles().keySet());
    }

    public boolean isKnown(String role) {
        return CurrentUser.ROLE_ALL.equals(role) || properties.roles().containsKey(role);
    }

    public List<String> grantable(CurrentUser actor) {
        if (!actor.hasFullPower()) {
            return List.of();
        }
        List<String> roles = new ArrayList<>(seatRoles());
        roles.add(CurrentUser.ROLE_ALL);
        return List.copyOf(roles);
    }

    public List<String> assignable(Tier target) {
        if (target == Tier.SYSTEM_ADMIN) {
            return List.of();
        }
        if (target == Tier.ADMIN) {
            List<String> roles = new ArrayList<>();
            roles.add(CurrentUser.ROLE_ALL);
            roles.addAll(seatRoles());
            return List.copyOf(roles);
        }
        return seatRoles();
    }

    public String label(String role) {
        if (CurrentUser.ROLE_ALL.equals(role)) {
            return ALL_LABEL;
        }
        return properties.roles().getOrDefault(role, role == null ? "" : role);
    }
}
