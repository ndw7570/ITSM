package com.interxlab.frame.users;

import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.stereotype.Component;

import com.interxlab.frame.users.entity.Account;
import com.interxlab.frame.users.entity.Tier;
import com.interxlab.frame.users.repository.AccountRepository;
import com.interxlab.frame.users.service.TokenService;

@Component
public class TestAccounts {

    private final AccountRepository accounts;
    private final PasswordEncoder encoder;
    private final TokenService tokens;

    public TestAccounts(AccountRepository accounts, PasswordEncoder encoder, TokenService tokens) {
        this.accounts = accounts;
        this.encoder = encoder;
        this.tokens = tokens;
    }

    public static String passwordOf(String username) {
        return "synthetic-pass-" + username;
    }

    public Account create(String username, Tier tier, String role) {
        Account account = new Account(username, encoder.encode(passwordOf(username)));
        account.setTier(tier);
        account.setRole(role);
        return accounts.save(account);
    }

    public String bearer(Account account) {
        return "Bearer " + tokens.issue(account).access();
    }

    public String bearerFor(String username, Tier tier, String role) {
        return bearer(create(username, tier, role));
    }
}
