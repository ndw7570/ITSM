package com.interxlab.frame.users;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;

import java.nio.file.Files;
import java.nio.file.Path;
import java.util.Map;

import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.http.HttpMethod;
import org.springframework.security.crypto.password.PasswordEncoder;

import com.interxlab.frame.core.audit.AuditEntry;
import com.interxlab.frame.users.entity.Account;
import com.interxlab.frame.users.entity.Tier;
import com.interxlab.frame.users.service.PasswordPolicy;

class AccountLifecycleTest extends AccountApiSupport {

    private static final String LOGIN = "user1@example.com";

    @Autowired
    PasswordEncoder encoder;

    Res create(Account actor, String loginId, String role) throws Exception {
        return call(HttpMethod.POST, "/users/accounts", actor, Map.of("login_id", loginId, "role", role));
    }

    Res lock(Account actor, Account target, boolean active, String reason) throws Exception {
        return call(HttpMethod.PATCH, "/users/accounts/" + target.getId() + "/active", actor,
                Map.of("is_active", active, "reason", reason));
    }

    Res remove(Account actor, Account target) throws Exception {
        return call(HttpMethod.DELETE, "/users/accounts/" + target.getId(), actor, null);
    }

    @Test
    void creatingMakesAPlainUserWithTheRoleAndATempPasswordOnce() throws Exception {
        Res res = create(who("c-boss", Tier.ADMIN, "role_c"), LOGIN, "role_a");

        assertThat(res.status()).isEqualTo(201);
        assertThat(res.code()).isEqualTo("CREATED");
        String temp = res.results().path("temp_password").asText();
        assertThat(temp).hasSize(PasswordPolicy.TEMP_LENGTH);
        assertThat(res.results().path("temp_password_days").asInt()).isEqualTo(PasswordPolicy.TEMP_DAYS);
        Account made = accounts.findByUsername(LOGIN).orElseThrow();
        assertThat(made.getRole()).isEqualTo("role_a");
        assertThat(made.getTier()).isEqualTo(Tier.USER);
        assertThat(made.isMustChangePassword()).isTrue();
        assertThat(made.getTempPasswordExpiresAt()).isNotNull();
        assertThat(made.getPassword()).isNotEqualTo(temp);
        assertThat(encoder.matches(temp, made.getPassword())).isTrue();
    }

    @Test
    void creatingIsAuditedByNumber() throws Exception {
        create(who("c-boss2", Tier.ADMIN), LOGIN, "role_a");

        AuditEntry entry = auditsOf("접속 계정 발급").get(0);
        assertThat(entry.getDetail()).startsWith("#").contains("역할 role_a").doesNotContain(LOGIN);
    }

    @Test
    void aRoleIsRequiredAndNothingIsMadeWithoutIt() throws Exception {
        Res res = create(who("c-boss3", Tier.ADMIN), LOGIN, "");

        assertThat(res.status()).isEqualTo(400);
        assertThat(accounts.findByUsername(LOGIN)).isEmpty();
    }

    @Test
    void aNewAccountCannotTakeTheAllRole() throws Exception {
        Res res = create(who("c-boss4", Tier.ADMIN), "all@example.com", "all");

        assertThat(res.status()).isEqualTo(403);
        assertThat(accounts.findByUsername("all@example.com")).isEmpty();
    }

    @Test
    void aDuplicateLoginIdIsRefusedWhateverItsCase() throws Exception {
        Account boss = who("c-boss5", Tier.ADMIN);
        create(boss, LOGIN, "role_a");

        assertThat(create(boss, LOGIN, "role_a").status()).isEqualTo(400);
        assertThat(create(boss, LOGIN.toUpperCase(), "role_a").status()).isEqualTo(400);
    }

    @Test
    void theDeletedPrefixCannotBeIssued() throws Exception {
        Res res = create(who("c-boss6", Tier.ADMIN), "Deleted-7", "role_a");

        assertThat(res.status()).isEqualTo(400);
        assertThat(res.body().path("errors").get(0).path("field").asText()).isEqualTo("login_id");
    }

