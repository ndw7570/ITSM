package com.interxlab.frame.sample.entity;

import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.FetchType;
import jakarta.persistence.GeneratedValue;
import jakarta.persistence.GenerationType;
import jakarta.persistence.Id;
import jakarta.persistence.JoinColumn;
import jakarta.persistence.ManyToOne;
import jakarta.persistence.Table;

import com.interxlab.frame.core.entity.Label;
import com.interxlab.frame.core.entity.ParentRule;
import com.interxlab.frame.core.entity.ParentRule.OnParentDelete;
import com.interxlab.frame.core.entity.SoftDeleteEntity;

@Entity
@Table(name = "sample_item_notes")
@Label("메모")
public class ItemNote extends SoftDeleteEntity {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @ManyToOne(fetch = FetchType.LAZY, optional = false)
    @JoinColumn(name = "item_id", nullable = false)
    @ParentRule(OnParentDelete.CASCADE)
    private Item item;

    @Column(nullable = false)
    private String body;

    @Column(name = "created_by")
    private Long createdBy;

    protected ItemNote() {
    }

    public ItemNote(Item item, String body) {
        this.item = item;
        this.body = body;
    }

    public ItemNote(Item item, String body, Long createdBy) {
        this(item, body);
        this.createdBy = createdBy;
    }

    public Long getCreatedBy() {
        return createdBy;
    }

    public void change(Item item, String body) {
        this.item = item;
        this.body = body;
    }

    public Long getId() {
        return id;
    }

    public Item getItem() {
        return item;
    }

    public String getBody() {
        return body;
    }
}
