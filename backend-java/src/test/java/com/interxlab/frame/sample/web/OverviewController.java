package com.interxlab.frame.sample.web;

import java.util.Map;

import jakarta.persistence.EntityManager;

import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RestController;

import com.interxlab.frame.core.security.AllowedRoles;

@RestController
public class OverviewController {

    private final EntityManager em;

    public OverviewController(EntityManager em) {
        this.em = em;
    }

    @AllowedRoles(AllowedRoles.ANY_ROLE)
    @GetMapping("/api/sample/overview")
    public Map<String, Object> overview() {
        return Map.of(
                "categories", em.createQuery("select count(c) from Category c", Long.class).getSingleResult(),
                "items", em.createQuery("select count(i) from Item i", Long.class).getSingleResult(),
                "waiting", em.createQuery("select count(i) from Item i where i.status = 'submitted'", Long.class).getSingleResult());
    }
}
