package com.interxlab.frame.users.security;

import java.time.Instant;

import org.springframework.core.convert.converter.Converter;
import org.springframework.security.authentication.AbstractAuthenticationToken;
import org.springframework.security.oauth2.jwt.Jwt;
import org.springframework.security.oauth2.server.resource.InvalidBearerTokenException;
import org.springframework.stereotype.Component;

import com.interxlab.frame.core.error.CoreCodes;
import com.interxlab.frame.core.security.CodedAuthenticationException;
import com.interxlab.frame.users.entity.Account;
import com.interxlab.frame.users.repository.AccountRepository;
import com.interxlab.frame.users.service.TokenService;

@Component
public class AccountJwtConverter implements Converter<Jwt, AbstractAuthenticationToken> {

    private final AccountRepository accounts;

    public AccountJwtConverter(AccountRepository accounts) {
        this.accounts = accounts;
    }

    @Override
    public AbstractAuthenticationToken convert(Jwt jwt) {
        if (!TokenService.ACCESS.equals(jwt.getClaimAsString(TokenService.TYPE))) {
            throw new InvalidBearerTokenException("접근 토큰이 아닙니다");
        }
        long id;
        try {
            id = Long.parseLong(jwt.getSubject());
        } catch (NumberFormatException ex) {
            throw new InvalidBearerTokenException("토큰의 계정 번호가 올바르지 않습니다");
        }
        Account account = accounts.findById(id)
                .filter(Account::isActive)
                .filter(a -> !a.isRemoved())
                .orElseThrow(() -> new InvalidBearerTokenException("계정이 없거나 잠겼습니다"));
        Object version = jwt.getClaims().get(TokenService.VERSION);
        if (!(version instanceof Number number) || number.intValue() != account.getTokenVersion()) {
            throw new InvalidBearerTokenException("비밀번호가 바뀌어 다시 로그인해야 합니다");
        }
        if (account.tempPasswordExpired(Instant.now())) {
            throw new CodedAuthenticationException(CoreCodes.TEMP_PASSWORD_EXPIRED,
                    "임시 비밀번호가 만료되었습니다. 관리자에게 재발급을 요청해 주세요.");
        }
        return new AccountAuthentication(new CurrentUser(account.getId(), account.getUsername(), account.getName(), account.getTier(),
                account.getRole(), account.isMustChangePassword()));
    }
}
