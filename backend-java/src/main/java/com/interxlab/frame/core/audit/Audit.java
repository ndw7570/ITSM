package com.interxlab.frame.core.audit;

import jakarta.persistence.EntityManager;

import org.hibernate.Hibernate;
import org.springframework.stereotype.Component;
import org.springframework.transaction.annotation.Propagation;
import org.springframework.transaction.annotation.Transactional;

import com.interxlab.frame.users.security.CurrentUser;

@Component
public class Audit {

    private final AuditRepository entries;
    private final EntityManager em;

    public Audit(AuditRepository entries, EntityManager em) {
        this.entries = entries;
        this.em = em;
    }

    @Transactional(propagation = Propagation.MANDATORY)
    public AuditEntry record(CurrentUser actor, String action, String detail, Object target, String defaultRole) {
        String targetType = "";
        String targetId = "";
        if (target != null) {
            targetType = em.getMetamodel().entity(Hibernate.getClass(target)).getName();
            targetId = String.valueOf(em.getEntityManagerFactory().getPersistenceUnitUtil().getIdentifier(target));
        }
        return entries.save(new AuditEntry(actor.id(), actorName(actor), actorRole(actor, defaultRole), action, detail,
                targetType, targetId));
    }

    @Transactional(propagation = Propagation.MANDATORY)
    public AuditEntry record(CurrentUser actor, String action, String detail, Object target) {
        return record(actor, action, detail, target, null);
    }

    static String actorName(CurrentUser actor) {
        return actor.name() != null && !actor.name().isBlank() ? actor.name() : actor.username();
    }

    static String actorRole(CurrentUser actor, String defaultRole) {
        if (actor.isSystemAdmin()) {
            return AuditEntry.SYSTEM_ROLE;
        }
        if (actor.hasFullPower() && (actor.role() == null || CurrentUser.ROLE_ALL.equals(actor.role()))) {
            return AuditEntry.SYSTEM_ROLE;
        }
        if (actor.role() != null) {
            return actor.role();
        }
        if (defaultRole != null) {
            return defaultRole;
        }
        throw new IllegalStateException("역할이 없는 계정의 행위는 기록할 수 없습니다");
    }
}
