package com.interxlab.frame.sample;

import static org.assertj.core.api.Assertions.assertThat;

import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.http.HttpMethod;

import com.interxlab.frame.sample.entity.Item;
import com.interxlab.frame.sample.entity.ItemNote;
import com.interxlab.frame.users.entity.Account;
import com.interxlab.frame.users.entity.Tier;

class SampleDeleteModeTest extends SampleApiSupport {

    Item live;
    Item gone;

    @BeforeEach
    void oneLiveOneGone() {
        live = makeItem("살아 있음");
        gone = makeItem("지운 것");
        softDelete(gone);
    }

    @Test
    void aPlainRoleOrAnOperatorCannotSeeDeletedRows() throws Exception {
        Account operator = who("op", Tier.OPERATOR, "role_c");

        assertThat(call(HttpMethod.GET, ITEMS + "?soft_delete_mode=deleted", reader, null).status()).isEqualTo(403);
        assertThat(call(HttpMethod.GET, ITEMS + "?soft_delete_mode=all", operator, null).status()).isEqualTo(403);
        assertThat(call(HttpMethod.GET, ITEMS + "/" + gone.getId() + "?soft_delete_mode=all", reader, null).status()).isEqualTo(403);
        assertThat(call(HttpMethod.GET, ITEMS, reader, null).status()).isEqualTo(200);
    }

    @Test
    void anAdminListsDeletedOnlyOrAll() throws Exception {
        assertThat(ids(call(HttpMethod.GET, ITEMS + "?soft_delete_mode=deleted", admin, null).results())).containsExactly(gone.getId());
        assertThat(ids(call(HttpMethod.GET, ITEMS + "?soft_delete_mode=all", admin, null).results()))
                .containsExactly(gone.getId(), live.getId());
        assertThat(ids(call(HttpMethod.GET, ITEMS, admin, null).results())).containsExactly(live.getId());
    }

    @Test
    void isDeletedShowsOnlyInAllMode() throws Exception {
        Res all = call(HttpMethod.GET, ITEMS + "?soft_delete_mode=all", admin, null);
        Res plain = call(HttpMethod.GET, ITEMS, admin, null);
        Res deleted = call(HttpMethod.GET, ITEMS + "?soft_delete_mode=deleted", admin, null);

        assertThat(all.results().get(0).path("is_deleted").asBoolean()).isTrue();
        assertThat(all.results().get(1).path("is_deleted").asBoolean()).isFalse();
        assertThat(plain.results().get(0).has("is_deleted")).isFalse();
        assertThat(deleted.results().get(0).has("is_deleted")).isFalse();
    }

    @Test
    void aDeletedRowCanBeRetrievedInAllModeOnly() throws Exception {
        assertThat(call(HttpMethod.GET, ITEMS + "/" + gone.getId(), admin, null).status()).isEqualTo(404);
        Res all = call(HttpMethod.GET, ITEMS + "/" + gone.getId() + "?soft_delete_mode=all", admin, null);
        assertThat(all.status()).isEqualTo(200);
        assertThat(all.results().path("is_deleted").asBoolean()).isTrue();
    }

    @Test
    void anUnknownModeIs400() throws Exception {
        assertThat(call(HttpMethod.GET, ITEMS + "?soft_delete_mode=everything", admin, null).status()).isEqualTo(400);
    }

    @Test
    void aDetailSkipsDeletedChildren() throws Exception {
        makeNote(live, "메모");
        softDelete(makeNote(live, "지움"));

        Res res = call(HttpMethod.GET, ITEMS + "/" + live.getId(), reader, null);

        assertThat(res.results().path("notes").findValuesAsText("body")).containsExactly("메모");
    }

    @Test
    void theFilterIsBackOnAfterAnAllModeRead() throws Exception {
        call(HttpMethod.GET, ITEMS + "?soft_delete_mode=all", admin, null);

        assertThat(ids(call(HttpMethod.GET, ITEMS, admin, null).results())).containsExactly(live.getId());
    }

    @Test
    void aChildStillReachesItsDeletedParent() {
        ItemNote note = makeNote(live, "메모");
        softDelete(live);
        em.clear();

        ItemNote row = em.find(ItemNote.class, note.getId());

        assertThat(row.getItem().isDeleted()).isTrue();
    }
}
