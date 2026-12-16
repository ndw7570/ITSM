package com.interxlab.frame.users;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;

import java.util.Map;

import jakarta.persistence.LockModeType;

import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.data.jpa.repository.Lock;
import org.springframework.data.jpa.repository.Query;
import org.springframework.http.HttpMethod;

import com.interxlab.frame.core.audit.AuditEntry;
import com.interxlab.frame.core.error.CoreCodes;
import com.interxlab.frame.core.error.FrameException;
import com.interxlab.frame.users.entity.Account;
import com.interxlab.frame.users.entity.Tier;
import com.interxlab.frame.users.repository.AccountRepository;
import com.interxlab.frame.users.security.CurrentUser;
import com.interxlab.frame.users.service.AccountService;

class TierChangeTest extends AccountApiSupport {

    @Autowired
    AccountService service;

    Account master;
    Account admin;
    Account user;

    @BeforeEach
    void setUp() {
        master = who("t-master", Tier.SYSTEM_ADMIN);
        admin = who("t-admin", Tier.ADMIN);
        user = who("t-user", Tier.USER, "role_a");
    }

    Res patch(Account actor, Account target, Tier tier) throws Exception {
        return call(HttpMethod.PATCH, "/users/accounts/" + target.getId() + "/tier", actor, Map.of("tier", tier.code()));
    }

    @Test
    void aMasterSetsAnAdmin() throws Exception {
        Res res = patch(master, user, Tier.ADMIN);

        assertThat(res.status()).isEqualTo(200);
        assertThat(reload(user).getTier()).isEqualTo(Tier.ADMIN);
        assertThat(res.results().path("tier").asText()).isEqualTo("admin");
    }

    @Test
    void anAdminCannotSetAnAdmin() throws Exception {
        assertThat(patch(admin, user, Tier.ADMIN).status()).isEqualTo(403);
    }

    @Test
    void anAdminMayStillPushSomeoneDownToUser() throws Exception {
        Account other = who("t-other", Tier.USER, "role_a");

        assertThat(patch(admin, other, Tier.USER).status()).isEqualTo(409);
    }

    @Test
    void aPlainUserSetsNothing() throws Exception {
        assertThat(patch(user, admin, Tier.USER).status()).isEqualTo(403);
    }

    @Test
    void nobodySetsTheirOwn() throws Exception {
        assertThat(patch(master, master, Tier.USER).status()).isEqualTo(403);
        assertThat(patch(admin, admin, Tier.USER).status()).isEqualTo(403);
    }

    @Test
    void anUpperTierCannotBePushedDown() throws Exception {
        assertThat(patch(admin, master, Tier.USER).status()).isEqualTo(403);
        assertThat(reload(master).getTier()).isEqualTo(Tier.SYSTEM_ADMIN);
    }

    @Test
    void theLastMasterIsHeld() throws Exception {
        Account other = who("t-master2", Tier.SYSTEM_ADMIN);

        assertThat(patch(other, master, Tier.USER).status()).isEqualTo(200);
        assertThat(patch(other, other, Tier.USER).status()).isEqualTo(403);
        assertThat(accounts.findAll().stream().filter(a -> a.getTier() == Tier.SYSTEM_ADMIN).count()).isEqualTo(1);
    }

    @Test
    void aMasterDemotedInARaceCannotDemoteTheLastOne() throws Exception {
        Account other = who("t-master3", Tier.SYSTEM_ADMIN);
        CurrentUser staleOther = asSystemAdmin(other);
        assertThat(patch(master, other, Tier.USER).status()).isEqualTo(200);

        assertThatThrownBy(() -> service.assignTier(staleOther, master.getId(), "user"))
                .isInstanceOfSatisfying(FrameException.class, ex -> {
                    assertThat(ex.code()).isEqualTo(CoreCodes.STATE_CONFLICT);
                    assertThat(ex.getMessage()).contains("마지막 시스템 관리자");
                });
        assertThat(reload(master).getTier()).isEqualTo(Tier.SYSTEM_ADMIN);
    }

    @Test
    void aLockedMasterDoesNotCount() throws Exception {
        Account locked = who("t-locked-master", Tier.SYSTEM_ADMIN);
        locked.setActive(false);
        accounts.saveAndFlush(locked);

        assertThatThrownBy(() -> service.assignTier(asSystemAdmin(locked), master.getId(), "user"))
                .isInstanceOfSatisfying(FrameException.class, ex -> assertThat(ex.code()).isEqualTo(CoreCodes.STATE_CONFLICT));
    }

    private static CurrentUser asSystemAdmin(Account account) {
        return new CurrentUser(account.getId(), account.getUsername(), "", Tier.SYSTEM_ADMIN, null, false);
    }

    @Test
    void settingItToWhatItAlreadyIsIsRefused() throws Exception {
        Res res = patch(master, admin, Tier.ADMIN);

        assertThat(res.status()).isEqualTo(409);
        assertThat(res.message()).contains("이미");
    }

    @Test
    void aLockedAccountCannotBeRaised() throws Exception {
        Account locked = who("t-locked", Tier.USER);
        locked.setActive(false);
        accounts.save(locked);

        assertThat(patch(master, locked, Tier.ADMIN).status()).isEqualTo(409);
    }

    @Test
    void anUnknownTierIs400() throws Exception {
        Res res = call(HttpMethod.PATCH, "/users/accounts/" + user.getId() + "/tier", master, Map.of("tier", "boss"));

        assertThat(res.status()).isEqualTo(400);
        assertThat(res.body().path("errors").get(0).path("field").asText()).isEqualTo("tier");
    }

    @Test
    void itLandsInTheAuditTrailByNumberOnly() throws Exception {
        patch(master, user, Tier.ADMIN);

        AuditEntry entry = auditsOf("권한 변경").get(0);
        assertThat(entry.getDetail()).contains("#" + user.getId()).contains("관리자").doesNotContain("t-user");
        assertThat(entry.getTargetId()).isEqualTo(String.valueOf(user.getId()));
    }

    @Test
    void theSystemAdminCountIsTakenUnderALockWithoutJoins() throws Exception {
        var method = AccountRepository.class.getMethod("lockActiveByTier", Tier.class);

        assertThat(method.getAnnotation(Lock.class).value()).isEqualTo(LockModeType.PESSIMISTIC_WRITE);
        assertThat(method.getAnnotation(Query.class).value()).doesNotContainIgnoringCase("join");
    }
}
