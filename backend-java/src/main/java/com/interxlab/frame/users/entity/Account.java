package com.interxlab.frame.users.entity;

import java.time.Instant;

import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.GeneratedValue;
import jakarta.persistence.GenerationType;
import jakarta.persistence.Id;
import jakarta.persistence.PreRemove;
import jakarta.persistence.Table;

@Entity
@Table(name = "accounts")
public class Account {

    public static final String REMOVED_PREFIX = "deleted-";

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @Column(nullable = false, unique = true, length = 150)
    private String username;

    @Column(nullable = false)
    private String password;

    @Column(nullable = false, length = 100)
    private String name = "";

    @Column(nullable = false, length = 254)
    private String email = "";

    @Column(name = "is_active", nullable = false)
    private boolean active = true;

    @Column(length = 20)
    private String role;

    @Column(nullable = false, length = 20)
    private Tier tier = Tier.USER;

    @Column(name = "must_change_password", nullable = false)
    private boolean mustChangePassword;

    @Column(name = "temp_password_expires_at")
    private Instant tempPasswordExpiresAt;

    @Column(name = "removed_at")
    private Instant removedAt;

    @Column(name = "token_version", nullable = false)
    private int tokenVersion;

    protected Account() {
    }

    public Account(String username, String passwordHash) {
        this.username = username;
        this.password = passwordHash;
    }

    public Long getId() {
        return id;
    }

    public String getUsername() {
        return username;
    }

    public String getPassword() {
        return password;
    }

    public String getName() {
        return name;
    }

    public String getEmail() {
        return email;
    }

    public boolean isActive() {
        return active;
    }

    public String getRole() {
        return role;
    }

    public Tier getTier() {
        return tier;
    }

    public boolean isMustChangePassword() {
        return mustChangePassword;
    }

    public Instant getTempPasswordExpiresAt() {
        return tempPasswordExpiresAt;
    }

    public Instant getRemovedAt() {
        return removedAt;
    }

    public int getTokenVersion() {
        return tokenVersion;
    }

    public boolean isRemoved() {
        return removedAt != null;
    }

    public void setRole(String role) {
        this.role = role;
    }

    public void setTier(Tier tier) {
        this.tier = tier;
    }

    public void setActive(boolean active) {
        this.active = active;
    }

    public void setName(String name) {
        this.name = name;
    }

    public void setEmail(String email) {
        this.email = email;
    }

    public void changePassword(String passwordHash) {
        this.password = passwordHash;
        this.tokenVersion++;
    }

    public void markTemporary(Instant expiresAt) {
        this.mustChangePassword = true;
        this.tempPasswordExpiresAt = expiresAt;
    }

    public void clearTemporary() {
        this.mustChangePassword = false;
        this.tempPasswordExpiresAt = null;
    }

    public boolean tempPasswordExpired(Instant now) {
        return mustChangePassword && tempPasswordExpiresAt != null && tempPasswordExpiresAt.isBefore(now);
    }

    public void lock() {
        this.active = false;
        this.tokenVersion++;
    }

    public void unlock() {
        this.active = true;
    }

    public void anonymize(String unusablePasswordHash, Instant now) {
        this.username = REMOVED_PREFIX + id;
        this.email = "";
        this.name = "";
        this.role = null;
        this.tier = Tier.USER;
        this.password = unusablePasswordHash;
        this.active = false;
        this.removedAt = now;
        this.tokenVersion++;
        clearTemporary();
    }

    @PreRemove
    void refuseRemove() {
        throw new IllegalStateException("계정 행은 지우지 않습니다. 잠금 + 익명화(AccountService.delete)를 씁니다");
    }
}
