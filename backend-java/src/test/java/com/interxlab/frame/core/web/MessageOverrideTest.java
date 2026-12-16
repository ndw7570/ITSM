package com.interxlab.frame.core.web;

import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;

import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.servlet.AutoConfigureMockMvc;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.test.web.servlet.MockMvc;

@SpringBootTest(properties = "spring.messages.basename=messages-probe")
@AutoConfigureMockMvc
class MessageOverrideTest {

    @Autowired
    MockMvc mvc;

    @Test
    void aMessageFileReplacesTheDefaultButNotTheCode() throws Exception {
        mvc.perform(get("/probe/in-use"))
                .andExpect(jsonPath("$.code").value("IN_USE"))
                .andExpect(jsonPath("$.code_no").value(40902))
                .andExpect(jsonPath("$.message").value("다른 곳에서 쓰고 있습니다."));
    }

    @Test
    void codesWithoutALineKeepTheirDefault() throws Exception {
        mvc.perform(get("/probe/things/abc"))
                .andExpect(jsonPath("$.message").value("찾는 대상이 없습니다."));
    }
}
