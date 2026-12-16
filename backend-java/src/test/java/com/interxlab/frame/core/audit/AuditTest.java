package com.interxlab.frame.core.audit;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;

import java.lang.reflect.Field;
import java.util.Arrays;
import java.util.List;

import jakarta.persistence.EntityManager;

import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.transaction.support.TransactionTemplate;

import com.interxlab.frame.core.entity.Removals;
import com.interxlab.frame.sample.entity.Category;
import com.interxlab.frame.sample.repository.CategoryRepository;
import com.interxlab.frame.users.entity.Tier;
import com.interxlab.frame.users.security.CurrentUser;

@SpringBootTest
class AuditTest {

    @Autowired
    Audit audit;
    @Autowired
    AuditRepository entries;
    @Autowired
    Removals removals;
    @Autowired
    CategoryRepository categories;
    @Autowired
    EntityManager em;
    @Autowired
    TransactionTemplate tx;
    @Autowired
    JdbcTemplate jdbc;

    private static CurrentUser user(Tier tier, String role) {
        return new CurrentUser(7, "u7", "", tier, role, false);
    }

    @AfterEach
    void clean() {
        jdbc.update("delete from sample_categories");
    }

    private AuditEntry recorded(CurrentUser actor) {
        return tx.execute(s -> audit.record(actor, "시험", "내용", null));
    }

    @Test
    void anEntryCannotBeChanged() throws Exception {
        Long id = recorded(user(Tier.USER, "role_a")).getId();
        Field action = AuditEntry.class.getDeclaredField("action");
        action.setAccessible(true);

        assertThatThrownBy(() -> tx.executeWithoutResult(s -> {
            AuditEntry row = em.find(AuditEntry.class, id);
            setField(action, row, "FORGED");
            em.flush();
        })).satisfies(e -> assertThat(rootOf(e)).isInstanceOf(AuditImmutable.class));
        assertThat(entries.findById(id).map(AuditEntry::getAction)).contains("시험");
    }

    @Test
    void anEntryCannotBeRemoved() {
        Long id = recorded(user(Tier.USER, "role_a")).getId();

        assertThatThrownBy(() -> tx.executeWithoutResult(s -> em.remove(em.find(AuditEntry.class, id))))
                .satisfies(e -> assertThat(rootOf(e)).isInstanceOf(AuditImmutable.class));
        assertThat(entries.findById(id)).isPresent();
    }

    @Test
    void theRepositoryOffersNoWayToChangeOrDelete() {
        List<String> names = Arrays.stream(AuditRepository.class.getMethods()).map(java.lang.reflect.Method::getName).toList();

        assertThat(names).noneMatch(n -> n.startsWith("delete") || n.startsWith("update") || n.equals("saveAll"));
    }

    @Test
    void recordingNeedsAnOpenTransaction() {
        assertThatThrownBy(() -> audit.record(user(Tier.USER, "role_a"), "시험", "", null))
                .hasMessageContaining("mandatory");
    }

    @Test
    void theActorRoleFollowsTheTier() {
        assertThat(recorded(user(Tier.SYSTEM_ADMIN, null)).getActorRole()).isEqualTo(AuditEntry.SYSTEM_ROLE);
        assertThat(recorded(user(Tier.ADMIN, null)).getActorRole()).isEqualTo(AuditEntry.SYSTEM_ROLE);
        assertThat(recorded(user(Tier.ADMIN, "all")).getActorRole()).isEqualTo(AuditEntry.SYSTEM_ROLE);
        assertThat(recorded(user(Tier.USER, "role_b")).getActorRole()).isEqualTo("role_b");
    }

    @Test
    void aRolelessActorNeedsADefault() {
        assertThatThrownBy(() -> recorded(user(Tier.USER, null))).hasMessageContaining("역할이 없는");
        assertThat(tx.execute(s -> audit.record(user(Tier.USER, null), "시험", "", null, AuditEntry.SELF_ROLE)).getActorRole())
                .isEqualTo(AuditEntry.SELF_ROLE);
    }

    @Test
    void removalAndItsRecordShareOneTransaction() {
        Category category = categories.save(new Category("a1", "감사"));

        assertThatThrownBy(() -> removals.remove(category, user(Tier.USER, null)));

        assertThat(jdbc.queryForObject("select is_deleted from sample_categories where id = ?", Boolean.class, category.getId())).isFalse();
    }

    @Test
    void removalWritesTheTarget() {
        Category category = categories.save(new Category("a2", "감사 대상"));

        removals.remove(category, user(Tier.USER, "role_a"));

        List<AuditEntry> rows = entries.findByTargetTypeAndTargetId("Category", String.valueOf(category.getId()));
        assertThat(rows).singleElement().satisfies(row -> {
            assertThat(row.getAction()).isEqualTo("분류 삭제");
            assertThat(row.getDetail()).isEqualTo("감사 대상");
        });
    }

    private static Throwable rootOf(Throwable e) {
        Throwable root = e;
        while (root.getCause() != null) {
            root = root.getCause();
        }
        return root;
    }

    private static void setField(Field field, Object target, Object value) {
        try {
            field.set(target, value);
        } catch (IllegalAccessException e) {
            throw new IllegalStateException(e);
        }
    }
}
