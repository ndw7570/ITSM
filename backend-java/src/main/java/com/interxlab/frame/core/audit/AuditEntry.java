package com.interxlab.frame.core.audit;

import java.time.Instant;

import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.GeneratedValue;
import jakarta.persistence.GenerationType;
import jakarta.persistence.Id;
import jakarta.persistence.PreRemove;
import jakarta.persistence.PreUpdate;
import jakarta.persistence.Table;

@Entity
@Table(name = "audit_entries")
public class AuditEntry {

    public static final String SYSTEM_ROLE = "system";
    public static final String SELF_ROLE = "self";

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @Column(name = "occurred_at", nullable = false)
    private Instant occurredAt;

    @Column(name = "actor_id")
    private Long actorId;

    @Column(name = "actor_name", nullable = false, length = 150)
    private String actorName;

    @Column(name = "actor_role", nullable = false, length = 20)
    private String actorRole;

    @Column(nullable = false, length = 100)
    private String action;

    @Column(nullable = false)
    private String detail;

    @Column(name = "target_type", nullable = false, length = 100)
    private String targetType;

    @Column(name = "target_id", nullable = false, length = 64)
    private String targetId;

    protected AuditEntry() {
    }

    public AuditEntry(Long actorId, String actorName, String actorRole, String action, String detail,
                      String targetType, String targetId) {
        this.occurredAt = Instant.now();
        this.actorId = actorId;
        this.actorName = actorName;
        this.actorRole = actorRole;
        this.action = action;
        this.detail = detail == null ? "" : detail;
        this.targetType = targetType == null ? "" : targetType;
        this.targetId = targetId == null ? "" : targetId;
    }

    @PreUpdate
    void refuseUpdate() {
        throw new AuditImmutable("감사 기록은 고칠 수 없습니다.");
    }

    @PreRemove
    void refuseRemove() {
        throw new AuditImmutable("감사 기록은 지울 수 없습니다.");
    }

    public Long getId() {
        return id;
    }

    public Instant getOccurredAt() {
        return occurredAt;
    }

    public Long getActorId() {
        return actorId;
    }

    public String getActorName() {
        return actorName;
    }

    public String getActorRole() {
        return actorRole;
    }

    public String getAction() {
        return action;
    }

    public String getDetail() {
        return detail;
    }

    public String getTargetType() {
        return targetType;
    }

    public String getTargetId() {
        return targetId;
    }
}
