package com.interxlab.frame.core.web;

import static org.assertj.core.api.Assertions.assertThat;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.servlet.AutoConfigureMockMvc;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.test.web.servlet.MockMvc;

@SpringBootTest
@AutoConfigureMockMvc
class WriteTransactionTest {

    @Autowired
    MockMvc mvc;
    @Autowired
    JdbcTemplate jdbc;

    @AfterEach
    void clean() {
        jdbc.update("delete from sample_categories");
    }

    private int rows(String code) {
        Integer count = jdbc.queryForObject("select count(*) from sample_categories where code = ?", Integer.class, code);
        return count == null ? 0 : count;
    }

    @Test
    void aSuccessfulWriteIsKept() throws Exception {
        mvc.perform(post("/tx/ok").param("code", "w1"))
                .andExpect(status().isCreated())
                .andExpect(jsonPath("$.results.code").value("w1"));

        assertThat(rows("w1")).isEqualTo(1);
    }

    @Test
    void aRefusedWriteLeavesNothing() throws Exception {
        mvc.perform(post("/tx/refused").param("code", "w2"))
                .andExpect(status().isConflict())
                .andExpect(jsonPath("$.code").value("STATE_CONFLICT"));

        assertThat(rows("w2")).isZero();
    }

    @Test
    void aCrashedWriteLeavesNothing() throws Exception {
        mvc.perform(post("/tx/boom").param("code", "w3"))
                .andExpect(status().isInternalServerError());

        assertThat(rows("w3")).isZero();
    }
}
