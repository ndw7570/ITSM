package com.interxlab.frame.sample.web;

import org.springframework.data.jpa.domain.Specification;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

import com.interxlab.frame.core.security.AllowedRoles;
import com.interxlab.frame.sample.entity.Category;
import com.interxlab.frame.sample.repository.CategoryRepository;

@RestController
@RequestMapping("/api/sample/keep-categories")
@AllowedRoles(SampleRoles.EDITOR)
public class KeepCategoryController extends CategoryController {

    public KeepCategoryController(CategoryRepository categories) {
        super(categories);
    }

    @Override
    protected Specification<Category> declaredRows() {
        return (root, query, cb) -> cb.equal(root.get("name"), "keep");
    }
}
