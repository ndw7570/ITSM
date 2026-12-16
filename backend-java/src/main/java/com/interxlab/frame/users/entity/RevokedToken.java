package com.interxlab.frame.users.entity;

import java.time.Instant;

import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.Id;
import jakarta.persistence.Table;
import jakarta.persistence.Transient;

import org.springframework.data.domain.Persistable;

@Entity
@Table(name = "revoked_tokens")
public class RevokedToken implements Persistable<String> {

    @Id
    @Column(length = 64)
    private String jti;

    @Column(name = "account_id", nullable = false)
    private long accountId;

    @Column(name = "expires_at", nullable = false)
    private Instant expiresAt;

    @Column(name = "revoked_at", nullable = false)
    private Instant revokedAt;

    @Transient
    private boolean fresh;

    protected RevokedToken() {
    }

    public RevokedToken(String jti, long accountId, Instant expiresAt) {
        this.jti = jti;
        this.accountId = accountId;
        this.expiresAt = expiresAt;
        this.revokedAt = Instant.now();
        this.fresh = true;
    }

    @Override
    public String getId() {
        return jti;
    }

    @Override
    public boolean isNew() {
        return fresh;
    }

    public long getAccountId() {
        return accountId;
    }

    public Instant getExpiresAt() {
        return expiresAt;
    }
}