    @Test
    void onlyAdminsAndAboveIssueAccounts() throws Exception {
        assertThat(create(who("c-user", Tier.USER, "role_c"), LOGIN, "role_a").status()).isEqualTo(403);
        assertThat(create(who("c-op", Tier.OPERATOR, "role_c"), LOGIN, "role_a").status()).isEqualTo(403);
        assertThat(accounts.findByUsername(LOGIN)).isEmpty();
    }

    @Test
    void lockingKeepsTheRowAndTheRoleAndReopeningBringsItBack() throws Exception {
        Account boss = who("l-boss", Tier.ADMIN);
        Account target = who("l-target", Tier.USER, "role_a");

        assertThat(lock(boss, target, false, "퇴사").status()).isEqualTo(200);
        assertThat(reload(target).isActive()).isFalse();
        assertThat(reload(target).getRole()).isEqualTo("role_a");

        assertThat(lock(boss, target, true, "다시 열기").status()).isEqualTo(200);
        assertThat(reload(target).isActive()).isTrue();
    }

    @Test
    void aLockReasonIsRequiredAndWrittenDown() throws Exception {
        Account boss = who("l-boss2", Tier.ADMIN);
        Account target = who("l-target2", Tier.USER, "role_a");

        assertThat(lock(boss, target, false, "  ").status()).isEqualTo(400);
        lock(boss, target, false, "2026-10-31 퇴사");

        assertThat(auditsOf("계정 잠금").get(0).getDetail()).isEqualTo("#" + target.getId() + " · 2026-10-31 퇴사");
    }

    @Test
    void theSameStateTwiceIsAConflict() throws Exception {
        Account boss = who("l-boss3", Tier.ADMIN);
        Account target = who("l-target3", Tier.USER);
        lock(boss, target, false, "퇴사");

        assertThat(lock(boss, target, false, "퇴사").status()).isEqualTo(409);
    }

    @Test
    void whoMayLock() throws Exception {
        Account boss = who("l-boss4", Tier.ADMIN);
        Account master = who("l-master", Tier.SYSTEM_ADMIN);
        Account peer = who("l-peer", Tier.ADMIN);

        assertThat(lock(boss, boss, false, "x").status()).isEqualTo(403);
        assertThat(lock(boss, master, false, "x").status()).isEqualTo(403);
        assertThat(lock(boss, peer, false, "x").status()).isEqualTo(403);
        assertThat(lock(who("l-plain", Tier.USER, "role_d"), who("l-t", Tier.USER), false, "x").status()).isEqualTo(403);
        assertThat(lock(master, peer, false, "x").status()).isEqualTo(200);
        assertThat(lock(who("l-master2", Tier.SYSTEM_ADMIN), master, false, "x").status()).isEqualTo(403);
        assertThat(reload(master).isActive()).isTrue();
    }

    @Test
    void deletingKeepsTheRowButLocksAndAnonymizesIt() throws Exception {
        Account boss = who("d-boss", Tier.ADMIN);
        Account target = who("d-target", Tier.USER, "role_b");
        target.setEmail("d-target@example.com");
        target.setName("홍길동");
        accounts.save(target);

        Res res = remove(boss, target);

        assertThat(res.status()).isEqualTo(200);
        assertThat(res.message()).isEqualTo("계정을 잠그고 개인정보를 지웠습니다.");
        assertThat(res.results().path("anonymized").asBoolean()).isTrue();
        Account row = reload(target);
        assertThat(row.getUsername()).isEqualTo("deleted-" + target.getId());
        assertThat(row.getEmail()).isEmpty();
        assertThat(row.getName()).isEmpty();
        assertThat(row.isActive()).isFalse();
        assertThat(row.getRole()).isNull();
        assertThat(row.getTier()).isEqualTo(Tier.USER);
        assertThat(row.getRemovedAt()).isNotNull();
        assertThat(encoder.matches(TestAccounts.passwordOf("d-target"), row.getPassword())).isFalse();
        assertThat(encoder.matches("", row.getPassword())).isFalse();
    }

