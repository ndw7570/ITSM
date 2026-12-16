package com.interxlab.frame.core.fixture;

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
import com.interxlab.frame.sample.entity.ItemNote;

@Entity
@Table(name = "fixture_note_pins")
@Label("고정 표시")
public class NotePin extends SoftDeleteEntity {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @ManyToOne(fetch = FetchType.LAZY, optional = false)
    @JoinColumn(name = "note_id", nullable = false)
    @ParentRule(OnParentDelete.PROTECT)
    private ItemNote note;

    protected NotePin() {
    }

    public NotePin(ItemNote note) {
        this.note = note;
    }

    public Long getId() {
        return id;
    }
}
