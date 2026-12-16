package com.interxlab.frame.users;

import static org.assertj.core.api.Assertions.assertThat;

import java.util.Map;

import org.junit.jupiter.api.Test;
import org.springframework.http.HttpMethod;

import com.interxlab.frame.users.entity.Account;
import com.interxlab.frame.users.entity.Tier;

class SystemAdminReadOnlyTest extends AccountApiSupport {

    private static final String BUSINESS = "/api/business";

    @Test
    void everyBusinessWriteIsRefusedWithAReason() throws Exception {
        Account sys = who("ro-sys", Tier.SYSTEM_ADMIN);

        Res post = call(HttpMethod.POST, BUSINESS, sys, Map.of());
        assertThat(post.status()).isEqualTo(403);
        assertThat(post.code()).isEqualTo("SYSTEM_ADMIN_READONLY");
        assertThat(post.body().path("code_no").asInt()).isEqualTo(40303);
        assertThat(post.message()).contains("권한 부여와 조회만");
        for (HttpMethod method : new HttpMethod[] {HttpMethod.PATCH, HttpMethod.PUT, HttpMethod.DELETE}) {
            assertThat(call(method, BUSINESS + "/1", sys, Map.of()).status()).as(method.name()).isEqualTo(403);
        }
    }

    @Test
    void readingIsOpen() throws Exception {
        assertThat(call(HttpMethod.GET, BUSINESS, who("ro-sys2", Tier.SYSTEM_ADMIN), null).status()).isEqualTo(200);
    }

    @Test
    void accountWorkStaysOpen() throws Exception {
        Account sys = who("ro-sys3", Tier.SYSTEM_ADMIN);
        Account target = who("ro-target", Tier.USER, "role_a");

        assertThat(call(HttpMethod.PATCH, "/users/accounts/" + target.getId() + "/role", sys, Map.of("role", "role_b")).status())
                .isEqualTo(200);
        assertThat(call(HttpMethod.PATCH, "/users/accounts/" + target.getId() + "/tier", sys, Map.of("tier", "admin")).status())
                .isEqualTo(200);
        Res password = call(HttpMethod.POST, "/users/password", sys,
                Map.of("current_password", TestAccounts.passwordOf("ro-sys3"), "new_password", "Str0ng!pass9-x"));
        assertThat(password.status()).isEqualTo(200);
    }

    @Test
    void otherTiersAndAnonymousCallersAreNotMistakenForASystemAdmin() throws Exception {
        assertThat(call(HttpMethod.POST, BUSINESS, who("ro-admin", Tier.ADMIN, "role_a"), Map.of()).status()).isEqualTo(200);
        Res anonymous = call(HttpMethod.POST, BUSINESS, null, Map.of());
        assertThat(anonymous.status()).isEqualTo(401);
    }
}
