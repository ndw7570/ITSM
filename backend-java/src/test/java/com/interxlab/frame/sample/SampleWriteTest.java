package com.interxlab.frame.sample;

import static org.assertj.core.api.Assertions.assertThat;

import java.util.HashMap;
import java.util.Map;

import org.junit.jupiter.api.Test;
import org.springframework.http.HttpMethod;

import com.interxlab.frame.SqlLog;
import com.interxlab.frame.core.audit.AuditEntry;
import com.interxlab.frame.sample.entity.Category;
import com.interxlab.frame.sample.entity.Item;
import com.interxlab.frame.sample.entity.ItemNote;

class SampleWriteTest extends SampleApiSupport {

    Res createItem(Object body) throws Exception {
        return call(HttpMethod.POST, ITEMS, editor, body);
    }

    Item reloadItem(Item item) {
        em.flush();
        em.clear();
        return items.findById(item.getId()).orElseThrow();
    }

    @Test
    void createStampsOwnerAndCreatorAndStartsAsDraft() throws Exception {
        Res res = createItem(Map.of("title", "새 항목", "category", category.getId()));

        assertThat(res.status()).isEqualTo(201);
        Item made = items.findById(res.results().path("id").asLong()).orElseThrow();
        assertThat(made.getOwnerId()).isEqualTo(editor.getId());
        assertThat(made.getCreatedBy()).isEqualTo(editor.getId());
        assertThat(made.getStatus()).isEqualTo(Item.Status.DRAFT);
        assertThat(res.results().path("category_name").asText()).isEqualTo("분류 하나");
    }

    @Test
    void invalidInputIs400WithFieldNames() throws Exception {
        Res missing = createItem(Map.of("category", category.getId()));
        Res tooLong = createItem(Map.of("title", "x".repeat(101), "category", category.getId()));
        Res broken = createItem(Map.of("title", "x", "category", "abc"));

        assertThat(missing.status()).isEqualTo(400);
        assertThat(missing.body().path("errors").findValuesAsText("field")).containsExactly("title");
        assertThat(tooLong.body().path("errors").findValuesAsText("field")).containsExactly("title");
        assertThat(broken.status()).isEqualTo(400);
    }

    @Test
    void aDeletedOrMissingCategoryIsNotSelectable() throws Exception {
        Category gone = categories.saveAndFlush(new Category("gone", "지움"));
        softDelete(gone);

        Res deleted = createItem(Map.of("title", "x", "category", gone.getId()));
        Res missing = createItem(Map.of("title", "x", "category", 999999));

        assertThat(deleted.status()).isEqualTo(400);
        assertThat(deleted.body().path("errors").findValuesAsText("field")).containsExactly("category");
        assertThat(missing.status()).isEqualTo(400);
    }

    @Test
    void patchChangesOnlyWhatIsSentAndIgnoresReadOnlyFields() throws Exception {
        Item item = makeItem("원래 제목");
        item.setBody("본문");
        items.saveAndFlush(item);

        Res res = call(HttpMethod.PATCH, ITEMS + "/" + item.getId(), editor,
                Map.of("title", "바뀐 제목", "status", "approved", "is_deleted", true));

        assertThat(res.status()).isEqualTo(200);
        Item row = reloadItem(item);
        assertThat(row.getTitle()).isEqualTo("바뀐 제목");
        assertThat(row.getBody()).isEqualTo("본문");
        assertThat(row.getStatus()).isEqualTo(Item.Status.DRAFT);
        assertThat(row.isDeleted()).isFalse();
    }

    @Test
    void putNeedsTheWholeBody() throws Exception {
        Item item = makeItem("원래");

        Res partial = call(HttpMethod.PUT, ITEMS + "/" + item.getId(), editor, Map.of("title", "새"));
        Res whole = call(HttpMethod.PUT, ITEMS + "/" + item.getId(), editor,
                Map.of("title", "새", "body", "", "category", category.getId()));

        assertThat(partial.status()).isEqualTo(400);
        assertThat(whole.status()).isEqualTo(200);
    }

    @Test
    void aSubmittedItemCannotBeEdited() throws Exception {
        Item item = makeItem("제출함", Item.Status.SUBMITTED);

        Res res = call(HttpMethod.PATCH, ITEMS + "/" + item.getId(), editor, Map.of("title", "바꿈"));

        assertThat(res.status()).isEqualTo(400);
        assertThat(reloadItem(item).getTitle()).isEqualTo("제출함");
    }

