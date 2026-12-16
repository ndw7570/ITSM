package com.interxlab.frame.users;

import static org.assertj.core.api.Assertions.assertThat;

import java.util.HashMap;
import java.util.Map;
import java.util.Set;
import java.util.stream.Collectors;
import java.util.stream.StreamSupport;

import org.junit.jupiter.api.Test;
import org.springframework.http.HttpMethod;

import com.interxlab.frame.core.audit.AuditEntry;
import com.interxlab.frame.users.entity.Account;
import com.interxlab.frame.users.entity.Tier;

class RoleChangeTest extends AccountApiSupport {

    Res patch(Account actor, Account target, String role) throws Exception {
        Map<String, Object> body = new HashMap<>();
        body.put("role", role);
        return call(HttpMethod.PATCH, "/users/accounts/" + target.getId() + "/role", actor, body);
    }

    @Test
    void aGrantEchoesTheNewRole() throws Exception {
        Account boss = who("rg-boss", Tier.ADMIN, "role_c");
        Account target = who("rg-target", Tier.USER);

        Res res = patch(boss, target, "role_a");

        assertThat(res.status()).isEqualTo(200);
        assertThat(res.results().path("role").asText()).isEqualTo("role_a");
    }

    @Test
    void anUnknownRoleIs400() throws Exception {
        Account boss = who("rg-boss2", Tier.ADMIN);

        assertThat(patch(boss, who("rg-t2", Tier.USER), "nope").status()).isEqualTo(400);
        assertThat(patch(boss, who("rg-t3", Tier.USER), "").status()).isEqualTo(400);
    }

    @Test
    void aMissingRoleKeyIs400NotARevoke() throws Exception {
        Account boss = who("rg-boss3", Tier.ADMIN);
        Account target = who("rg-t4", Tier.USER, "role_a");

        Res res = call(HttpMethod.PATCH, "/users/accounts/" + target.getId() + "/role", boss, Map.of());

        assertThat(res.status()).isEqualTo(400);
        assertThat(reload(target).getRole()).isEqualTo("role_a");
    }

    @Test
    void revokingIsAlwaysPossibleAndAudited() throws Exception {
        Account boss = who("rg-boss4", Tier.ADMIN);
        Account target = who("rg-t5", Tier.USER, "role_a");

        assertThat(patch(boss, target, null).status()).isEqualTo(200);
        assertThat(reload(target).getRole()).isNull();
        assertThat(auditsOf("역할 회수").get(0).getDetail()).isEqualTo("#" + target.getId() + " → 없음");
    }

    @Test
    void aGrantIsAuditedAgainstTheTarget() throws Exception {
        Account boss = who("rg-boss5", Tier.ADMIN);
        Account target = who("rg-t6", Tier.USER);

        patch(boss, target, "role_a");

        AuditEntry entry = auditsOf("역할 부여").get(0);
        assertThat(entry.getTargetType()).isEqualTo("Account");
        assertThat(entry.getTargetId()).isEqualTo(String.valueOf(target.getId()));
        assertThat(entry.getDetail()).isEqualTo("#" + target.getId() + " → 역할 A");
    }

    @Test
    void anAdminCannotTouchAMasterAndSaysWhy() throws Exception {
        Account master = who("rc-master", Tier.SYSTEM_ADMIN);
        Account admin = who("rc-admin", Tier.ADMIN, "role_a");

        Res res = patch(admin, master, "role_e");

        assertThat(res.status()).isEqualTo(403);
        assertThat(res.message()).contains("높거나 같은 권한");
        assertThat(reload(master).getRole()).isNull();
    }

    @Test
    void aSameTierAccountCannotHaveItsRoleChanged() throws Exception {
        Account admin = who("rc-admin2", Tier.ADMIN, "role_a");
        Account peer = who("rc-peer", Tier.ADMIN, "role_a");

        assertThat(patch(admin, peer, "role_e").status()).isEqualTo(403);
        assertThat(reload(peer).getRole()).isEqualTo("role_a");
    }

