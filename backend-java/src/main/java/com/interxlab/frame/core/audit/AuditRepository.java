package com.interxlab.frame.core.audit;

import java.util.List;
import java.util.Optional;

import org.springframework.data.domain.Sort;
import org.springframework.data.repository.Repository;

public interface AuditRepository extends Repository<AuditEntry, Long> {

    AuditEntry save(AuditEntry entry);

    Optional<AuditEntry> findById(Long id);

    List<AuditEntry> findAll(Sort sort);

    List<AuditEntry> findByTargetTypeAndTargetId(String targetType, String targetId);

    long count();
}
