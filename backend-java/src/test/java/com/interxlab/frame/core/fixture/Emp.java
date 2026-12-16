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

@Entity
@Table(name = "fixture_emps")
@Label("직원")
public class Emp extends SoftDeleteEntity {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @ManyToOne(fetch = FetchType.LAZY, optional = false)
    @JoinColumn(name = "dept_code", referencedColumnName = "code", nullable = false)
    @ParentRule(OnParentDelete.PROTECT)
    private Dept dept;

    protected Emp() {
    }

    public Emp(Dept dept) {
        this.dept = dept;
    }

    public Long getId() {
        return id;
    }
}
