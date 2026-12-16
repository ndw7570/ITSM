package com.interxlab.frame.users.service;

import java.util.Arrays;
import java.util.List;

import com.interxlab.frame.users.entity.Account;
import com.interxlab.frame.users.entity.Tier;
import com.interxlab.frame.users.security.CurrentUser;

public final class TierRules {

    private TierRules() {
    }

    public static boolean canManage(Tier actor, Tier target) {
        if (actor == Tier.SYSTEM_ADMIN && target == Tier.SYSTEM_ADMIN) {
            return true;
        }
        return outranks(actor, target);
    }

    public static boolean outranks(Tier actor, Tier target) {
        return target.rank() < actor.rank();
    }

    public static List<Tier> grantableTiers(Tier actor) {
        if (!actor.atLeast(Tier.ADMIN)) {
            return List.of();
        }
        return Arrays.stream(Tier.values()).filter(t -> t.rank() < actor.rank()).toList();
    }

    public static void requireNotRemoved(Account target) {
        if (target.isRemoved()) {
            throw AccountErrors.conflict("삭제된 계정입니다.");
        }
    }

    public static void requireCanManage(CurrentUser actor, Account target) {
        requireNotRemoved(target);
        if (!canManage(actor.tier(), target.getTier())) {
            throw AccountErrors.denied("자기보다 높거나 같은 권한의 계정은 바꿀 수 없습니다.");
        }
    }

    public static void requireOutranks(CurrentUser actor, Account target) {
        requireNotRemoved(target);
        if (!outranks(actor.tier(), target.getTier())) {
            throw AccountErrors.denied("자기보다 낮은 권한의 계정만 재발급할 수 있습니다.");
        }
    }
}