    @Test
    void writesLockTheRowFirstWithoutJoins() throws Exception {
        Item item = makeItem("잠금");

        statementsDuring(() -> call(HttpMethod.PATCH, ITEMS + "/" + item.getId(), editor, Map.of("title", "x")));

        String lock = SqlLog.seen().stream().filter(sql -> sql.toLowerCase().contains("for update")
                && sql.contains("sample_items")).findFirst().orElseThrow();
        assertThat(lock.toLowerCase()).doesNotContain("join").doesNotContain("group by").doesNotContain("distinct");
        int lockAt = SqlLog.seen().indexOf(lock);
        assertThat(SqlLog.seen().subList(0, lockAt)).noneMatch(sql -> sql.contains("from sample_items") && sql.contains("title"));
    }

    @Test
    void writesWithABadIdAre404() throws Exception {
        assertThat(call(HttpMethod.PATCH, ITEMS + "/abc", editor, Map.of("title", "x")).status()).isEqualTo(404);
        assertThat(call(HttpMethod.PATCH, ITEMS + "/999999", editor, Map.of("title", "x")).status()).isEqualTo(404);
        assertThat(call(HttpMethod.DELETE, ITEMS + "/999999", editor, null).status()).isEqualTo(404);
    }

    @Test
    void destroyHidesTheRowAndItsChildrenAndIsAudited() throws Exception {
        Item item = makeItem("지울 것");
        ItemNote note = makeNote(item, "메모");

        Res res = call(HttpMethod.DELETE, ITEMS + "/" + item.getId(), editor, null);

        assertThat(res.status()).isEqualTo(200);
        assertThat(res.results().path("id").asLong()).isEqualTo(item.getId());
        em.flush();
        em.clear();
        assertThat(items.findById(item.getId())).isEmpty();
        assertThat(notes.findById(note.getId())).isEmpty();
        assertThat(em.find(ItemNote.class, note.getId()).isDeleted()).isTrue();
        AuditEntry entry = auditsOf("항목 삭제").get(0);
        assertThat(entry.getTargetId()).isEqualTo(String.valueOf(item.getId()));
        assertThat(entry.getDetail()).isEqualTo("지울 것");
    }

    @Test
    void aCategoryInUseCannotBeDeletedUntilItsItemsAreGone() throws Exception {
        Item item = makeItem("쓰는 중");

        Res inUse = call(HttpMethod.DELETE, CATEGORIES + "/" + category.getId(), editor, null);

        assertThat(inUse.status()).isEqualTo(409);
        assertThat(inUse.code()).isEqualTo("IN_USE");
        assertThat(em.find(Category.class, category.getId()).isDeleted()).isFalse();
        softDelete(item);
        assertThat(call(HttpMethod.DELETE, CATEGORIES + "/" + category.getId(), editor, null).status()).isEqualTo(200);
    }

    @Test
    void writesOnADeletedRowAre404EvenInAllMode() throws Exception {
        Item item = makeItem("항목");
        softDelete(item);

        Res patch = call(HttpMethod.PATCH, ITEMS + "/" + item.getId() + "?soft_delete_mode=all", admin, Map.of("title", "되살림"));
        Res submit = call(HttpMethod.POST, ITEMS + "/" + item.getId() + "/submit?soft_delete_mode=all", admin, null);
        Res delete = call(HttpMethod.DELETE, ITEMS + "/" + item.getId(), admin, null);

        assertThat(patch.status()).isEqualTo(404);
        assertThat(submit.status()).isEqualTo(404);
        assertThat(delete.status()).isEqualTo(404);
        em.clear();
        assertThat(em.find(Item.class, item.getId()).getTitle()).isEqualTo("항목");
    }

    @Test
    void notesAreCreatedUnderALiveItemOnly() throws Exception {
        Item live = makeItem("살아 있음");
        Item gone = makeItem("지움");
        softDelete(gone);

        Res ok = call(HttpMethod.POST, NOTES, editor, Map.of("item", live.getId(), "body", "메모"));
        Map<String, Object> underDeleted = new HashMap<>();
        underDeleted.put("item", gone.getId());
        underDeleted.put("body", "메모");
        Res refused = call(HttpMethod.POST, NOTES, editor, underDeleted);

        assertThat(ok.status()).isEqualTo(201);
        assertThat(ok.results().path("created_by").asLong()).isEqualTo(editor.getId());
        assertThat(refused.status()).isEqualTo(400);
    }
}