    @Test
    void anAdminMayTakeTheAllRoleButAPlainUserMayNot() throws Exception {
        Account boss = who("ar-boss", Tier.SYSTEM_ADMIN);
        Account dev = who("ar-dev", Tier.ADMIN, "role_a");
        Account person = who("ar-user", Tier.USER, "role_a");

        assertThat(patch(boss, dev, "all").status()).isEqualTo(200);
        assertThat(reload(dev).getRole()).isEqualTo("all");
        assertThat(patch(boss, person, "all").status()).isEqualTo(403);
    }

    @Test
    void aSystemAdminTakesNoRoleAtAll() throws Exception {
        Account actor = who("ar-top", Tier.SYSTEM_ADMIN);

        for (String role : new String[] {"role_a", "all"}) {
            Res res = patch(actor, who("ar-sys-" + role, Tier.SYSTEM_ADMIN), role);

            assertThat(res.status()).as(role).isEqualTo(403);
            assertThat(res.message()).as(role).contains("업무를 보는 자리가 아닙니다");
        }
    }

    @Test
    void theSeatsStillWorkEverywhere() throws Exception {
        Account boss = who("ar-boss2", Tier.SYSTEM_ADMIN);

        assertThat(patch(boss, who("ar-s1", Tier.USER, "role_a"), "role_b").status()).isEqualTo(200);
        assertThat(patch(boss, who("ar-s2", Tier.OPERATOR, "role_a"), "role_b").status()).isEqualTo(200);
        assertThat(patch(boss, who("ar-s3", Tier.ADMIN, "role_a"), "role_b").status()).isEqualTo(200);
    }

    @Test
    void changingYourOwnRoleIsAllowedAndLeavesNoAuditLine() throws Exception {
        Account alone = who("se-alone", Tier.ADMIN, "role_a");
        long before = audits.count();

        assertThat(patch(alone, alone, "role_c").status()).isEqualTo(200);
        assertThat(patch(alone, alone, "role_a").status()).isEqualTo(200);

        assertThat(reload(alone).getRole()).isEqualTo("role_a");
        em.flush();
        assertThat(audits.count()).isEqualTo(before);
    }

    @Test
    void changingSomeoneElsesRoleLeavesOneLine() throws Exception {
        Account boss = who("se-boss", Tier.ADMIN);
        Account person = who("se-target", Tier.USER, "role_a");
        long before = audits.count();

        assertThat(patch(boss, person, "role_b").status()).isEqualTo(200);

        em.flush();
        assertThat(audits.count()).isEqualTo(before + 1);
    }

    @Test
    void aPlainUserCannotEvenChangeTheirOwn() throws Exception {
        Account person = who("se-plain", Tier.USER, "role_a");

        assertThat(patch(person, person, "role_b").status()).isEqualTo(403);
    }

    @Test
    void anAdminSeesEveryAccountIncludingTheMaster() throws Exception {
        Account master = who("ls-master", Tier.SYSTEM_ADMIN);
        who("ls-admin0", Tier.ADMIN);
        Account boss = who("ls-boss", Tier.ADMIN);

        Res res = call(HttpMethod.GET, "/users/accounts", boss, null);

        Set<String> names = StreamSupport.stream(res.results().spliterator(), false)
                .map(row -> row.path("username").asText()).collect(Collectors.toSet());
        assertThat(res.status()).isEqualTo(200);
        assertThat(names).contains(master.getUsername(), "ls-admin0", "ls-boss");
        assertThat(res.results().get(0).has("temp_password")).isFalse();
        assertThat(res.results().get(0).has("password")).isFalse();
    }

    @Test
    void aPlainUserCannotListAccounts() throws Exception {
        assertThat(call(HttpMethod.GET, "/users/accounts", who("ls-plain", Tier.OPERATOR, "role_a"), null).status())
                .isEqualTo(403);
    }
}
