package com.interxlab.frame.users.dto;

import com.interxlab.frame.users.entity.Account;
import com.interxlab.frame.users.entity.Tier;
import com.interxlab.frame.users.service.PasswordPolicy;

public record IssuedView(long id, String username, String email, String role, boolean isSuperuser, String tier,
                         boolean isActive, String tempPassword, int tempPasswordDays) {

    public static IssuedView of(Account account, String tempPassword) {
        return new IssuedView(account.getId(), account.getUsername(), account.getEmail(), account.getRole(),
                account.getTier() == Tier.SYSTEM_ADMIN, account.getTier().code(), account.isActive(),
                tempPassword, PasswordPolicy.TEMP_DAYS);
    }
}
