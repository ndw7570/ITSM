package com.interxlab.frame.sample;

import static org.assertj.core.api.Assertions.assertThat;

import java.util.Map;
import java.util.stream.Collectors;
import java.util.stream.StreamSupport;

import org.junit.jupiter.api.Test;
import org.springframework.http.HttpMethod;

import com.interxlab.frame.core.audit.AuditEntry;
import com.interxlab.frame.sample.entity.Item;

class SampleRolesAndFlowTest extends SampleApiSupport {

    Map<String, Object> newItem() {
        return Map.of("title", "x", "category", category.getId());
    }

    @Test
    void anonymousCallersMustLogInAndRolelessAccountsAreRefused() throws Exception {
        assertThat(call(HttpMethod.GET, ITEMS, null, null).status()).isEqualTo(401);
        assertThat(call(HttpMethod.GET, ITEMS, nobody, null).status()).isEqualTo(403);
    }

    @Test
    void anyDeclaredRoleReadsButOnlyTheEditorWrites() throws Exception {
        assertThat(call(HttpMethod.GET, ITEMS, reader, null).status()).isEqualTo(200);
        assertThat(call(HttpMethod.GET, ITEMS + "/summary", reader, null).status()).isEqualTo(200);
        assertThat(call(HttpMethod.POST, ITEMS, reader, newItem()).status()).isEqualTo(403);
        assertThat(call(HttpMethod.POST, ITEMS, editor, newItem()).status()).isEqualTo(201);
    }

    @Test
    void aRoleOutsideTheSettingsCannotRead() throws Exception {
        var stranger = who("stranger", com.interxlab.frame.users.entity.Tier.USER, "role_zz");

        assertThat(call(HttpMethod.GET, ITEMS, stranger, null).status()).isEqualTo(403);
    }

    @Test
    void theEditorCannotApproveButTheAdminTierCan() throws Exception {
        Item item = makeItem("제출함", Item.Status.SUBMITTED);

        assertThat(call(HttpMethod.POST, ITEMS + "/" + item.getId() + "/approve", editor, null).status()).isEqualTo(403);
        assertThat(call(HttpMethod.POST, ITEMS + "/" + item.getId() + "/approve", admin, null).status()).isEqualTo(200);
    }

    @Test
    void theFullPathIsAudited() throws Exception {
        Item item = makeItem("흐름");

        call(HttpMethod.POST, ITEMS + "/" + item.getId() + "/submit", editor, null);
        Res res = call(HttpMethod.POST, ITEMS + "/" + item.getId() + "/approve", reviewer, null);

        assertThat(res.results().path("status").asText()).isEqualTo("approved");
        assertThat(res.results().path("approved_by").asLong()).isEqualTo(reviewer.getId());
        em.flush();
        assertThat(audits.findByTargetTypeAndTargetId("Item", String.valueOf(item.getId())).stream()
                .sorted(java.util.Comparator.comparing(AuditEntry::getId)).map(AuditEntry::getAction))
                .containsExactly("샘플 제출", "샘플 승인");
    }

    @Test
    void theWrongStateIsRefused() throws Exception {
        Item item = makeItem("작성 중");

        Res res = call(HttpMethod.POST, ITEMS + "/" + item.getId() + "/approve", reviewer, null);

        assertThat(res.status()).isEqualTo(400);
        assertThat(res.message()).contains("작성 상태에서는");
    }

    @Test
    void aRejectNeedsAReasonAndRecordsIt() throws Exception {
        Item item = makeItem("제출함", Item.Status.SUBMITTED);

        assertThat(call(HttpMethod.POST, ITEMS + "/" + item.getId() + "/reject", reviewer, Map.of()).status()).isEqualTo(400);
        assertThat(call(HttpMethod.POST, ITEMS + "/" + item.getId() + "/reject", reviewer, Map.of("reason", "자료 부족")).status())
                .isEqualTo(200);
        assertThat(auditsOf("샘플 반려").get(0).getDetail()).isEqualTo("자료 부족");
    }

    @Test
    void aRejectedItemCanBeResubmitted() throws Exception {
        Item item = makeItem("반려됨", Item.Status.REJECTED);

        assertThat(call(HttpMethod.POST, ITEMS + "/" + item.getId() + "/submit", editor, null).results().path("status").asText())
                .isEqualTo("submitted");
    }

    @Test
    void theSummaryCountsLiveRowsByStatus() throws Exception {
        makeItem("a");
        makeItem("b", Item.Status.SUBMITTED);
        makeItem("c", Item.Status.SUBMITTED);
        softDelete(makeItem("d", Item.Status.SUBMITTED));

        Res res = call(HttpMethod.GET, ITEMS + "/summary", reader, null);

        Map<String, Integer> counts = StreamSupport.stream(res.results().spliterator(), false)
                .collect(Collectors.toMap(r -> r.path("status").asText(), r -> r.path("count").asInt()));
        assertThat(counts).isEqualTo(Map.of("draft", 1, "submitted", 2));
    }
}
