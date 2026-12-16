package com.interxlab.frame.users.service;

import java.time.Instant;
import java.util.List;
import java.util.Locale;
import java.util.Map;

import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import com.interxlab.frame.core.audit.Audit;
import com.interxlab.frame.core.audit.AuditEntry;
import com.interxlab.frame.core.error.CoreCodes;
import com.interxlab.frame.core.error.FrameException;
import com.interxlab.frame.users.entity.Account;
import com.interxlab.frame.users.entity.Tier;
import com.interxlab.frame.users.repository.AccountRepository;
import com.interxlab.frame.users.security.CurrentUser;

@Service
public class AccountService {

    private final AccountRepository accounts;
    private final PasswordEncoder encoder;
    private final RoleRules roles;
    private final Audit audit;

    public AccountService(AccountRepository accounts, PasswordEncoder encoder, RoleRules roles, Audit audit) {
        this.accounts = accounts;
        this.encoder = encoder;
        this.roles = roles;
        this.audit = audit;
    }

    public record Issued(Account account, String tempPassword) {
    }

    @Transactional(readOnly = true)
    public List<Account> list(CurrentUser actor) {
        requireGrantor(actor);
        return accounts.findAllByOrderByUsernameAsc();
    }

    @Transactional
    public Issued create(CurrentUser actor, String loginId, String role) {
        requireGrantor(actor);
        requireKnownRole(AccountErrors.required(role, "role"));
        if (!roles.grantable(actor).contains(role)) {
            throw AccountErrors.denied("「" + role + "」 역할을 부여할 권한이 없습니다.");
        }
        if (!roles.assignable(Tier.USER).contains(role)) {
            throw AccountErrors.denied("「" + roles.label(role) + "」 역할은 새 계정(일반사용자)에 줄 수 없습니다.");
        }
        String username = guardLoginId(loginId);
        String temp = PasswordPolicy.makeTemporary(username);
        Account account = new Account(username, encoder.encode(temp));
        account.setEmail(username);
        account.setRole(role);
        account.markTemporary(Instant.now().plus(PasswordPolicy.TEMP_LIFETIME));
        accounts.saveAndFlush(account);
        audit.record(actor, "접속 계정 발급", "#" + account.getId() + " · 역할 " + role, account);
        return new Issued(account, temp);
    }

    @Transactional
    public Account assignRole(CurrentUser actor, long id, Map<String, Object> body) {
        requireGrantor(actor);
        if (body == null || !body.containsKey("role")) {
            throw AccountErrors.invalid("role", "required", "꼭 넣어야 합니다.");
        }
        Object raw = body.get("role");
        if (raw != null && !(raw instanceof String)) {
            throw AccountErrors.invalid("role", "invalid_choice", "고를 수 없는 역할입니다.");
        }
        String role = (String) raw;
        if (role != null) {
            requireKnownRole(role);
        }
        Account target = lock(id);
        boolean self = target.getId() == actor.id();
        if (role != null && !roles.grantable(actor).contains(role)) {
            throw AccountErrors.denied("「" + role + "」 역할을 부여할 권한이 없습니다.");
        }
        if (!self) {
            TierRules.requireCanManage(actor, target);
        }
        List<String> assignable = roles.assignable(target.getTier());
        if (role != null && !assignable.contains(role)) {
            String why = assignable.isEmpty() ? " 그 자리는 업무를 보는 자리가 아닙니다." : "";
            throw AccountErrors.denied("「" + roles.label(role) + "」 역할은 " + target.getTier().label() + " 권한에 줄 수 없습니다." + why);
        }
        target.setRole(role);
        if (!self) {
            audit.record(actor, role != null ? "역할 부여" : "역할 회수",
                    "#" + target.getId() + " → " + (role != null ? roles.label(role) : "없음"), target);
        }
        return target;
    }

    @Transactional
    public Account assignTier(CurrentUser actor, long id, String tierCode) {
        List<Tier> grantable = TierRules.grantableTiers(actor.tier());
        if (grantable.isEmpty()) {
            throw AccountErrors.denied("권한을 세울 자격이 없습니다.");
        }
        Tier tier = parseTier(tierCode);
        List<Account> systemAdmins = accounts.lockActiveByTier(Tier.SYSTEM_ADMIN);
        Account target = lock(id);
        if (target.getId() == actor.id()) {
            throw AccountErrors.denied("자기 권한은 바꿀 수 없습니다. 다른 관리자에게 요청해 주세요.");
        }
        if (!grantable.contains(tier)) {
            throw AccountErrors.denied("「" + tier.label() + "」 권한을 세울 자격이 없습니다. 자기보다 낮은 권한만 줄 수 있습니다.");
        }
        TierRules.requireCanManage(actor, target);
        if (target.getTier() == Tier.SYSTEM_ADMIN && systemAdmins.stream().noneMatch(a -> !a.getId().equals(target.getId()))) {
            throw AccountErrors.conflict("마지막 시스템 관리자 계정입니다. 먼저 다른 계정을 시스템 관리자로 세워 주세요.");
        }
        if (tier != Tier.USER && !target.isActive()) {
            throw AccountErrors.conflict("잠긴 계정입니다. 먼저 계정을 열어 주세요.");
        }
        Tier before = target.getTier();
        if (before == tier) {
            throw AccountErrors.conflict("이미 그 권한입니다.");
        }
        target.setTier(tier);
        audit.record(actor, "권한 변경", "#" + target.getId() + " · " + before.label() + " → " + tier.label(), target);
        return target;
    }

