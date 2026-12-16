package com.interxlab.frame.users.security;

import java.util.List;

import org.springframework.security.authentication.AbstractAuthenticationToken;

public class AccountAuthentication extends AbstractAuthenticationToken {

    private final CurrentUser user;

    public AccountAuthentication(CurrentUser user) {
        super(List.of());
        this.user = user;
        setAuthenticated(true);
    }

    @Override
    public Object getCredentials() {
        return "";
    }

    @Override
    public CurrentUser getPrincipal() {
        return user;
    }
}
