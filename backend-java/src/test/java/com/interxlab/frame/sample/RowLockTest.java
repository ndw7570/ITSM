package com.interxlab.frame.sample;

import static org.assertj.core.api.Assertions.assertThat;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.patch;

import java.util.concurrent.CountDownLatch;
import java.util.concurrent.TimeUnit;

import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.servlet.AutoConfigureMockMvc;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.http.HttpHeaders;
import org.springframework.http.MediaType;
import org.springframework.test.web.servlet.MockMvc;
import org.springframework.transaction.support.TransactionTemplate;

import com.interxlab.frame.sample.entity.Category;
import com.interxlab.frame.sample.entity.Item;
import com.interxlab.frame.sample.repository.CategoryRepository;
import com.interxlab.frame.sample.repository.ItemRepository;
import com.interxlab.frame.users.TestAccounts;
import com.interxlab.frame.users.entity.Tier;

@SpringBootTest
@AutoConfigureMockMvc
class RowLockTest {

    private static final long HOLD_MILLIS = 800;

    @Autowired
    MockMvc mvc;
    @Autowired
    TestAccounts accounts;
    @Autowired
    CategoryRepository categories;
    @Autowired
    ItemRepository items;
    @Autowired
    TransactionTemplate transactions;

    @Test
    void aWriteWaitsForAnotherTransactionHoldingTheRow() throws Exception {
        String bearer = accounts.bearer(accounts.create("lock-editor-" + System.nanoTime(), Tier.USER, "role_a"));
        Category category = categories.save(new Category("lock-" + System.nanoTime(), "잠금"));
        Item item = items.save(new Item("잠금 대상", category));
        CountDownLatch locked = new CountDownLatch(1);
        Thread holder = new Thread(() -> transactions.executeWithoutResult(status -> {
            items.lockById(item.getId()).orElseThrow();
            locked.countDown();
            try {
                Thread.sleep(HOLD_MILLIS);
            } catch (InterruptedException interrupted) {
                Thread.currentThread().interrupt();
            }
        }));
        try {
            holder.start();
            assertThat(locked.await(5, TimeUnit.SECONDS)).isTrue();

            long started = System.nanoTime();
            int status = mvc.perform(patch("/api/sample/items/" + item.getId())
                            .header(HttpHeaders.AUTHORIZATION, bearer)
                            .contentType(MediaType.APPLICATION_JSON)
                            .content("{\"title\":\"늦게 온 수정\"}"))
                    .andReturn().getResponse().getStatus();
            long waited = TimeUnit.NANOSECONDS.toMillis(System.nanoTime() - started);

            assertThat(status).isEqualTo(200);
            assertThat(waited).isGreaterThanOrEqualTo(HOLD_MILLIS / 2);
        } finally {
            holder.join();
            items.hardDelete(items.findById(item.getId()).orElseThrow());
            categories.hardDelete(category);
        }
    }
}