    @Transactional
    public Account setActive(CurrentUser actor, long id, Boolean active, String reason) {
        requireGrantor(actor);
        if (active == null) {
            throw AccountErrors.invalid("is_active", "required", "꼭 넣어야 합니다.");
        }
        if (reason == null) {
            throw AccountErrors.invalid("reason", "required", "꼭 넣어야 합니다.");
        }
        String why = reason.strip();
        if (why.isEmpty()) {
            throw AccountErrors.invalid("reason", "blank", "사유를 적어 주세요.");
        }
        Account target = lock(id);
        if (target.getId() == actor.id()) {
            throw AccountErrors.denied("자기 계정은 잠글 수 없습니다. 다른 관리자에게 요청해 주세요.");
        }
        TierRules.requireCanManage(actor, target);
        if (target.getTier() == Tier.SYSTEM_ADMIN) {
            throw AccountErrors.denied("시스템 관리자 계정은 잠글 수 없습니다.");
        }
        if (target.isActive() == active) {
            throw AccountErrors.conflict("이미 그 상태입니다.");
        }
        if (active) {
            target.unlock();
        } else {
            target.lock();
        }
        audit.record(actor, active ? "계정 다시 열기" : "계정 잠금", "#" + target.getId() + " · " + why, target);
        return target;
    }

    @Transactional
    public void delete(CurrentUser actor, long id) {
        requireGrantor(actor);
        Account target = lock(id);
        if (target.getId() == actor.id()) {
            throw AccountErrors.denied("자기 계정은 지울 수 없습니다. 다른 관리자에게 요청해 주세요.");
        }
        TierRules.requireCanManage(actor, target);
        if (target.getTier() == Tier.SYSTEM_ADMIN) {
            throw AccountErrors.denied("시스템 관리자 계정은 지울 수 없습니다.");
        }
        target.anonymize(PasswordPolicy.makeUnusable(), Instant.now());
        audit.record(actor, "계정 삭제", "#" + target.getId() + " · 잠금 + 익명화", target);
    }

    @Transactional
    public Issued resetPassword(CurrentUser actor, long id) {
        if (!actor.tier().atLeast(Tier.ADMIN)) {
            throw AccountErrors.denied("비밀번호를 재발급할 권한이 없습니다.");
        }
        Account target = accounts.findForUpdate(id)
                .orElseThrow(() -> new FrameException(CoreCodes.NOT_FOUND, "없는 계정입니다."));
        if (target.getId() == actor.id()) {
            throw new FrameException(CoreCodes.VALIDATION_FAILED, "자기 비밀번호는 이 길로 바꾸지 않습니다. 비밀번호 변경을 쓰세요.");
        }
        TierRules.requireOutranks(actor, target);
        String temp = PasswordPolicy.makeTemporary(target.getUsername());
        target.changePassword(encoder.encode(temp));
        target.markTemporary(Instant.now().plus(PasswordPolicy.TEMP_LIFETIME));
        audit.record(actor, "비밀번호 재발급", "#" + target.getId() + " — 임시 비밀번호 " + PasswordPolicy.TEMP_DAYS + "일",
                target, AuditEntry.SYSTEM_ROLE);
        return new Issued(target, temp);
    }

    private Account lock(long id) {
        return accounts.findForUpdate(id).orElseThrow(() -> new FrameException(CoreCodes.NOT_FOUND));
    }

    private void requireGrantor(CurrentUser actor) {
        if (roles.grantable(actor).isEmpty()) {
            throw AccountErrors.denied("역할을 부여할 권한이 없습니다.");
        }
    }

    private void requireKnownRole(String role) {
        if (!roles.isKnown(role)) {
            throw AccountErrors.invalid("role", "invalid_choice", "「" + role + "」 는 고를 수 없는 역할입니다.");
        }
    }

    private static Tier parseTier(String code) {
        AccountErrors.required(code, "tier");
        try {
            return Tier.ofCode(code);
        } catch (IllegalArgumentException unknown) {
            throw AccountErrors.invalid("tier", "invalid_choice", "「" + code + "」 는 고를 수 없는 등급입니다.");
        }
    }

    private String guardLoginId(String loginId) {
        String username = loginId == null ? "" : loginId.strip();
        if (username.isEmpty()) {
            throw AccountErrors.invalid("login_id", "required", "로그인 ID(회사 메일)를 입력해 주세요.");
        }
        if (username.length() > 150) {
            throw AccountErrors.invalid("login_id", "too_long", "로그인 ID 는 150자 이내여야 합니다.");
        }
        if (username.toLowerCase(Locale.ROOT).startsWith(Account.REMOVED_PREFIX)) {
            throw AccountErrors.invalid("login_id", "reserved", Account.REMOVED_PREFIX + " 로 시작하는 로그인 ID 는 쓸 수 없습니다.");
        }
        if (accounts.existsByUsernameIgnoreCase(username)) {
            throw AccountErrors.invalid("login_id", "duplicate", "이미 있는 로그인 ID 입니다.");
        }
        return username;
    }
}
