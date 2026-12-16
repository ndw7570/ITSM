package com.interxlab.frame.users;

import static org.assertj.core.api.Assertions.assertThat;

import java.time.Instant;
import java.time.temporal.ChronoUnit;
import java.util.Map;

import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.http.HttpMethod;
import org.springframework.security.crypto.password.PasswordEncoder;

import com.interxlab.frame.core.audit.AuditEntry;
import com.interxlab.frame.users.entity.Account;
import com.interxlab.frame.users.entity.Tier;
import com.interxlab.frame.users.service.PasswordPolicy;

class PasswordAndTokenTest extends AccountApiSupport {

    private static final String NEW = "Qz7-kp2-wr9x-new";

    @Autowired
    PasswordEncoder encoder;

    record Tokens(String access, String refresh) {

        String bearer() {
            return "Bearer " + access;
        }
    }

    Res loginRaw(String username, String password) throws Exception {
        return callWith(HttpMethod.POST, "/users/auth/login", null, Map.of("username", username, "password", password));
    }

    Tokens login(Account account) throws Exception {
        return login(account.getUsername(), TestAccounts.passwordOf(account.getUsername()));
    }

    Tokens login(String username, String password) throws Exception {
        Res res = loginRaw(username, password);
        assertThat(res.status()).as(res.body().toString()).isEqualTo(200);
        return new Tokens(res.results().path("access").asText(), res.results().path("refresh").asText());
    }

    int me(Tokens tokens) throws Exception {
        return callWith(HttpMethod.GET, "/users/me", tokens.bearer(), null).status();
    }

    Res refresh(String refresh) throws Exception {
        return callWith(HttpMethod.POST, "/users/auth/refresh", null, Map.of("refresh", refresh));
    }

    Res changePassword(Tokens tokens, String current, String next) throws Exception {
        return callWith(HttpMethod.POST, "/users/password", tokens.bearer(),
                Map.of("current_password", current, "new_password", next));
    }

    Res reset(Account actor, Account target) throws Exception {
        return call(HttpMethod.POST, "/users/accounts/" + target.getId() + "/password/reset", actor, null);
    }

    Account temporary(String name) {
        Account account = who(name, Tier.ADMIN);
        account.markTemporary(Instant.now().plus(7, ChronoUnit.DAYS));
        return accounts.save(account);
    }

    @Test
    void loginHandsBackBothTokens() throws Exception {
        Tokens tokens = login(who("lg-member", Tier.USER));

        assertThat(tokens.access()).isNotBlank();
        assertThat(tokens.refresh()).isNotBlank();
        assertThat(me(tokens)).isEqualTo(200);
    }

    @Test
    void aWrongPasswordAnUnknownNameAndALockedAccountAllLookAlike() throws Exception {
        Account member = who("lg-member2", Tier.USER);
        Res wrong = loginRaw("lg-member2", "not-the-password");
        Res unknown = loginRaw("nobody-here", "whatever-password");
        member.setActive(false);
        accounts.saveAndFlush(member);
        Res locked = loginRaw("lg-member2", TestAccounts.passwordOf("lg-member2"));

        for (Res res : new Res[] {wrong, unknown, locked}) {
            assertThat(res.status()).isEqualTo(401);
            assertThat(res.code()).isEqualTo("AUTH_FAILED");
            assertThat(res.message()).isEqualTo(wrong.message());
        }
    }

    @Test
    void anExpiredTempPasswordCannotLogIn() throws Exception {
        Account account = temporary("ex-member");
        account.markTemporary(Instant.now().minus(1, ChronoUnit.DAYS));
        accounts.saveAndFlush(account);

        Res res = loginRaw("ex-member", TestAccounts.passwordOf("ex-member"));

        assertThat(res.status()).isEqualTo(401);
        assertThat(res.code()).isEqualTo("TEMP_PASSWORD_EXPIRED");
    }

