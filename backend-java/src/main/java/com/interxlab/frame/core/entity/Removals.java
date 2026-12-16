package com.interxlab.frame.core.entity;

import jakarta.persistence.EntityManager;

import org.hibernate.Hibernate;
import org.springframework.stereotype.Component;
import org.springframework.transaction.annotation.Transactional;

import com.interxlab.frame.core.audit.Audit;
import com.interxlab.frame.users.security.CurrentUser;

@Component
public class Removals {

    private final EntityManager em;
    private final Audit audit;

    public Removals(EntityManager em, Audit audit) {
        this.em = em;
        this.audit = audit;
    }

    @Transactional
    public void remove(Object entity, CurrentUser actor) {
        em.remove(entity);
        em.flush();
        audit.record(actor, Labels.of(Hibernate.getClass(entity)) + " 삭제", String.valueOf(entity), entity);
    }
}
