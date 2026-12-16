package com.interxlab.frame.sample;

import java.util.List;
import java.util.stream.StreamSupport;

import org.junit.jupiter.api.BeforeEach;
import org.springframework.beans.factory.annotation.Autowired;

import com.fasterxml.jackson.databind.JsonNode;
import com.interxlab.frame.SqlLog;
import com.interxlab.frame.sample.entity.Category;
import com.interxlab.frame.sample.entity.Item;
import com.interxlab.frame.sample.entity.ItemNote;
import com.interxlab.frame.sample.repository.CategoryRepository;
import com.interxlab.frame.sample.repository.ItemNoteRepository;
import com.interxlab.frame.sample.repository.ItemRepository;
import com.interxlab.frame.users.AccountApiSupport;
import com.interxlab.frame.users.entity.Account;
import com.interxlab.frame.users.entity.Tier;

public abstract class SampleApiSupport extends AccountApiSupport {

    protected static final String CATEGORIES = "/api/sample/categories";
    protected static final String ITEMS = "/api/sample/items";
    protected static final String NOTES = "/api/sample/notes";

    @Autowired
    protected CategoryRepository categories;
    @Autowired
    protected ItemRepository items;
    @Autowired
    protected ItemNoteRepository notes;

    protected Account editor;
    protected Account reviewer;
    protected Account reader;
    protected Account nobody;
    protected Account admin;
    protected Category category;

    @BeforeEach
    void sampleFixtures() {
        editor = who("editor", Tier.USER, "role_a");
        reviewer = who("reviewer", Tier.USER, "role_b");
        reader = who("reader", Tier.USER, "role_c");
        nobody = who("nobody", Tier.USER);
        admin = who("admin", Tier.ADMIN);
        category = categories.save(new Category("c1", "분류 하나", 1));
    }

    protected Item makeItem(String title, Item.Status status) {
        Item item = new Item(title, category);
        item.setStatus(status);
        item.stampOwner(editor.getId());
        return items.saveAndFlush(item);
    }

    protected Item makeItem(String title) {
        return makeItem(title, Item.Status.DRAFT);
    }

    protected ItemNote makeNote(Item item, String body) {
        return notes.saveAndFlush(new ItemNote(item, body));
    }

    protected void softDelete(Object row) {
        em.remove(em.contains(row) ? row : em.merge(row));
        em.flush();
    }

    protected static List<Long> ids(JsonNode rows) {
        return StreamSupport.stream(rows.spliterator(), false).map(r -> r.path("id").asLong()).toList();
    }

    protected int statementsDuring(ThrowingRunnable work) throws Exception {
        em.flush();
        em.clear();
        SqlLog.clear();
        work.run();
        return SqlLog.seen().size();
    }

    @FunctionalInterface
    protected interface ThrowingRunnable {
        void run() throws Exception;
    }
}