    @Test
    void theSameAddressCanBeIssuedAgainAfterDeleting() throws Exception {
        Account boss = who("d-boss2", Tier.ADMIN);
        Account target = who(LOGIN, Tier.USER, "role_a");
        remove(boss, target);

        assertThat(create(boss, LOGIN, "role_a").status()).isEqualTo(201);
    }

    @Test
    void historyKeepsWhoDidItAndTheRemovalIsRecordedByNumber() throws Exception {
        Account boss = who("d-boss3", Tier.ADMIN);
        Account target = who("d-target3", Tier.USER, "role_b");
        lock(boss, target, false, "검토");
        lock(boss, target, true, "검토 끝");

        remove(boss, target);

        assertThat(auditsOf("계정 잠금").get(0).getActorName()).isEqualTo("d-boss3");
        AuditEntry removal = auditsOf("계정 삭제").get(0);
        assertThat(removal.getDetail()).isEqualTo("#" + target.getId() + " · 잠금 + 익명화");
        assertThat(auditsOf("계정 삭제").stream().anyMatch(e -> e.getDetail().contains("d-target3"))).isFalse();
    }

    @Test
    void aRemovedAccountAnswers409ToEveryManagementAction() throws Exception {
        Account master = who("d-master", Tier.SYSTEM_ADMIN);
        Account target = who("d-target4", Tier.USER, "role_a");
        remove(master, target);

        assertThat(remove(master, target).status()).isEqualTo(409);
        assertThat(lock(master, target, true, "x").status()).isEqualTo(409);
        assertThat(call(HttpMethod.PATCH, "/users/accounts/" + target.getId() + "/role", master, Map.of("role", "role_a")).status())
                .isEqualTo(409);
        assertThat(call(HttpMethod.POST, "/users/accounts/" + target.getId() + "/password/reset", master, null).status())
                .isEqualTo(409);
        assertThat(call(HttpMethod.PATCH, "/users/accounts/" + target.getId() + "/tier", master, Map.of("tier", "operator")).status())
                .isEqualTo(409);
    }

    @Test
    void whoMayRemove() throws Exception {
        Account boss = who("w-boss", Tier.ADMIN);
        Account top = who("w-top", Tier.SYSTEM_ADMIN);
        Account peer = who("w-peer", Tier.ADMIN);

        assertThat(remove(boss, boss).status()).isEqualTo(403);
        assertThat(remove(boss, top).status()).isEqualTo(403);
        assertThat(remove(boss, peer).status()).isEqualTo(403);
        assertThat(remove(who("w-plain", Tier.USER, "role_e"), who("w-t", Tier.USER)).status()).isEqualTo(403);
        assertThat(remove(who("w-top2", Tier.SYSTEM_ADMIN), top).status()).isEqualTo(403);
        assertThat(reload(peer).isActive()).isTrue();
        assertThat(remove(top, peer).status()).isEqualTo(200);
    }

    @Test
    void aMissingAccountIs404() throws Exception {
        assertThat(call(HttpMethod.DELETE, "/users/accounts/999999", who("w-boss2", Tier.ADMIN), null).status()).isEqualTo(404);
    }

    @Test
    void anAccountRowCannotBeDeletedThroughTheRepository() {
        Account target = who("h-target", Tier.USER);

        assertThatThrownBy(() -> {
            accounts.delete(target);
            accounts.flush();
        }).satisfies(ex -> assertThat(rootOf(ex)).isInstanceOf(IllegalStateException.class));
        assertThatThrownBy(() -> accounts.deleteAllInBatch()).isInstanceOf(UnsupportedOperationException.class);
    }

    @Test
    void theAccountServiceNeverCallsDelete() throws Exception {
        String source = Files.readString(Path.of("src/main/java/com/interxlab/frame/users/service/AccountService.java"));

        assertThat(source).doesNotContain(".delete(").doesNotContain(".deleteById(").doesNotContain("hardDelete");
    }

    private static Throwable rootOf(Throwable ex) {
        Throwable root = ex;
        while (root.getCause() != null) {
            root = root.getCause();
        }
        return root;
    }
}
