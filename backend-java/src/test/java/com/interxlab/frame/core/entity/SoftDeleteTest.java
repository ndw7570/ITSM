package com.interxlab.frame.core.entity;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;

import java.util.List;

import jakarta.persistence.EntityManager;

import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.transaction.support.TransactionTemplate;

import com.interxlab.frame.core.error.FrameException;
import com.interxlab.frame.core.fixture.Dept;
import com.interxlab.frame.core.fixture.DeptRepository;
import com.interxlab.frame.core.fixture.Emp;
import com.interxlab.frame.core.fixture.EmpRepository;
import com.interxlab.frame.core.fixture.Memo;
import com.interxlab.frame.core.fixture.MemoRepository;
import com.interxlab.frame.core.fixture.NotePin;
import com.interxlab.frame.core.fixture.NotePinRepository;
import com.interxlab.frame.sample.entity.Category;
import com.interxlab.frame.sample.entity.Item;
import com.interxlab.frame.sample.entity.ItemNote;
import com.interxlab.frame.sample.repository.CategoryRepository;
import com.interxlab.frame.sample.repository.ItemNoteRepository;
import com.interxlab.frame.sample.repository.ItemRepository;
import com.interxlab.frame.users.repository.AccountRepository;

@SpringBootTest
class SoftDeleteTest {

    @Autowired
    CategoryRepository categories;
    @Autowired
    ItemRepository items;
    @Autowired
    ItemNoteRepository notes;
    @Autowired
    NotePinRepository pins;
    @Autowired
    DeptRepository depts;
    @Autowired
    EmpRepository emps;
    @Autowired
    MemoRepository memos;
    @Autowired
    AccountRepository accounts;
    @Autowired
    SoftDeletes softDeletes;
    @Autowired
    EntityManager em;
    @Autowired
    TransactionTemplate tx;
    @Autowired
    JdbcTemplate jdbc;

    @AfterEach
    void clean() {
        for (String table : List.of("fixture_note_pins", "sample_item_notes", "sample_items", "sample_categories",
                "fixture_emps", "fixture_memos", "fixture_depts")) {
            jdbc.update("delete from " + table);
        }
    }

    private boolean deletedFlag(String table, Long id) {
        return Boolean.TRUE.equals(jdbc.queryForObject("select is_deleted from " + table + " where id = ?", Boolean.class, id));
    }

    private Category category(String code) {
        return categories.save(new Category(code, "분류 " + code));
    }

    @Test
    void repositoryDeleteKeepsTheRow() {
        Category gone = category("c1");

        categories.delete(gone);

        assertThat(deletedFlag("sample_categories", gone.getId())).isTrue();
        assertThat(categories.findById(gone.getId())).isEmpty();
        assertThat(categories.findAll()).isEmpty();
        assertThat(categories.count()).isZero();
    }

    @Test
    void entityManagerRemoveIsSoftToo() {
        Category gone = category("c2");

        tx.executeWithoutResult(s -> em.remove(em.find(Category.class, gone.getId())));

        assertThat(deletedFlag("sample_categories", gone.getId())).isTrue();
    }

    @Test
    void batchAndByIdDeletesAreSoft() {
        Category a = category("c3");
        Category b = category("c4");

        categories.deleteAllInBatch(List.of(a));
        categories.deleteById(b.getId());

        assertThat(deletedFlag("sample_categories", a.getId())).isTrue();
        assertThat(deletedFlag("sample_categories", b.getId())).isTrue();
    }

    @Test
    void bulkDeleteOfOrdinaryEntitiesIsRefused() {
        assertThatThrownBy(() -> accounts.deleteAllInBatch()).isInstanceOf(UnsupportedOperationException.class);
    }

    @Test
    void hardDeleteRemovesTheRow() {
        Category gone = category("c5");

        categories.hardDelete(gone);

        assertThat(jdbc.queryForObject("select count(*) from sample_categories where id = ?", Integer.class, gone.getId())).isZero();
    }

    @Test
    void cascadeTakesTheChildrenAlong() {
        Item item = items.save(new Item("t", category("c6")));
        ItemNote note = notes.save(new ItemNote(item, "메모"));

        items.delete(item);

        assertThat(deletedFlag("sample_item_notes", note.getId())).isTrue();
    }

    @Test
    void protectRefusesWhileLiveRowsUseIt() {
        Category used = category("c7");
        items.save(new Item("t", used));

        assertThatThrownBy(() -> categories.delete(used))
                .isInstanceOf(FrameException.class)
                .hasMessage("항목이 쓰고 있어 지울 수 없습니다.")
                .extracting(e -> ((FrameException) e).code().name()).isEqualTo("IN_USE");
        assertThat(deletedFlag("sample_categories", used.getId())).isFalse();
    }

