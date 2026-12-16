package com.interxlab.frame.users;

import static org.assertj.core.api.Assertions.assertThat;

import java.util.Arrays;
import java.util.List;

import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;

import com.interxlab.frame.users.entity.Tier;
import com.interxlab.frame.users.security.CurrentUser;
import com.interxlab.frame.users.service.RoleRules;
import com.interxlab.frame.users.service.TierRules;

@SpringBootTest
class TierRulesTest {

    @Autowired
    RoleRules roles;

    static CurrentUser as(Tier tier, String role) {
        return new CurrentUser(1L, "u", "", tier, role, false);
    }

    @Test
    void thereAreExactlyFourTiersInRankOrder() {
        assertThat(Arrays.stream(Tier.values()).map(Tier::code)).containsExactly("user", "operator", "admin", "master");
        assertThat(Arrays.stream(Tier.values()).map(Tier::rank)).containsExactly(0, 1, 2, 3);
    }

    @Test
    void oneFunctionDecidesWhoManagesWhom() {
        assertThat(TierRules.canManage(Tier.ADMIN, Tier.ADMIN)).isFalse();
        assertThat(TierRules.canManage(Tier.SYSTEM_ADMIN, Tier.SYSTEM_ADMIN)).isTrue();
        assertThat(TierRules.canManage(Tier.SYSTEM_ADMIN, Tier.ADMIN)).isTrue();
        assertThat(TierRules.canManage(Tier.ADMIN, Tier.SYSTEM_ADMIN)).isFalse();
        assertThat(TierRules.canManage(Tier.ADMIN, Tier.OPERATOR)).isTrue();
        assertThat(TierRules.outranks(Tier.SYSTEM_ADMIN, Tier.SYSTEM_ADMIN)).isFalse();
    }

    @Test
    void onlyAdminsAndAboveGrantTiersAndOnlyLowerOnes() {
        assertThat(TierRules.grantableTiers(Tier.USER)).isEmpty();
        assertThat(TierRules.grantableTiers(Tier.OPERATOR)).isEmpty();
        assertThat(TierRules.grantableTiers(Tier.ADMIN)).containsExactly(Tier.USER, Tier.OPERATOR);
        assertThat(TierRules.grantableTiers(Tier.SYSTEM_ADMIN)).containsExactly(Tier.USER, Tier.OPERATOR, Tier.ADMIN);
    }

    @Test
    void aRoleWithoutATierGrantsNothingAndAnAdminGrantsEveryRole() {
        for (String role : List.of("role_a", "role_b", "role_c")) {
            assertThat(roles.grantable(as(Tier.USER, role))).as(role).isEmpty();
            assertThat(roles.grantable(as(Tier.OPERATOR, role))).as(role).isEmpty();
        }
        assertThat(roles.grantable(as(Tier.ADMIN, null))).containsExactly("role_a", "role_b", "role_c", "role_d", "role_e", "all");
    }

    @Test
    void theAllRoleGoesFirstAndOnlyToTheAdminTier() {
        assertThat(roles.assignable(Tier.ADMIN)).containsExactly("all", "role_a", "role_b", "role_c", "role_d", "role_e");
        assertThat(roles.assignable(Tier.USER)).doesNotContain("all");
        assertThat(roles.assignable(Tier.OPERATOR)).doesNotContain("all").isNotEmpty();
        assertThat(roles.assignable(Tier.SYSTEM_ADMIN)).isEmpty();
    }

    @Test
    void rolesHaveLabels() {
        assertThat(roles.label("role_a")).isEqualTo("역할 A");
        assertThat(roles.label("all")).isEqualTo("전체");
        assertThat(roles.isKnown("all")).isTrue();
        assertThat(roles.isKnown("nope")).isFalse();
        assertThat(roles.isKnown("")).isFalse();
    }
}
