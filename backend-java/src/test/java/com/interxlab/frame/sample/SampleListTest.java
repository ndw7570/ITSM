package com.interxlab.frame.sample;

import static org.assertj.core.api.Assertions.assertThat;

import java.util.Map;

import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.http.HttpMethod;

import com.interxlab.frame.SqlLog;
import com.interxlab.frame.sample.entity.Category;
import com.interxlab.frame.sample.entity.Item;

class SampleListTest extends SampleApiSupport {

    Item first;
    Item second;

    @BeforeEach
    void twoItems() {
        first = makeItem("서버 점검");
        second = makeItem("메일 확인", Item.Status.SUBMITTED);
    }

    Res get(String path) throws Exception {
        return call(HttpMethod.GET, path, reader, null);
    }

    @Test
    void aDeclaredFilterNarrowsTheList() throws Exception {
        assertThat(ids(get(ITEMS + "?title=서버").results())).containsExactly(first.getId());
    }

    @Test
    void aMultiValueFilterTakesEveryValue() throws Exception {
        assertThat(ids(get(ITEMS + "?status=draft&status=submitted").results())).containsExactlyInAnyOrder(first.getId(), second.getId());
        assertThat(ids(get(ITEMS + "?status=submitted").results())).containsExactly(second.getId());
    }

    @Test
    void anIsNullFilterWorks() throws Exception {
        Item approved = items.findById(second.getId()).orElseThrow();
        approved.approve(reviewer.getId(), java.time.Instant.now());
        items.saveAndFlush(approved);

        assertThat(ids(get(ITEMS + "?unapproved=true").results())).containsExactly(first.getId());
        assertThat(ids(get(ITEMS + "?unapproved=false").results())).containsExactly(second.getId());
    }

    @Test
    void containsTreatsWildcardsAsPlainText() throws Exception {
        makeItem("100% 완료");

        assertThat(get(ITEMS + "?title=%").results()).hasSize(1);
        assertThat(get(ITEMS + "?title=_").results()).isEmpty();
    }

    @Test
    void anUndeclaredParamIsRefusedByName() throws Exception {
        Res res = get(ITEMS + "?secret=1&zeta=2");

        assertThat(res.status()).isEqualTo(400);
        assertThat(res.code()).isEqualTo("UNKNOWN_QUERY_PARAM");
        assertThat(res.body().path("errors").findValuesAsText("field")).containsExactly("secret", "zeta");
    }

    @Test
    void orderingAndCursorAreNotSilentlyIgnored() throws Exception {
        assertThat(get(ITEMS + "?ordering=title").status()).isEqualTo(400);
        assertThat(get(ITEMS + "?cursor=x").status()).isEqualTo(400);
    }

    @Test
    void badFilterValuesAre400WithTheParamName() throws Exception {
        Res category = get(ITEMS + "?category=abc");
        Res owner = get(ITEMS + "?owner=x1");

        assertThat(category.status()).isEqualTo(400);
        assertThat(category.code()).isEqualTo("INVALID_FILTER_VALUE");
        assertThat(category.body().path("errors").findValuesAsText("field")).containsExactly("category");
        assertThat(owner.status()).isEqualTo(400);
    }

    @Test
    void aGoodIdFilterStillFilters() throws Exception {
        Category other = categories.saveAndFlush(new Category("c2", "둘"));
        Item elsewhere = new Item("다른 분류", other);
        items.saveAndFlush(elsewhere);

        assertThat(ids(get(ITEMS + "?category=" + other.getId()).results())).containsExactly(elsewhere.getId());
        assertThat(ids(get(ITEMS + "?owner=" + editor.getId()).results())).containsExactlyInAnyOrder(first.getId(), second.getId());
    }

    @Test
    void theDefaultOrderingIsApplied() throws Exception {
        assertThat(ids(get(ITEMS).results())).containsExactly(second.getId(), first.getId());
    }

    @Test
    void listsArePagedWithAFullEnvelope() throws Exception {
        Res res = get(ITEMS + "?page_size=1");

        assertThat(res.body().path("meta").path("count").asInt()).isEqualTo(2);
        assertThat(res.body().path("meta").path("page").asInt()).isEqualTo(1);
        assertThat(res.body().path("meta").path("page_size").asInt()).isEqualTo(1);
        assertThat(res.body().path("meta").path("next").asText()).contains("page=2");
        assertThat(res.body().path("meta").path("previous").isNull()).isTrue();
        assertThat(ids(res.results())).containsExactly(second.getId());
        Res next = get(ITEMS + "?page_size=1&page=2");
        assertThat(ids(next.results())).containsExactly(first.getId());
        assertThat(next.body().path("meta").path("next").isNull()).isTrue();
    }

    @Test
    void aPageBeyondTheEndOrABrokenPageIs404() throws Exception {
        assertThat(get(ITEMS + "?page=3").status()).isEqualTo(404);
        assertThat(get(ITEMS + "?page=abc").status()).isEqualTo(404);
        assertThat(get(ITEMS + "?page=0").status()).isEqualTo(404);
        assertThat(get(ITEMS + "?page_size=0").status()).isEqualTo(400);
    }

