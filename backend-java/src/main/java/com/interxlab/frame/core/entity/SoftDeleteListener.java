package com.interxlab.frame.core.entity;

import java.sql.PreparedStatement;
import java.sql.ResultSet;
import java.util.ArrayList;
import java.util.Collection;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Objects;

import org.hibernate.Hibernate;
import org.hibernate.HibernateException;
import org.hibernate.event.spi.DeleteContext;
import org.hibernate.event.spi.DeleteEvent;
import org.hibernate.event.spi.DeleteEventListener;
import org.hibernate.event.spi.EventSource;
import org.hibernate.event.spi.PreInsertEvent;
import org.hibernate.event.spi.PreInsertEventListener;
import org.hibernate.event.spi.PreUpdateEvent;
import org.hibernate.event.spi.PreUpdateEventListener;
import org.hibernate.persister.entity.EntityPersister;

import com.interxlab.frame.core.entity.ParentRule.OnParentDelete;
import com.interxlab.frame.core.error.CoreCodes;
import com.interxlab.frame.core.error.FieldError;
import com.interxlab.frame.core.error.FrameException;
import com.interxlab.frame.core.text.Josa;
import com.interxlab.frame.core.text.Names;

public class SoftDeleteListener implements DeleteEventListener, PreInsertEventListener, PreUpdateEventListener {

    private final SoftDeleteRelations relations;
    private final DeleteEventListener hardDelete;

    public SoftDeleteListener(SoftDeleteRelations relations, DeleteEventListener hardDelete) {
        this.relations = relations;
        this.hardDelete = hardDelete;
    }

    @Override
    public void onDelete(DeleteEvent event) throws HibernateException {
        if (!softDelete(event)) {
            hardDelete.onDelete(event);
        }
    }

    @Override
    public void onDelete(DeleteEvent event, DeleteContext context) throws HibernateException {
        if (!softDelete(event)) {
            hardDelete.onDelete(event, context);
        }
    }

    private boolean softDelete(DeleteEvent event) {
        Object entity = Hibernate.unproxy(event.getObject());
        if (!(entity instanceof SoftDeleteEntity)) {
            return false;
        }
        EventSource session = event.getSession();
        Object managed = session.contains(entity) ? entity
                : session.find(Hibernate.getClass(entity), session.getFactory().getPersistenceUnitUtil().getIdentifier(entity));
        delete(session, List.of(managed));
        return true;
    }

    void delete(EventSource session, Collection<?> rows) {
        Map<String, List<SoftDeleteEntity>> byEntity = new LinkedHashMap<>();
        for (Object row : rows) {
            SoftDeleteEntity entity = (SoftDeleteEntity) Hibernate.unproxy(row);
            if (!entity.isDeleted()) {
                byEntity.computeIfAbsent(session.getEntityName(entity), k -> new ArrayList<>()).add(entity);
            }
        }
        byEntity.forEach((entityName, live) -> deleteGroup(session, entityName, live));
    }

    private void deleteGroup(EventSource session, String entityName, List<SoftDeleteEntity> live) {
        List<SoftDeleteRelations.Child> children = relations.childrenOf(entityName);
        for (SoftDeleteRelations.Child child : children) {
            if (child.rule() == OnParentDelete.PROTECT && liveChildCount(session, child, live) > 0) {
                String name = Labels.of(child.childType());
                throw new FrameException(CoreCodes.IN_USE, name + Josa.of(name, "이/가") + " 쓰고 있어 지울 수 없습니다.");
            }
        }
        List<Object> cascaded = new ArrayList<>();
        for (SoftDeleteRelations.Child child : children) {
            if (child.rule() == OnParentDelete.CASCADE && child.childIsSoft()) {
                cascaded.addAll(liveChildren(session, child, live));
            }
        }
        live.forEach(SoftDeleteEntity::markDeleted);
        if (!cascaded.isEmpty()) {
            delete(session, cascaded);
        }
    }

    private static String liveChildQuery(String select, SoftDeleteRelations.Child child) {
        return "select " + select + " from " + child.childEntity() + " c where c." + child.property() + " in :parents"
                + (child.childIsSoft() ? " and c." + SoftDeleteEntity.DELETED + " = false" : "");
    }

    private static long liveChildCount(EventSource session, SoftDeleteRelations.Child child, List<SoftDeleteEntity> parents) {
        return session.createSelectionQuery(liveChildQuery("count(c)", child), Long.class)
                .setParameter("parents", parents).getSingleResult();
    }

    private static List<?> liveChildren(EventSource session, SoftDeleteRelations.Child child, List<SoftDeleteEntity> parents) {
        return session.createSelectionQuery(liveChildQuery("c", child), Object.class)
                .setParameter("parents", parents).getResultList();
    }

    @Override
    public boolean onPreInsert(PreInsertEvent event) {
        requireLiveParents(event.getSession(), event.getPersister(), event.getEntity(), event.getState(), null);
        return false;
    }

    @Override
    public boolean onPreUpdate(PreUpdateEvent event) {
        requireLiveParents(event.getSession(), event.getPersister(), event.getEntity(), event.getState(), event.getOldState());
        return false;
    }

    private void requireLiveParents(EventSource session, EntityPersister persister, Object entity, Object[] state, Object[] oldState) {
        if (!(entity instanceof SoftDeleteEntity)) {
            return;
        }
        if (Boolean.TRUE.equals(state[persister.getPropertyIndex(SoftDeleteEntity.DELETED)])) {
            return;
        }
        for (SoftDeleteRelations.Parent parent : relations.liveParentsOf(persister.getEntityName())) {
            int index = persister.getPropertyIndex(parent.property());
            Object parentId = idOf(session, state[index]);
            if (parentId == null) {
                continue;
            }
            if (oldState != null && Objects.equals(parentId, idOf(session, oldState[index]))) {
                continue;
            }
            boolean alive = session.doReturningWork(connection -> {
                try (PreparedStatement statement = connection.prepareStatement(parent.lockSql())) {
                    statement.setObject(1, parentId);
                    try (ResultSet rows = statement.executeQuery()) {
                        return rows.next();
                    }
                }
            });
            if (!alive) {
                throw new FrameException(CoreCodes.VALIDATION_FAILED, null,
                        List.of(new FieldError(Names.snake(parent.property()), "deleted_parent", "삭제된 대상에는 연결할 수 없습니다.")));
            }
        }
    }

    private static Object idOf(EventSource session, Object parent) {
        return parent == null ? null : session.getFactory().getPersistenceUnitUtil().getIdentifier(parent);
    }
}
