package com.interxlab.frame.users.dto;

import com.interxlab.frame.users.entity.Account;
import com.interxlab.frame.users.entity.Tier;

public record AccountView(long id, String username, String email, String role, boolean isSuperuser, String tier,
                          boolean isActive) {

    public static AccountView of(Account account) {
        return new AccountView(account.getId(), account.getUsername(), account.getEmail(), account.getRole(),
                account.getTier() == Tier.SYSTEM_ADMIN, account.getTier().code(), account.isActive());
    }
}
