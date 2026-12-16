package com.interxlab.frame.core.security;

import static org.assertj.core.api.Assertions.assertThat;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.header;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.servlet.AutoConfigureMockMvc;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.http.HttpHeaders;
import org.springframework.test.web.servlet.MockMvc;
import org.springframework.transaction.annotation.Transactional;

import com.interxlab.frame.users.TestAccounts;
import com.interxlab.frame.users.entity.Account;
import com.interxlab.frame.users.entity.Tier;
import com.interxlab.frame.users.repository.AccountRepository;
import com.interxlab.frame.users.service.TokenService;

@SpringBootTest
@AutoConfigureMockMvc
@Transactional
class ClosedByDefaultTest {

    @Autowired
    MockMvc mvc;
    @Autowired
    TestAccounts accounts;
    @Autowired
    TokenService tokens;
    @Autowired
    AccountRepository repository;

    private int statusOf(String path, String bearer) throws Exception {
        return mvc.perform(get(path).header(HttpHeaders.AUTHORIZATION, bearer)).andReturn().getResponse().getStatus();
    }

    @Test
    void anEndpointWithoutATableLetsNobodyIn() throws Exception {
        mvc.perform(get("/guard/undeclared").header(HttpHeaders.AUTHORIZATION, accounts.bearerFor("m1", Tier.SYSTEM_ADMIN, null)))
                .andExpect(status().isForbidden())
                .andExpect(jsonPath("$.code").value("PERMISSION_DENIED"));
    }

    @Test
    void anEmptyTableStopsAdminsToo() throws Exception {
        assertThat(statusOf("/guard/no-one", accounts.bearerFor("a1", Tier.ADMIN, null))).isEqualTo(403);
        assertThat(statusOf("/guard/no-one", accounts.bearerFor("m2", Tier.SYSTEM_ADMIN, null))).isEqualTo(403);
    }

    @Test
    void aListedRolePasses() throws Exception {
        assertThat(statusOf("/guard/role-a", accounts.bearerFor("u1", Tier.USER, "role_a"))).isEqualTo(200);
    }

    @Test
    void anotherRoleIsRefused() throws Exception {
        assertThat(statusOf("/guard/role-a", accounts.bearerFor("u2", Tier.USER, "role_b"))).isEqualTo(403);
        assertThat(statusOf("/guard/role-a", accounts.bearerFor("u3", Tier.OPERATOR, null))).isEqualTo(403);
    }

    @Test
    void adminsPassAnyNonEmptyTable() throws Exception {
        assertThat(statusOf("/guard/role-a", accounts.bearerFor("a2", Tier.ADMIN, null))).isEqualTo(200);
    }

    @Test
    void aMethodTableOverridesTheClassTable() throws Exception {
        String roleB = accounts.bearerFor("u4", Tier.USER, "role_b");
        assertThat(statusOf("/guard-class/inherited", roleB)).isEqualTo(200);
        assertThat(statusOf("/guard-class/overridden", roleB)).isEqualTo(403);
    }

    @Test
    void anonymousCallersMustLogIn() throws Exception {
        mvc.perform(get("/guard/role-a"))
                .andExpect(status().isUnauthorized())
                .andExpect(jsonPath("$.code").value("AUTH_REQUIRED"))
                .andExpect(header().exists("X-Request-ID"));
    }

    @Test
    void aBrokenTokenIsInvalid() throws Exception {
        mvc.perform(get("/guard/role-a").header(HttpHeaders.AUTHORIZATION, "Bearer not.a.token"))
                .andExpect(status().isUnauthorized())
                .andExpect(jsonPath("$.code").value("TOKEN_INVALID"));
    }

    @Test
    void aRefreshTokenCannotBeUsedForAccess() throws Exception {
        Account account = accounts.create("u5", Tier.USER, "role_a");
        mvc.perform(get("/guard/role-a").header(HttpHeaders.AUTHORIZATION, "Bearer " + tokens.issue(account).refresh()))
                .andExpect(status().isUnauthorized())
                .andExpect(jsonPath("$.code").value("TOKEN_INVALID"));
    }

    @Test
    void aLockedAccountLosesItsToken() throws Exception {
        Account account = accounts.create("u6", Tier.USER, "role_a");
        String bearer = accounts.bearer(account);
        account.setActive(false);
        repository.saveAndFlush(account);

        assertThat(statusOf("/guard/role-a", bearer)).isEqualTo(401);
    }

    @Test
    void unknownRoutesStay404ForAnonymousCallers() throws Exception {
        mvc.perform(get("/nowhere")).andExpect(status().isNotFound());
    }
}
