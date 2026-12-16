package com.interxlab.frame.core.fixture;

import jakarta.persistence.Entity;
import jakarta.persistence.FetchType;
import jakarta.persistence.GeneratedValue;
import jakarta.persistence.GenerationType;
import jakarta.persistence.Id;
import jakarta.persistence.JoinColumn;
import jakarta.persistence.OneToOne;
import jakarta.persistence.Table;

import com.interxlab.frame.core.entity.Label;
import com.interxlab.frame.core.entity.ParentRule;
import com.interxlab.frame.core.entity.ParentRule.OnParentDelete;
import com.interxlab.frame.core.entity.SoftDeleteEntity;

@Entity
@Table(name = "fixture_memos")
@Label("부서 메모")
public class Memo extends SoftDeleteEntity {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @OneToOne(fetch = FetchType.LAZY, optional = false)
    @JoinColumn(name = "dept_code", referencedColumnName = "code", nullable = false, unique = true)
    @ParentRule(OnParentDelete.CASCADE)
    private Dept dept;

    protected Memo() {
    }

    public Memo(Dept dept) {
        this.dept = dept;
    }

    public Long getId() {
        return id;
    }
}
