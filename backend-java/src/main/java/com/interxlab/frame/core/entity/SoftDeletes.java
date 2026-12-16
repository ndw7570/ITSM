package com.interxlab.frame.core.entity;

import java.util.function.Supplier;

import jakarta.persistence.EntityManager;

import org.hibernate.Session;
import org.springframework.data.jpa.domain.Specification;
import org.springframework.stereotype.Component;

@Component
public class SoftDeletes {

    private final EntityManager em;

    public SoftDeletes(EntityManager em) {
        this.em = em;
    }

    public <R> R inMode(DeleteMode mode, Supplier<R> work) {
        if (!mode.includesDeleted()) {
            return work.get();
        }
        Session session = em.unwrap(Session.class);
        session.disableFilter(SoftDeleteEntity.ALIVE_FILTER);
        try {
            return work.get();
        } finally {
            session.enableFilter(SoftDeleteEntity.ALIVE_FILTER);
        }
    }

    public static <T> Specification<T> rowsFor(DeleteMode mode) {
        if (mode == DeleteMode.DELETED) {
            return (root, query, cb) -> cb.isTrue(root.get(SoftDeleteEntity.DELETED));
        }
        return (root, query, cb) -> null;
    }
}