    @Test
    void aTokenStopsWorkingOnceTheTempPasswordExpires() throws Exception {
        Account account = temporary("ex-member2");
        Tokens tokens = login(account);
        account.markTemporary(Instant.now().minus(1, ChronoUnit.MINUTES));
        accounts.saveAndFlush(account);

        Res res = changePassword(tokens, TestAccounts.passwordOf("ex-member2"), NEW);

        assertThat(res.status()).isEqualTo(401);
        assertThat(res.code()).isEqualTo("TEMP_PASSWORD_EXPIRED");
    }

    @Test
    void withATempPasswordOtherApisAreBlocked() throws Exception {
        Tokens tokens = login(temporary("g-admin"));

        Res res = callWith(HttpMethod.GET, "/users/accounts", tokens.bearer(), null);

        assertThat(res.status()).isEqualTo(403);
        assertThat(res.code()).isEqualTo("PASSWORD_CHANGE_REQUIRED");
    }

    @Test
    void withATempPasswordMePasswordChangeAndLogoutStayOpen() throws Exception {
        Tokens tokens = login(temporary("g-admin2"));

        assertThat(me(tokens)).isEqualTo(200);
        assertThat(callWith(HttpMethod.POST, "/users/auth/logout", tokens.bearer(), Map.of("refresh", tokens.refresh())).status())
                .isEqualTo(200);
    }

    @Test
    void afterTheChangeEverythingOpensAndTheFlagClears() throws Exception {
        Account account = temporary("g-admin3");
        Tokens tokens = login(account);
        assertThat(callWith(HttpMethod.GET, "/users/me", tokens.bearer(), null).results().path("must_change_password").asBoolean())
                .isTrue();

        Res res = changePassword(tokens, TestAccounts.passwordOf("g-admin3"), NEW);

        assertThat(res.status()).isEqualTo(200);
        assertThat(res.results().path("must_change_password").asBoolean()).isFalse();
        Tokens fresh = new Tokens(res.results().path("access").asText(), res.results().path("refresh").asText());
        assertThat(callWith(HttpMethod.GET, "/users/accounts", fresh.bearer(), null).status()).isEqualTo(200);
        Account row = reload(account);
        assertThat(row.isMustChangePassword()).isFalse();
        assertThat(row.getTempPasswordExpiresAt()).isNull();
        assertThat(encoder.matches(NEW, row.getPassword())).isTrue();
        assertThat(auditsOf("비밀번호 변경").get(0).getActorRole()).isEqualTo(AuditEntry.SYSTEM_ROLE);
    }

    @Test
    void aRolelessUserChangingTheirPasswordIsRecordedAsSelf() throws Exception {
        Account member = who("pc-member", Tier.USER);

        assertThat(changePassword(login(member), TestAccounts.passwordOf("pc-member"), NEW).status()).isEqualTo(200);
        assertThat(auditsOf("비밀번호 변경").get(0).getActorRole()).isEqualTo(AuditEntry.SELF_ROLE);
    }

    @Test
    void theCurrentPasswordMustMatchAndTheNewOneMustBeStrongAndDifferent() throws Exception {
        Account member = who("pc-member2", Tier.USER, "role_a");
        Tokens tokens = login(member);
        String current = TestAccounts.passwordOf("pc-member2");

        assertThat(changePassword(tokens, "아무거나", NEW).status()).isEqualTo(400);
        assertThat(changePassword(tokens, current, "12345678").status()).isEqualTo(400);
        assertThat(changePassword(tokens, current, "123456789012345").status()).isEqualTo(400);
        assertThat(changePassword(tokens, current, "onlyletterslong").status()).isEqualTo(400);
        assertThat(changePassword(tokens, current, "pc-member2-is-me1").status()).isEqualTo(400);
        Res same = changePassword(tokens, current, current);
        assertThat(same.status()).isEqualTo(400);
        assertThat(same.body().path("errors").get(0).path("field").asText()).isEqualTo("new_password");
    }

