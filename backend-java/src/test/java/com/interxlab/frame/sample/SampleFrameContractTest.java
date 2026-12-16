package com.interxlab.frame.sample;

import static org.assertj.core.api.Assertions.assertThat;

import java.util.Map;

import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.condition.EnabledIfEnvironmentVariable;
import org.springframework.http.HttpMethod;

import com.interxlab.frame.sample.entity.Category;

class SampleFrameContractTest extends SampleApiSupport {

    private static final String KEEP = "/api/sample/keep-categories";

    @Test
    void theDeclaredConditionHoldsInEveryMode() throws Exception {
        Category kept = categories.saveAndFlush(new Category("k1", "keep"));
        categories.saveAndFlush(new Category("d1", "drop"));
        Category keptGone = categories.saveAndFlush(new Category("k2", "keep"));
        softDelete(keptGone);

        assertThat(ids(call(HttpMethod.GET, KEEP, admin, null).results())).containsExactly(kept.getId());
        assertThat(ids(call(HttpMethod.GET, KEEP + "?soft_delete_mode=all", admin, null).results()))
                .containsExactlyInAnyOrder(kept.getId(), keptGone.getId());
        assertThat(ids(call(HttpMethod.GET, KEEP + "?soft_delete_mode=deleted", admin, null).results()))
                .containsExactly(keptGone.getId());
        assertThat(call(HttpMethod.GET, KEEP + "/" + category.getId(), admin, null).status()).isEqualTo(404);
    }

    @Test
    void aSubclassInheritsTheActionTable() throws Exception {
        assertThat(call(HttpMethod.GET, KEEP, reader, null).status()).isEqualTo(200);
        assertThat(call(HttpMethod.POST, KEEP, reader, Map.of("code", "x", "name", "keep")).status()).isEqualTo(403);
        assertThat(call(HttpMethod.POST, KEEP, editor, Map.of("code", "x", "name", "keep")).status()).isEqualTo(201);
    }

    @Test
    @EnabledIfEnvironmentVariable(named = "TEST_DB_URL", matches = ".*postgresql.*")
    void codesAreUniqueAmongLiveRowsOnly() throws Exception {
        Category gone = categories.saveAndFlush(new Category("dup", "지울 분류"));
        softDelete(gone);
        categories.saveAndFlush(new Category("live", "살아 있음"));

        assertThat(call(HttpMethod.POST, CATEGORIES, editor, Map.of("code", "dup", "name", "분류")).status()).isEqualTo(201);
        assertThat(call(HttpMethod.POST, CATEGORIES, editor, Map.of("code", "live", "name", "분류")).status()).isEqualTo(400);
    }
}