    @Test
    void onceTheUsersAreGoneItCanGo() {
        Category used = category("c8");
        Item item = items.save(new Item("t", used));
        items.delete(item);

        categories.delete(used);

        assertThat(deletedFlag("sample_categories", used.getId())).isTrue();
    }

    @Test
    void protectFollowsAForeignKeyOnANonIdColumn() {
        Dept dept = depts.save(new Dept("d1"));
        emps.save(new Emp(dept));

        assertThatThrownBy(() -> depts.delete(dept)).isInstanceOf(FrameException.class);
        assertThat(deletedFlag("fixture_depts", dept.getId())).isFalse();
    }

    @Test
    void cascadeFollowsAOneToOneOnANonIdColumn() {
        Dept dept = depts.save(new Dept("d2"));
        Memo memo = memos.save(new Memo(dept));

        depts.delete(dept);

        assertThat(deletedFlag("fixture_memos", memo.getId())).isTrue();
    }

    @Test
    void aLateProtectLeavesNothingHalfDeleted() {
        Item item = items.save(new Item("t", category("c9")));
        ItemNote note = notes.save(new ItemNote(item, "메모"));
        pins.save(new NotePin(note));

        assertThatThrownBy(() -> items.delete(item)).hasMessage("고정 표시가 쓰고 있어 지울 수 없습니다.");

        assertThat(deletedFlag("sample_items", item.getId())).isFalse();
        assertThat(deletedFlag("sample_item_notes", note.getId())).isFalse();
    }

    @Test
    void modesChooseWhichRowsAreSeen() {
        category("live");
        categories.delete(category("gone"));

        List<String> alive = tx.execute(s -> categories.findAll().stream().map(Category::getCode).toList());
        List<String> all = tx.execute(s -> softDeletes.inMode(DeleteMode.ALL,
                () -> categories.findAll(SoftDeletes.<Category>rowsFor(DeleteMode.ALL)).stream().map(Category::getCode).toList()));
        List<String> deleted = tx.execute(s -> softDeletes.inMode(DeleteMode.DELETED,
                () -> categories.findAll(SoftDeletes.<Category>rowsFor(DeleteMode.DELETED)).stream().map(Category::getCode).toList()));

        assertThat(alive).containsExactly("live");
        assertThat(all).containsExactlyInAnyOrder("live", "gone");
        assertThat(deleted).containsExactly("gone");
    }

    @Test
    void theFilterComesBackAfterAMode() {
        categories.delete(category("gone2"));

        List<String> after = tx.execute(s -> {
            softDeletes.inMode(DeleteMode.ALL, () -> categories.findAll());
            return categories.findAll().stream().map(Category::getCode).toList();
        });

        assertThat(after).isEmpty();
    }

    @Test
    void findByIdSeesDeletedRowsOnlyInAWideMode() {
        Category gone = category("c10");
        categories.delete(gone);

        boolean seen = Boolean.TRUE.equals(tx.execute(s -> softDeletes.inMode(DeleteMode.ALL, () -> categories.findById(gone.getId()).isPresent())));

        assertThat(categories.findById(gone.getId())).isEmpty();
        assertThat(seen).isTrue();
    }

    @Test
    void aChildCannotJoinADeletedParent() {
        Category gone = category("c11");
        categories.delete(gone);
        Category ref = tx.execute(s -> em.getReference(Category.class, gone.getId()));

        assertThatThrownBy(() -> items.save(new Item("x", ref)))
                .isInstanceOf(FrameException.class)
                .satisfies(e -> assertThat(((FrameException) e).errors().get(0).field()).isEqualTo("category"));
    }

    @Test
    void movingAChildToADeletedParentIsRefused() {
        Item item = items.save(new Item("t", category("c12")));
        Category gone = category("c13");
        categories.delete(gone);

        assertThatThrownBy(() -> tx.executeWithoutResult(s -> {
            Item managed = em.find(Item.class, item.getId());
            managed.setCategory(em.getReference(Category.class, gone.getId()));
            em.flush();
        })).isInstanceOf(FrameException.class);
    }

    @Test
    void unchangedLinksAreNotRechecked() {
        Item item = items.save(new Item("t", category("c14")));

        tx.executeWithoutResult(s -> em.find(Item.class, item.getId()).setTitle("바뀜"));

        assertThat(items.findById(item.getId()).map(Item::getTitle)).contains("바뀜");
    }

    @Test
    void lockByIdSkipsDeletedRows() {
        Category live = category("c15");
        Category gone = category("c16");
        categories.delete(gone);

        assertThat(Boolean.TRUE.equals(tx.execute(s -> categories.lockById(live.getId()).isPresent()))).isTrue();
        assertThat(Boolean.TRUE.equals(tx.execute(s -> categories.lockById(gone.getId()).isPresent()))).isFalse();
    }
}
