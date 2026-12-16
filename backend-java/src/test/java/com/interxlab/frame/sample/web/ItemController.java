package com.interxlab.frame.sample.web;

import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Set;

import jakarta.persistence.EntityManager;

import org.springframework.data.domain.Sort;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

import com.fasterxml.jackson.databind.JsonNode;
import com.interxlab.frame.core.entity.DeleteMode;
import com.interxlab.frame.core.entity.FrameRepository;
import com.interxlab.frame.core.error.CoreCodes;
import com.interxlab.frame.core.error.FrameException;
import com.interxlab.frame.core.security.ActionRoles;
import com.interxlab.frame.core.security.AllowedRoles;
import com.interxlab.frame.core.web.CrudController;
import com.interxlab.frame.core.web.FilterField;
import com.interxlab.frame.sample.dto.SampleViews.ItemDetailView;
import com.interxlab.frame.sample.dto.SampleViews.ItemListView;
import com.interxlab.frame.sample.dto.SampleViews.ItemWrite;
import com.interxlab.frame.sample.dto.SampleViews.RejectBody;
import com.interxlab.frame.sample.entity.Item;
import com.interxlab.frame.sample.entity.Item.Status;
import com.interxlab.frame.sample.repository.CategoryRepository;
import com.interxlab.frame.sample.repository.ItemRepository;
import com.interxlab.frame.sample.service.ItemFlow;
import com.interxlab.frame.users.security.CurrentUser;

import jakarta.validation.Valid;

@RestController
@RequestMapping("/api/sample/items")
@ActionRoles(actions = {"list", "retrieve", "summary"}, roles = AllowedRoles.ANY_ROLE)
@ActionRoles(actions = {"approve", "reject"}, roles = SampleRoles.REVIEWER)
@AllowedRoles(SampleRoles.EDITOR)
public class ItemController extends CrudController<Item, ItemWrite> {

    private static final Set<Status> EDITABLE = Set.of(Status.DRAFT, Status.REJECTED);

    private final ItemRepository items;
    private final CategoryRepository categories;
    private final ItemFlow flow;
    private final EntityManager em;

    public ItemController(ItemRepository items, CategoryRepository categories, ItemFlow flow, EntityManager em) {
        this.items = items;
        this.categories = categories;
        this.flow = flow;
        this.em = em;
    }

    @Override
    protected Class<Item> entityType() {
        return Item.class;
    }

    @Override
    protected FrameRepository<Item, Long> repository() {
        return items;
    }

    @Override
    protected Object listView(Item row) {
        return ItemListView.of(row);
    }

    @Override
    protected Object detailView(Item row) {
        return ItemDetailView.of(row);
    }

    @Override
    protected Class<ItemWrite> writeType() {
        return ItemWrite.class;
    }

    @Override
    protected ItemWrite writeView(Item row) {
        return ItemWrite.of(row);
    }

    @Override
    protected Item create(ItemWrite body, CurrentUser actor) {
        Item item = new Item(body.title(), reference(categories, body.category(), "category"));
        item.setBody(body.body() == null ? "" : body.body());
        item.stampOwner(actor.id());
        return item;
    }

    @Override
    protected void update(Item row, ItemWrite body, CurrentUser actor) {
        if (!EDITABLE.contains(row.getStatus())) {
            throw new FrameException(CoreCodes.VALIDATION_FAILED, "제출된 항목은 고칠 수 없습니다.");
        }
        row.setTitle(body.title());
        row.setBody(body.body() == null ? "" : body.body());
        row.setCategory(reference(categories, body.category(), "category"));
    }

    @Override
    protected Map<String, FilterField> filterFields() {
        return Map.of(
                "title", FilterField.contains("title"),
                "status", FilterField.in("status"),
                "category", FilterField.equalsTo("category.id"),
                "owner", FilterField.equalsTo("ownerId"),
                "unapproved", FilterField.isNull("approvedBy"));
    }

    @Override
    protected Sort defaultOrdering() {
        return Sort.by(Sort.Direction.DESC, "id");
    }

    @Override
    protected List<String> selectList() {
        return List.of("category");
    }

    @Override
    protected List<String> selectDetail() {
        return List.of("category", "notes");
    }

    @Override
    protected List<String> optionFields() {
        return List.of("id", "title");
    }

    @PostMapping("/{id}/submit")
    public JsonNode submit(@PathVariable long id) {
        Item item = flow.submit(lockForWrite(id), CurrentUser.require());
        return render(item, ItemDetailView.of(item), DeleteMode.ALIVE);
    }

    @PostMapping("/{id}/approve")
    public JsonNode approve(@PathVariable long id) {
        Item item = flow.approve(lockForWrite(id), CurrentUser.require());
        return render(item, ItemDetailView.of(item), DeleteMode.ALIVE);
    }

    @PostMapping("/{id}/reject")
    public JsonNode reject(@PathVariable long id, @Valid @RequestBody RejectBody body) {
        Item item = flow.reject(lockForWrite(id), CurrentUser.require(), body.reason());
        return render(item, ItemDetailView.of(item), DeleteMode.ALIVE);
    }

    @GetMapping("/summary")
    public List<Map<String, Object>> summary() {
        List<Object[]> rows = em.createQuery("select i.status, count(i) from Item i group by i.status order by i.status", Object[].class)
                .getResultList();
        return rows.stream().map(row -> {
            Map<String, Object> out = new LinkedHashMap<>();
            out.put("status", row[0]);
            out.put("count", row[1]);
            return out;
        }).toList();
    }
}
