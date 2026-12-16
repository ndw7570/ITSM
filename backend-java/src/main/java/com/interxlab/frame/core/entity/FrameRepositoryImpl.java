package com.interxlab.frame.core.entity;

import java.util.Optional;

import jakarta.persistence.EntityManager;

import org.hibernate.Session;
import org.hibernate.engine.spi.SessionFactoryImplementor;
import org.hibernate.persister.entity.AbstractEntityPersister;
import org.springframework.data.jpa.repository.support.JpaEntityInformation;
import org.springframework.data.jpa.repository.support.SimpleJpaRepository;
import org.springframework.transaction.annotation.Transactional;

public class FrameRepositoryImpl<T, ID> extends SimpleJpaRepository<T, ID> implements FrameRepository<T, ID> {

    private static final String NO_BULK_DELETE = "대량 삭제는 쓰지 않습니다. 하나씩 지우거나(소프트 삭제) hardDelete 를 씁니다";

    private final EntityManager em;
    private final JpaEntityInformation<T, ?> info;
    private final boolean soft;

    public FrameRepositoryImpl(JpaEntityInformation<T, ?> info, EntityManager em) {
        super(info, em);
        this.em = em;
        this.info = info;
        this.soft = SoftDeleteEntity.class.isAssignableFrom(info.getJavaType());
    }

    private boolean hidesDeleted() {
        return em.unwrap(Session.class).getEnabledFilter(SoftDeleteEntity.ALIVE_FILTER) != null;
    }

    @Override
    public Optional<T> findById(ID id) {
        Optional<T> found = super.findById(id);
        if (soft && hidesDeleted()) {
            return found.filter(row -> !((SoftDeleteEntity) row).isDeleted());
        }
        return found;
    }

    @Override
    public boolean existsById(ID id) {
        return findById(id).isPresent();
    }

    @Override
    @Transactional
    public Optional<T> lockById(ID id) {
        AbstractEntityPersister persister = (AbstractEntityPersister) em.getEntityManagerFactory()
                .unwrap(SessionFactoryImplementor.class).getMappingMetamodel().getEntityDescriptor(info.getJavaType());
        String sql = "select 1 from " + persister.getTableName() + " where " + persister.getIdentifierColumnNames()[0] + " = ?"
                + (soft ? " and is_deleted = false" : "") + " for update";
        if (em.createNativeQuery(sql).setParameter(1, id).getResultList().isEmpty()) {
            return Optional.empty();
        }
        T row = em.find(info.getJavaType(), id);
        em.refresh(row);
        return Optional.of(row);
    }

    @Override
    @Transactional
    public void hardDelete(T entity) {
        em.createQuery("delete from " + info.getEntityName() + " e where e." + info.getIdAttribute().getName() + " = :id")
                .setParameter("id", info.getId(entity))
                .executeUpdate();
        em.detach(entity);
    }

    @Override
    @Transactional
    public void deleteAllInBatch(Iterable<T> entities) {
        if (!soft) {
            throw new UnsupportedOperationException(NO_BULK_DELETE);
        }
        entities.forEach(this::delete);
    }

    @Override
    @Transactional
    public void deleteAllByIdInBatch(Iterable<ID> ids) {
        if (!soft) {
            throw new UnsupportedOperationException(NO_BULK_DELETE);
        }
        ids.forEach(this::deleteById);
    }

    @Override
    @Transactional
    public void deleteAllInBatch() {
        if (!soft) {
            throw new UnsupportedOperationException(NO_BULK_DELETE);
        }
        findAll().forEach(this::delete);
    }
}