    @Test
    void aHugePageSizeIsCappedAtTheMaximum() throws Exception {
        assertThat(get(ITEMS + "?page_size=99999").body().path("meta").path("page_size").asInt()).isEqualTo(200);
    }

    @Test
    void noPageReturnsEveryRowAndCategoriesAreUnpagedByDefault() throws Exception {
        Res unpaged = get(ITEMS + "?no_page=1");
        Res categoryList = get(CATEGORIES);

        assertThat(unpaged.results().isArray()).isTrue();
        assertThat(unpaged.body().path("meta").path("count").asInt()).isEqualTo(2);
        assertThat(unpaged.body().path("meta").has("page")).isFalse();
        assertThat(categoryList.results().isArray()).isTrue();
        assertThat(categoryList.body().path("meta").has("page")).isFalse();
    }

    @Test
    void listRowsAreShortAndDetailRowsAreFull() throws Exception {
        makeNote(first, "메모");

        var row = get(ITEMS).results().get(0);
        Res detailRes = get(ITEMS + "?detail=true");
        assertThat(detailRes.status()).as(detailRes.body().toString()).isEqualTo(200);
        var detailed = detailRes.results().get(1);
        var retrieved = get(ITEMS + "/" + first.getId()).results();

        assertThat(row.has("category_name")).isTrue();
        assertThat(row.has("status_label")).isTrue();
        assertThat(row.has("notes")).isFalse();
        assertThat(row.has("is_deleted")).isFalse();
        assertThat(detailed.path("notes").get(0).path("body").asText()).isEqualTo("메모");
        assertThat(retrieved.path("notes").get(0).path("body").asText()).isEqualTo("메모");
        assertThat(retrieved.path("created_at").asText()).isNotBlank();
    }

    @Test
    void theListQueryCountStaysFlat() throws Exception {
        int before = statementsDuring(() -> get(ITEMS));
        Category other = categories.saveAndFlush(new Category("c9", "아홉"));
        for (int i = 0; i < 5; i++) {
            items.saveAndFlush(new Item("t" + i, other));
        }

        int after = statementsDuring(() -> get(ITEMS));
        int detail = statementsDuring(() -> get(ITEMS + "?detail=true"));

        assertThat(after).as(SqlLog.seen().toString()).isEqualTo(before);
        assertThat(detail).isLessThanOrEqualTo(before + 1);
    }

    @Test
    void readsDoNotLock() throws Exception {
        statementsDuring(() -> get(ITEMS));
        assertThat(SqlLog.seen()).noneMatch(sql -> sql.toLowerCase().contains("for update"));
        statementsDuring(() -> get(ITEMS + "/" + first.getId()));
        assertThat(SqlLog.seen()).noneMatch(sql -> sql.toLowerCase().contains("for update"));
    }

    @Test
    void optionsReturnOnlyTheDeclaredFieldsAndReadOnlyThoseColumns() throws Exception {
        statementsDuring(() -> {
            Res res = get(CATEGORIES + "?view=options");
            assertThat(res.status()).isEqualTo(200);
            assertThat(res.results()).hasSize(1);
            assertThat(json.convertValue(res.results().get(0), Map.class)).isEqualTo(Map.of("id", category.getId().intValue(), "name", "분류 하나"));
        });
        String sql = SqlLog.seen().stream().filter(s -> s.contains("sample_categories")).findFirst().orElseThrow();
        assertThat(sql.substring(0, sql.toLowerCase().indexOf(" from "))).doesNotContain("sort_order").doesNotContain("code");
    }

    @Test
    void optionsSkipDeletedRowsAndHonourFilters() throws Exception {
        Category gone = categories.saveAndFlush(new Category("gone", "지움"));
        softDelete(gone);
        categories.saveAndFlush(new Category("c2", "둘째"));

        assertThat(get(CATEGORIES + "?view=options").results()).hasSize(2);
        assertThat(get(CATEGORIES + "?view=options&code=c2").results().findValuesAsText("name")).containsExactly("둘째");
    }

    @Test
    void optionsAreRefusedWhereNotDeclaredAndUnknownViewsAre400() throws Exception {
        Res notes = get(NOTES + "?view=options");
        Res tree = get(CATEGORIES + "?view=tree");

        assertThat(notes.status()).isEqualTo(400);
        assertThat(notes.code()).isEqualTo("VALIDATION_FAILED");
        assertThat(tree.status()).isEqualTo(400);
    }

    @Test
    void retrieveOfAMissingRowIs404() throws Exception {
        assertThat(get(ITEMS + "/999999").status()).isEqualTo(404);
        assertThat(get(ITEMS + "/abc").status()).isEqualTo(404);
    }

    @Test
    void theOverviewReadsForAnyDeclaredRole() throws Exception {
        Res res = get("/api/sample/overview");

        assertThat(res.status()).isEqualTo(200);
        assertThat(res.results().path("items").asInt()).isEqualTo(2);
        assertThat(res.results().path("waiting").asInt()).isEqualTo(1);
    }
}
