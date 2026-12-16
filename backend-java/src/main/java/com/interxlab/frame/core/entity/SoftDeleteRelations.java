package com.interxlab.frame.core.entity;

import java.lang.reflect.Field;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.stream.Stream;

import org.hibernate.boot.Metadata;
import org.hibernate.mapping.Collection;
import org.hibernate.mapping.ManyToOne;
import org.hibernate.mapping.OneToMany;
import org.hibernate.mapping.OneToOne;
import org.hibernate.mapping.PersistentClass;
import org.hibernate.mapping.Property;
import org.hibernate.mapping.ToOne;
import org.hibernate.mapping.Value;

import com.interxlab.frame.core.entity.ParentRule.OnParentDelete;

public final class SoftDeleteRelations {

    public record Child(String childEntity, Class<?> childType, String property, OnParentDelete rule, boolean childIsSoft) {
    }

    public record Parent(String property, String lockSql) {
    }

    private final Map<String, List<Child>> childrenByParent = new HashMap<>();
    private final Map<String, List<Parent>> liveParentsByChild = new HashMap<>();

    public SoftDeleteRelations(Metadata metadata) {
        List<String> missing = new ArrayList<>();
        List<String> unfiltered = new ArrayList<>();
        for (PersistentClass owner : metadata.getEntityBindings()) {
            for (Property property : owner.getPropertyClosure()) {
                Value value = property.getValue();
                if (value instanceof Collection collection && collectsSoftRows(metadata, collection) && !filtersAlive(collection)) {
                    unfiltered.add(owner.getMappedClass().getSimpleName() + "." + property.getName());
                    continue;
                }
                if (!isOwningToOne(value)) {
                    continue;
                }
                PersistentClass target = metadata.getEntityBinding(((ToOne) value).getReferencedEntityName());
                if (!isSoft(target)) {
                    continue;
                }
                ParentRule rule = field(owner.getMappedClass(), property.getName()).getAnnotation(ParentRule.class);
                if (rule == null) {
                    missing.add(owner.getMappedClass().getSimpleName() + "." + property.getName());
                    continue;
                }
                boolean childIsSoft = isSoft(owner);
                childrenByParent.computeIfAbsent(target.getEntityName(), k -> new ArrayList<>())
                        .add(new Child(owner.getEntityName(), owner.getMappedClass(), property.getName(), rule.value(), childIsSoft));
                if (childIsSoft && rule.value() != OnParentDelete.NONE) {
                    liveParentsByChild.computeIfAbsent(owner.getEntityName(), k -> new ArrayList<>())
                            .add(new Parent(property.getName(), lockSql(target)));
                }
            }
        }
        if (!missing.isEmpty()) {
            throw new IllegalStateException("소프트 삭제 대상을 가리키는 연결에는 @ParentRule(CASCADE | PROTECT | NONE) 이 있어야 합니다: " + missing);
        }
        if (!unfiltered.isEmpty()) {
            throw new IllegalStateException("소프트 삭제 대상을 모으는 목록에는 @Filter(name = SoftDeleteEntity.ALIVE_FILTER) 가 있어야 지운 행이 섞이지 않습니다: " + unfiltered);
        }
    }

    public List<Child> childrenOf(String parentEntity) {
        return childrenByParent.getOrDefault(parentEntity, List.of());
    }

    public List<Parent> liveParentsOf(String childEntity) {
        return liveParentsByChild.getOrDefault(childEntity, List.of());
    }

    private static boolean collectsSoftRows(Metadata metadata, Collection collection) {
        Value element = collection.getElement();
        String target = element instanceof OneToMany oneToMany ? oneToMany.getReferencedEntityName()
                : element instanceof ToOne toOne ? toOne.getReferencedEntityName() : null;
        return target != null && isSoft(metadata.getEntityBinding(target));
    }

    private static boolean filtersAlive(Collection collection) {
        return Stream.concat(collection.getFilters().stream(), collection.getManyToManyFilters().stream())
                .anyMatch(filter -> SoftDeleteEntity.ALIVE_FILTER.equals(filter.getName()));
    }

    private static boolean isOwningToOne(Value value) {
        if (value instanceof ManyToOne) {
            return true;
        }
        return value instanceof OneToOne oneToOne && oneToOne.getColumnSpan() > 0;
    }

    private static boolean isSoft(PersistentClass type) {
        return type.getMappedClass() != null && SoftDeleteEntity.class.isAssignableFrom(type.getMappedClass());
    }

    private static String lockSql(PersistentClass parent) {
        String table = parent.getTable().getName();
        String id = parent.getIdentifier().getColumns().get(0).getName();
        return "select 1 from " + table + " where " + id + " = ? and is_deleted = false for update";
    }

    private static Field field(Class<?> type, String name) {
        for (Class<?> c = type; c != null; c = c.getSuperclass()) {
            try {
                return c.getDeclaredField(name);
            } catch (NoSuchFieldException ignored) {
                continue;
            }
        }
        throw new IllegalStateException(type.getName() + " 에서 " + name + " 칸을 찾지 못했습니다");
    }
}
