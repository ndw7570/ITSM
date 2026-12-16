package com.interxlab.frame.sample.web;

import java.util.List;
import java.util.Map;

import org.springframework.data.domain.Sort;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

import com.interxlab.frame.core.entity.FrameRepository;
import com.interxlab.frame.core.security.ActionRoles;
import com.interxlab.frame.core.security.AllowedRoles;
import com.interxlab.frame.core.web.CrudController;
import com.interxlab.frame.core.web.FilterField;
import com.interxlab.frame.sample.dto.SampleViews.CategoryView;
import com.interxlab.frame.sample.dto.SampleViews.CategoryWrite;
import com.interxlab.frame.sample.entity.Category;
import com.interxlab.frame.sample.repository.CategoryRepository;
import com.interxlab.frame.users.security.CurrentUser;

@RestController
@RequestMapping("/api/sample/categories")
@ActionRoles(actions = {"list", "retrieve"}, roles = AllowedRoles.ANY_ROLE)
@AllowedRoles(SampleRoles.EDITOR)
public class CategoryController extends CrudController<Category, CategoryWrite> {

    private final CategoryRepository categories;

    public CategoryController(CategoryRepository categories) {
        this.categories = categories;
    }

    @Override
    protected Class<Category> entityType() {
        return Category.class;
    }

    @Override
    protected FrameRepository<Category, Long> repository() {
        return categories;
    }

    @Override
    protected Object listView(Category row) {
        return CategoryView.of(row);
    }

    @Override
    protected Class<CategoryWrite> writeType() {
        return CategoryWrite.class;
    }

    @Override
    protected CategoryWrite writeView(Category row) {
        return CategoryWrite.of(row);
    }

    @Override
    protected Category create(CategoryWrite body, CurrentUser actor) {
        return new Category(body.code(), body.name(), body.sortOrder() == null ? 0 : body.sortOrder());
    }

    @Override
    protected void update(Category row, CategoryWrite body, CurrentUser actor) {
        row.change(body.code(), body.name(), body.sortOrder() == null ? 0 : body.sortOrder());
    }

    @Override
    protected Map<String, FilterField> filterFields() {
        return Map.of("name", FilterField.contains("name"), "code", FilterField.equalsTo("code"));
    }

    @Override
    protected Sort defaultOrdering() {
        return Sort.by("sortOrder", "id");
    }

    @Override
    protected boolean unpagedByDefault() {
        return true;
    }

    @Override
    protected List<String> optionFields() {
        return List.of("id", "name");
    }
}