    @Test
    void ownPasswordChangeKillsOldTokensAndHandsBackWorkingOnes() throws Exception {
        Account member = who("r-member", Tier.USER);
        Tokens old = login(member);

        Res res = changePassword(old, TestAccounts.passwordOf("r-member"), NEW);
        Tokens fresh = new Tokens(res.results().path("access").asText(), res.results().path("refresh").asText());

        assertThat(me(old)).isEqualTo(401);
        assertThat(refresh(old.refresh()).status()).isEqualTo(401);
        assertThat(me(fresh)).isEqualTo(200);
        assertThat(refresh(fresh.refresh()).status()).isEqualTo(200);
    }

    @Test
    void anAdminResetKillsExistingTokens() throws Exception {
        Account member = who("r-member2", Tier.USER);
        Tokens tokens = login(member);

        assertThat(reset(who("r-boss", Tier.ADMIN), member).status()).isEqualTo(200);

        assertThat(me(tokens)).isEqualTo(401);
        assertThat(refresh(tokens.refresh()).status()).isEqualTo(401);
    }

    @Test
    void lockingKillsTokensAtOnceAndReopeningDoesNotReviveThem() throws Exception {
        Account member = who("r-member3", Tier.USER);
        Account boss = who("r-boss3", Tier.ADMIN);
        Tokens tokens = login(member);

        call(HttpMethod.PATCH, "/users/accounts/" + member.getId() + "/active", boss, Map.of("is_active", false, "reason", "x"));
        assertThat(me(tokens)).isEqualTo(401);
        assertThat(refresh(tokens.refresh()).status()).isEqualTo(401);

        call(HttpMethod.PATCH, "/users/accounts/" + member.getId() + "/active", boss, Map.of("is_active", true, "reason", "y"));
        assertThat(me(tokens)).isEqualTo(401);
        assertThat(login(member).access()).isNotBlank();
    }

    @Test
    void aRefreshTokenWorksOnceThenIsRotatedOut() throws Exception {
        Tokens tokens = login(who("rt-member", Tier.USER));

        Res first = refresh(tokens.refresh());
        Res again = refresh(tokens.refresh());

        assertThat(first.status()).isEqualTo(200);
        assertThat(first.results().path("refresh").asText()).isNotEqualTo(tokens.refresh());
        assertThat(again.status()).isEqualTo(401);
        assertThat(again.code()).isEqualTo("TOKEN_INVALID");
        assertThat(refresh(first.results().path("refresh").asText()).status()).isEqualTo(200);
    }

    @Test
    void anAccessTokenIsNotARefreshToken() throws Exception {
        Tokens tokens = login(who("rt-member2", Tier.USER));

        assertThat(refresh(tokens.access()).status()).isEqualTo(401);
        assertThat(refresh("broken").status()).isEqualTo(401);
    }

    @Test
    void logoutKillsTheRefreshToken() throws Exception {
        Tokens tokens = login(who("lo-member", Tier.USER));

        Res res = callWith(HttpMethod.POST, "/users/auth/logout", tokens.bearer(), Map.of("refresh", tokens.refresh()));

        assertThat(res.status()).isEqualTo(200);
        assertThat(res.results().path("logged_out").asBoolean()).isTrue();
        assertThat(refresh(tokens.refresh()).status()).isEqualTo(401);
    }

    @Test
    void nobodyLogsOutSomeoneElse() throws Exception {
        Tokens theirs = login(who("lo-member2", Tier.USER));
        Tokens mine = login(who("lo-boss", Tier.ADMIN));

        Res res = callWith(HttpMethod.POST, "/users/auth/logout", mine.bearer(), Map.of("refresh", theirs.refresh()));

        assertThat(res.status()).isEqualTo(403);
        assertThat(refresh(theirs.refresh()).status()).isEqualTo(200);
    }

