package com.interxlab.frame.sample.entity;

import java.time.Instant;
import java.util.ArrayList;
import java.util.List;

import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.FetchType;
import jakarta.persistence.GeneratedValue;
import jakarta.persistence.GenerationType;
import jakarta.persistence.Id;
import jakarta.persistence.JoinColumn;
import jakarta.persistence.ManyToOne;
import jakarta.persistence.OneToMany;
import jakarta.persistence.OrderBy;
import jakarta.persistence.PrePersist;
import jakarta.persistence.PreUpdate;
import jakarta.persistence.Table;

import org.hibernate.annotations.Filter;

import com.interxlab.frame.core.entity.Label;
import com.interxlab.frame.core.entity.ParentRule;
import com.interxlab.frame.core.entity.ParentRule.OnParentDelete;
import com.interxlab.frame.core.entity.SoftDeleteEntity;

@Entity
@Table(name = "sample_items")
@Label("항목")
public class Item extends SoftDeleteEntity {

    public enum Status {
        DRAFT("draft", "작성"),
        SUBMITTED("submitted", "제출"),
        APPROVED("approved", "승인"),
        REJECTED("rejected", "반려");

        private final String code;
        private final String label;

        Status(String code, String label) {
            this.code = code;
            this.label = label;
        }

        public String code() {
            return code;
        }

        public String label() {
            return label;
        }

        public static Status ofCode(String code) {
            for (Status status : values()) {
                if (status.code.equals(code)) {
                    return status;
                }
            }
            throw new IllegalArgumentException(code);
        }
    }

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @Column(nullable = false, length = 200)
    private String title;

    @Column(nullable = false, length = 2000)
    private String body = "";

    @Column(nullable = false, length = 20)
    private String status = Status.DRAFT.code();

    @ManyToOne(fetch = FetchType.LAZY, optional = false)
    @JoinColumn(name = "category_id", nullable = false)
    @ParentRule(OnParentDelete.PROTECT)
    private Category category;

    @Column(name = "owner_id")
    private Long ownerId;

    @Column(name = "created_by")
    private Long createdBy;

    @Column(name = "approved_by")
    private Long approvedBy;

    @Column(name = "approved_at")
    private Instant approvedAt;

    @Column(name = "created_at", nullable = false)
    private Instant createdAt;

    @Column(name = "updated_at", nullable = false)
    private Instant updatedAt;

    @OneToMany(mappedBy = "item")
    @OrderBy("id")
    @Filter(name = SoftDeleteEntity.ALIVE_FILTER)
    private List<ItemNote> notes = new ArrayList<>();

    protected Item() {
    }

    public Item(String title, Category category) {
        this.title = title;
        this.category = category;
    }

    @PrePersist
    void stampCreated() {
        createdAt = Instant.now();
        updatedAt = createdAt;
    }

    @PreUpdate
    void stampUpdated() {
        updatedAt = Instant.now();
    }

    public Long getId() {
        return id;
    }

    public String getTitle() {
        return title;
    }

    public String getBody() {
        return body;
    }

    public Status getStatus() {
        return Status.ofCode(status);
    }

    public Category getCategory() {
        return category;
    }

    public Long getOwnerId() {
        return ownerId;
    }

    public Long getCreatedBy() {
        return createdBy;
    }

    public Long getApprovedBy() {
        return approvedBy;
    }

    public Instant getApprovedAt() {
        return approvedAt;
    }

    public Instant getCreatedAt() {
        return createdAt;
    }

    public Instant getUpdatedAt() {
        return updatedAt;
    }

    public List<ItemNote> getNotes() {
        return notes;
    }

    public void setTitle(String title) {
        this.title = title;
    }

    public void setBody(String body) {
        this.body = body;
    }

    public void setCategory(Category category) {
        this.category = category;
    }

    public void setStatus(Status status) {
        this.status = status.code();
    }

    public void stampOwner(Long accountId) {
        this.ownerId = accountId;
        this.createdBy = accountId;
    }

    public void approve(Long accountId, Instant at) {
        this.approvedBy = accountId;
        this.approvedAt = at;
    }

    @Override
    public String toString() {
        return title;
    }
}
