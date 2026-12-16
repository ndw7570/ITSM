package com.interxlab.frame.core.entity;

import jakarta.persistence.Column;
import jakarta.persistence.MappedSuperclass;

import org.hibernate.annotations.Filter;
import org.hibernate.annotations.FilterDef;

@MappedSuperclass
@FilterDef(name = SoftDeleteEntity.ALIVE_FILTER, defaultCondition = "is_deleted = false", autoEnabled = true)
@Filter(name = SoftDeleteEntity.ALIVE_FILTER)
public abstract class SoftDeleteEntity {

    public static final String ALIVE_FILTER = "alive";
    public static final String DELETED = "deleted";

    @Column(name = "is_deleted", nullable = false)
    private boolean deleted;

    public boolean isDeleted() {
        return deleted;
    }

    void markDeleted() {
        this.deleted = true;
    }
}
