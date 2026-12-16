package com.interxlab.frame.users.dto;

import java.util.List;

import com.interxlab.frame.users.entity.Account;
import com.interxlab.frame.users.entity.Tier;

public record MeView(long id, String username, String email, String role, boolean isSuperuser, String tier,
                     List<String> grantableRoles, boolean mustChangePassword) {

    public static MeView of(Account account, List<String> grantableRoles) {
        return new MeView(account.getId(), account.getUsername(), account.getEmail(), account.getRole(),
                account.getTier() == Tier.SYSTEM_ADMIN, account.getTier().code(), grantableRoles,
                account.isMustChangePassword());
    }
}
