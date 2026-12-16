package com.interxlab.frame.core.web;

import java.util.HashMap;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Objects;
import java.util.Optional;

import jakarta.persistence.EntityGraph;
import jakarta.persistence.EntityManager;
import jakarta.persistence.Subgraph;
import jakarta.persistence.Tuple;
import jakarta.persistence.TypedQuery;
import jakarta.persistence.criteria.CriteriaBuilder;
import jakarta.persistence.criteria.CriteriaQuery;
import jakarta.persistence.criteria.Predicate;
import jakarta.persistence.criteria.Root;
import jakarta.persistence.metamodel.SingularAttribute;

import org.springframework.data.domain.Sort;
import org.springframework.data.jpa.domain.Specification;
import org.springframework.data.jpa.repository.query.QueryUtils;
import org.springframework.stereotype.Component;

import com.interxlab.frame.core.text.Names;

@Component
public class CrudQueries {

    private static final String FETCH_GRAPH = "jakarta.persistence.fetchgraph";

    private final EntityManager em;

    public CrudQueries(EntityManager em) {
        this.em = em;
    }

    public <E> long count(Class<E> type, Specification<E> spec) {
        CriteriaBuilder cb = em.getCriteriaBuilder();
        CriteriaQuery<Long> query = cb.createQuery(Long.class);
        Root<E> root = query.from(type);
        where(query, spec.toPredicate(root, query, cb));
        query.select(cb.count(root));
        return em.createQuery(query).getSingleResult();
    }

    public <E> List<E> rows(Class<E> type, Specification<E> spec, Sort sort, int offset, int limit, List<String> graph) {
        CriteriaBuilder cb = em.getCriteriaBuilder();
        CriteriaQuery<Object> idQuery = cb.createQuery();
        Root<E> idRoot = idQuery.from(type);
        where(idQuery, spec.toPredicate(idRoot, idQuery, cb));
        idQuery.select(idRoot.get(idName(type))).orderBy(QueryUtils.toOrders(sort, idRoot, cb));
        List<Object> ids = em.createQuery(idQuery).setFirstResult(offset).setMaxResults(limit).getResultList();
        if (ids.isEmpty()) {
            return List.of();
        }
        CriteriaQuery<E> rowQuery = cb.createQuery(type);
        Root<E> rowRoot = rowQuery.from(type);
        rowQuery.select(rowRoot).where(rowRoot.get(idName(type)).in(ids));
        Map<Object, E> byId = new HashMap<>();
        for (E row : withGraph(em.createQuery(rowQuery), type, graph).getResultList()) {
            byId.put(em.getEntityManagerFactory().getPersistenceUnitUtil().getIdentifier(row), row);
        }
        return ids.stream().map(byId::get).filter(Objects::nonNull).toList();
    }

    public <E> Optional<E> one(Class<E> type, Specification<E> spec, Object id, List<String> graph) {
        CriteriaBuilder cb = em.getCriteriaBuilder();
        CriteriaQuery<E> query = cb.createQuery(type);
        Root<E> root = query.from(type);
        Predicate byId = cb.equal(root.get(idName(type)), id);
        Predicate declared = spec.toPredicate(root, query, cb);
        query.select(root).where(declared == null ? byId : cb.and(byId, declared));
        return withGraph(em.createQuery(query), type, graph).getResultList().stream().findFirst();
    }

    public <E> List<Map<String, Object>> options(Class<E> type, Specification<E> spec, Sort sort, List<String> fields, int limit) {
        CriteriaBuilder cb = em.getCriteriaBuilder();
        CriteriaQuery<Tuple> query = cb.createTupleQuery();
        Root<E> root = query.from(type);
        where(query, spec.toPredicate(root, query, cb));
        query.multiselect(fields.stream().<jakarta.persistence.criteria.Selection<?>>map(f -> root.get(f).alias(f)).toList())
                .orderBy(QueryUtils.toOrders(sort, root, cb));
        return em.createQuery(query).setMaxResults(limit).getResultList().stream().map(tuple -> {
            Map<String, Object> row = new LinkedHashMap<>();
            fields.forEach(f -> row.put(Names.snake(f), tuple.get(f)));
            return row;
        }).toList();
    }

    private static void where(CriteriaQuery<?> query, Predicate predicate) {
        if (predicate != null) {
            query.where(predicate);
        }
    }

    private String idName(Class<?> type) {
        return em.getMetamodel().entity(type).getSingularAttributes().stream()
                .filter(SingularAttribute::isId).findFirst()
                .orElseThrow(() -> new IllegalStateException(type.getName() + " 에 식별자가 없습니다"))
                .getName();
    }

    private <E> TypedQuery<E> withGraph(TypedQuery<E> query, Class<E> type, List<String> paths) {
        if (paths.isEmpty()) {
            return query;
        }
        EntityGraph<E> graph = em.createEntityGraph(type);
        for (String path : paths) {
            String[] parts = path.split("\\.");
            if (parts.length == 1) {
                graph.addAttributeNodes(parts[0]);
                continue;
            }
            Subgraph<Object> sub = graph.addSubgraph(parts[0]);
            for (int i = 1; i < parts.length - 1; i++) {
                sub = sub.addSubgraph(parts[i]);
            }
            sub.addAttributeNodes(parts[parts.length - 1]);
        }
        return query.setHint(FETCH_GRAPH, graph);
    }
}