    @Test
    void verifyAcceptsALiveTokenAndRefusesABrokenOrUsedOne() throws Exception {
        Tokens tokens = login(who("vf-member", Tier.USER));

        assertThat(callWith(HttpMethod.POST, "/users/auth/verify", null, Map.of("token", tokens.access())).status()).isEqualTo(200);
        assertThat(callWith(HttpMethod.POST, "/users/auth/verify", null, Map.of("token", "broken")).status()).isEqualTo(401);
        refresh(tokens.refresh());
        assertThat(callWith(HttpMethod.POST, "/users/auth/verify", null, Map.of("token", tokens.refresh())).status()).isEqualTo(401);
    }

    @Test
    void whoMayReset() throws Exception {
        Account target = who("pw-target", Tier.USER, "role_a");

        assertThat(reset(who("pw-m", Tier.SYSTEM_ADMIN), target).status()).isEqualTo(200);
        assertThat(reset(who("pw-a", Tier.ADMIN), target).status()).isEqualTo(200);
        assertThat(reset(who("pw-o", Tier.OPERATOR, "role_a"), target).status()).isEqualTo(403);
        assertThat(reset(who("pw-u", Tier.USER, "role_a"), target).status()).isEqualTo(403);
        assertThat(reset(who("pw-boss-a", Tier.ADMIN), who("pw-peer", Tier.ADMIN)).status()).isEqualTo(403);
        assertThat(reset(who("pw-boss-m", Tier.SYSTEM_ADMIN), who("pw-peer-m", Tier.SYSTEM_ADMIN)).status()).isEqualTo(403);
        assertThat(callWith(HttpMethod.POST, "/users/accounts/" + target.getId() + "/password/reset", null, null).status())
                .isEqualTo(401);
    }

    @Test
    void aResetChangesThePasswordMarksItTemporaryAndLeavesATrailWithoutIt() throws Exception {
        Account boss = who("rs-boss", Tier.SYSTEM_ADMIN);
        Account target = who("rs-target", Tier.USER, "role_a");

        Res res = reset(boss, target);

        String temp = res.results().path("temp_password").asText();
        assertThat(res.results().path("temp_password_days").asInt()).isEqualTo(PasswordPolicy.TEMP_DAYS);
        Account row = reload(target);
        assertThat(encoder.matches(TestAccounts.passwordOf("rs-target"), row.getPassword())).isFalse();
        assertThat(encoder.matches(temp, row.getPassword())).isTrue();
        assertThat(row.isMustChangePassword()).isTrue();
        assertThat(row.getTempPasswordExpiresAt()).isNotNull();
        AuditEntry entry = auditsOf("비밀번호 재발급").get(0);
        assertThat(entry.getActorId()).isEqualTo(boss.getId());
        assertThat(entry.getDetail()).contains("#" + target.getId()).doesNotContain("rs-target").doesNotContain(temp);
    }

    @Test
    void twoResetsGiveDifferentPasswords() throws Exception {
        Account boss = who("rs-boss2", Tier.SYSTEM_ADMIN);
        Account target = who("rs-target2", Tier.USER);

        String first = reset(boss, target).results().path("temp_password").asText();
        String second = reset(boss, target).results().path("temp_password").asText();

        assertThat(first).isNotEqualTo(second);
    }

    @Test
    void resettingYourOwnIs400AndAMissingAccountIs404() throws Exception {
        Account boss = who("rs-boss3", Tier.SYSTEM_ADMIN);

        assertThat(reset(boss, boss).status()).isEqualTo(400);
        assertThat(encoder.matches(TestAccounts.passwordOf("rs-boss3"), reload(boss).getPassword())).isTrue();
        assertThat(call(HttpMethod.POST, "/users/accounts/999999/password/reset", boss, null).status()).isEqualTo(404);
    }

    @Test
    void temporaryPasswordsPassThePolicy() {
        for (int i = 0; i < 200; i++) {
            assertThat(PasswordPolicy.problems(PasswordPolicy.makeTemporary("someone@example.com"), "someone@example.com")).isEmpty();
        }
    }
}
