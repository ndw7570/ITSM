package com.interxlab.frame.core.fixture;

import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.GeneratedValue;
import jakarta.persistence.GenerationType;
import jakarta.persistence.Id;
import jakarta.persistence.Table;

import com.interxlab.frame.core.entity.Label;
import com.interxlab.frame.core.entity.SoftDeleteEntity;
import java.io.Serializable;

@Entity
@Table(name = "fixture_depts")
@Label("부서")
public class Dept extends SoftDeleteEntity implements Serializable {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @Column(nullable = false, unique = true, length = 20)
    private String code;

    protected Dept() {
    }

    public Dept(String code) {
        this.code = code;
    }

    public Long getId() {
        return id;
    }

    public String getCode() {
        return code;
    }
}
