package com.interxlab.frame.users.service;

import java.time.Instant;
import java.util.List;
import java.util.Optional;

import org.springframework.dao.DataIntegrityViolationException;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.security.oauth2.jwt.Jwt;
import org.springframework.security.oauth2.jwt.JwtDecoder;
import org.springframework.security.oauth2.jwt.JwtException;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import com.interxlab.frame.core.audit.Audit;
import com.interxlab.frame.core.audit.AuditEntry;
import com.interxlab.frame.core.error.CoreCodes;
import com.interxlab.frame.core.error.FrameException;
import com.interxlab.frame.users.entity.Account;
import com.interxlab.frame.users.entity.RevokedToken;
import com.interxlab.frame.users.repository.AccountRepository;
import com.interxlab.frame.users.repository.RevokedTokenRepository;
import com.interxlab.frame.users.security.CurrentUser;

@Service
public class AuthService {

    private static final String LOGIN_FAILED = "로그인 ID 또는 비밀번호가 맞지 않습니다.";

    private final AccountRepository accounts;
    private final RevokedTokenRepository revoked;
    private final PasswordEncoder encoder;
    private final JwtDecoder decoder;
    private final TokenService tokens;
    private final Audit audit;
    private final String missingAccountHash;

    public AuthService(AccountRepository accounts, RevokedTokenRepository revoked, PasswordEncoder encoder,
                       JwtDecoder decoder, TokenService tokens, Audit audit) {
        this.accounts = accounts;
        this.revoked = revoked;
        this.encoder = encoder;
        this.decoder = decoder;
        this.tokens = tokens;
        this.audit = audit;
        this.missingAccountHash = encoder.encode(PasswordPolicy.makeTemporary(null));
    }

    @Transactional(readOnly = true)
    public TokenService.Tokens login(String username, String password) {
        AccountErrors.required(username, "username");
        AccountErrors.required(password, "password");
        Account account = accounts.findByUsername(username).orElse(null);
        boolean matches = encoder.matches(password, account == null ? missingAccountHash : account.getPassword());
        if (account == null || !matches || !account.isActive() || account.isRemoved()) {
            throw new FrameException(CoreCodes.AUTH_FAILED, LOGIN_FAILED);
        }
        if (account.tempPasswordExpired(Instant.now())) {
            throw new FrameException(CoreCodes.TEMP_PASSWORD_EXPIRED, "임시 비밀번호 사용 기한이 지났습니다. 담당자에게 재발급을 요청해 주세요.");
        }
        return tokens.issue(account);
    }

    @Transactional
    public TokenService.Tokens refresh(String refreshToken) {
        AccountErrors.required(refreshToken, "refresh");
        Jwt jwt = decodeRefresh(refreshToken).orElseThrow(AuthService::invalidToken);
        if (revoked.existsById(jwt.getId())) {
            throw invalidToken();
        }
        Account account = accounts.findById(Long.parseLong(jwt.getSubject()))
                .filter(Account::isActive)
                .filter(a -> !a.isRemoved())
                .orElseThrow(AuthService::invalidToken);
        if (!(jwt.getClaims().get(TokenService.VERSION) instanceof Number version) || version.intValue() != account.getTokenVersion()) {
            throw invalidToken();
        }
        revoke(jwt, account.getId());
        return tokens.issue(account);
    }

    @Transactional
    public void logout(CurrentUser actor, String refreshToken) {
        AccountErrors.required(refreshToken, "refresh");
        Jwt jwt = decodeRefresh(refreshToken)
                .orElseThrow(() -> AccountErrors.invalid("refresh", "invalid", "올바른 갱신 토큰이 아닙니다."));
        if (Long.parseLong(jwt.getSubject()) != actor.id()) {
            throw AccountErrors.denied("자기 토큰만 로그아웃할 수 있습니다.");
        }
        if (!revoked.existsById(jwt.getId())) {
            revoke(jwt, actor.id());
        }
    }

    @Transactional(readOnly = true)
    public void verify(String token) {
        AccountErrors.required(token, "token");
        Jwt jwt;
        try {
            jwt = decoder.decode(token);
        } catch (JwtException broken) {
            throw invalidToken();
        }
        if (jwt.getId() != null && revoked.existsById(jwt.getId())) {
            throw invalidToken();
        }
    }

    @Transactional
    public TokenService.Tokens changePassword(CurrentUser actor, String current, String next) {
        AccountErrors.required(current, "current_password");
        AccountErrors.required(next, "new_password");
        Account account = accounts.findForUpdate(actor.id()).orElseThrow(() -> new FrameException(CoreCodes.NOT_FOUND));
        if (!encoder.matches(current, account.getPassword())) {
            throw AccountErrors.invalid("current_password", "mismatch", "현재 비밀번호가 맞지 않습니다.");
        }
        if (current.equals(next)) {
            throw AccountErrors.invalid("new_password", "same", "지금 쓰는 비밀번호와 다르게 정해 주세요.");
        }
        List<String> problems = PasswordPolicy.problems(next, account.getUsername());
        if (!problems.isEmpty()) {
            throw AccountErrors.invalid("new_password", problems);
        }
        account.changePassword(encoder.encode(next));
        account.clearTemporary();
        audit.record(actor, "비밀번호 변경", "", account, AuditEntry.SELF_ROLE);
        return tokens.issue(account);
    }

    private Optional<Jwt> decodeRefresh(String token) {
        if (token == null || token.isBlank()) {
            return Optional.empty();
        }
        try {
            Jwt jwt = decoder.decode(token);
            if (!TokenService.REFRESH.equals(jwt.getClaimAsString(TokenService.TYPE)) || jwt.getId() == null
                    || jwt.getSubject() == null || !jwt.getSubject().matches("\\d{1,18}")) {
                return Optional.empty();
            }
            return Optional.of(jwt);
        } catch (JwtException broken) {
            return Optional.empty();
        }
    }

    private void revoke(Jwt jwt, long accountId) {
        try {
            revoked.saveAndFlush(new RevokedToken(jwt.getId(), accountId, jwt.getExpiresAt()));
        } catch (DataIntegrityViolationException alreadyUsed) {
            throw invalidToken();
        }
    }

    private static FrameException invalidToken() {
        return new FrameException(CoreCodes.TOKEN_INVALID);
    }
}
