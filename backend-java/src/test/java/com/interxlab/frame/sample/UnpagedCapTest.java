package com.interxlab.frame.sample;

import static org.assertj.core.api.Assertions.assertThat;

import org.junit.jupiter.api.Test;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.http.HttpMethod;

import com.interxlab.frame.sample.entity.Category;

@SpringBootTest(properties = "frame.paging.no-page-max-rows=1")
class UnpagedCapTest extends SampleApiSupport {

    @Test
    void overTheCapAnUnpagedListSaysHowToEscape() throws Exception {
        categories.saveAndFlush(new Category("c3", "셋"));

        Res res = call(HttpMethod.GET, CATEGORIES, reader, null);

        assertThat(res.status()).isEqualTo(400);
        assertThat(res.code()).isEqualTo("TOO_MANY_ROWS");
        assertThat(res.body().path("errors").get(0).path("field").asText()).isEqualTo("no_page");
        assertThat(res.body().path("errors").get(0).path("message").asText()).contains("?page=1");
    }

    @Test
    void thePageParamStillPaginates() throws Exception {
        categories.saveAndFlush(new Category("c2", "둘"));

        Res res = call(HttpMethod.GET, CATEGORIES + "?page=1", reader, null);

        assertThat(res.status()).isEqualTo(200);
        assertThat(res.body().path("meta").path("count").asInt()).isEqualTo(2);
    }

    @Test
    void noPageAndOptionsAreCappedToo() throws Exception {
        categories.saveAndFlush(new Category("c4", "넷"));

        assertThat(call(HttpMethod.GET, ITEMS + "?no_page=1", reader, null).status()).isEqualTo(200);
        assertThat(call(HttpMethod.GET, CATEGORIES + "?view=options", reader, null).status()).isEqualTo(400);
    }
}
