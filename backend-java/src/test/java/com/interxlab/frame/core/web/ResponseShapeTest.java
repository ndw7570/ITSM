package com.interxlab.frame.core.web;

import static org.hamcrest.Matchers.contains;
import static org.hamcrest.Matchers.containsString;
import static org.hamcrest.Matchers.hasLength;
import static org.hamcrest.Matchers.not;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.delete;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.content;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.header;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

import jakarta.servlet.RequestDispatcher;

import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.servlet.AutoConfigureMockMvc;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.http.MediaType;
import org.springframework.test.web.servlet.MockMvc;

@SpringBootTest
@AutoConfigureMockMvc
class ResponseShapeTest {

    @Autowired
    MockMvc mvc;

    @Test
    void successIsEnveloped() throws Exception {
        mvc.perform(get("/probe/one"))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.success").value(true))
                .andExpect(jsonPath("$.code").value("OK"))
                .andExpect(jsonPath("$.code_no").value(20000))
                .andExpect(jsonPath("$.message").value(""))
                .andExpect(jsonPath("$.meta.count").value(1))
                .andExpect(jsonPath("$.results.id").value(1));
    }

    @Test
    void listsCountTheirRows() throws Exception {
        mvc.perform(get("/probe/many")).andExpect(jsonPath("$.meta.count").value(2));
    }

    @Test
    void createdUsesTheCreatedCode() throws Exception {
        mvc.perform(post("/probe/things").contentType(MediaType.APPLICATION_JSON).content("{\"item_title\":\"a\"}"))
                .andExpect(status().isCreated())
                .andExpect(jsonPath("$.code").value("CREATED"))
                .andExpect(jsonPath("$.code_no").value(20100));
    }

    @Test
    void errorsHaveTheErrorShape() throws Exception {
        mvc.perform(get("/probe/in-use").header(RequestIdFilter.HEADER, "abc-1"))
                .andExpect(status().isConflict())
                .andExpect(jsonPath("$.success").value(false))
                .andExpect(jsonPath("$.code").value("IN_USE"))
                .andExpect(jsonPath("$.code_no").value(40902))
                .andExpect(jsonPath("$.message").value("사용 중이라 할 수 없습니다."))
                .andExpect(jsonPath("$.errors").isArray())
                .andExpect(jsonPath("$.request_id").value("abc-1"))
                .andExpect(header().string(RequestIdFilter.HEADER, "abc-1"));
    }

    @Test
    void validationErrorsNameTheField() throws Exception {
        mvc.perform(post("/probe/things").contentType(MediaType.APPLICATION_JSON).content("{\"item_title\":\"\"}"))
                .andExpect(status().isBadRequest())
                .andExpect(jsonPath("$.code").value("VALIDATION_FAILED"))
                .andExpect(jsonPath("$.errors[*].field", contains("item_title")))
                .andExpect(jsonPath("$.errors[0].code").value("not_blank"));
    }

    @Test
    void brokenJsonIs400() throws Exception {
        mvc.perform(post("/probe/things").contentType(MediaType.APPLICATION_JSON).content("{"))
                .andExpect(status().isBadRequest())
                .andExpect(jsonPath("$.code").value("VALIDATION_FAILED"));
    }

    @Test
    void aBadPathIdIs404() throws Exception {
        mvc.perform(get("/probe/things/abc"))
                .andExpect(status().isNotFound())
                .andExpect(jsonPath("$.code").value("NOT_FOUND"));
    }

    @Test
    void aBadQueryValueIs400() throws Exception {
        mvc.perform(get("/probe/search").param("size", "x"))
                .andExpect(status().isBadRequest())
                .andExpect(jsonPath("$.code").value("INVALID_FILTER_VALUE"))
                .andExpect(jsonPath("$.errors[0].field").value("size"));
    }

    @Test
    void unknownRoutesAre404() throws Exception {
        mvc.perform(get("/nowhere"))
                .andExpect(status().isNotFound())
                .andExpect(jsonPath("$.code").value("NOT_FOUND"));
    }

    @Test
    void wrongMethodIs405() throws Exception {
        mvc.perform(delete("/probe/one"))
                .andExpect(status().isMethodNotAllowed())
                .andExpect(jsonPath("$.code").value("METHOD_NOT_ALLOWED"))
                .andExpect(header().string("Allow", containsString("GET")));
    }

    @Test
    void wrongMediaTypeIs415() throws Exception {
        mvc.perform(post("/probe/things").contentType(MediaType.TEXT_PLAIN).content("x"))
                .andExpect(status().isUnsupportedMediaType())
                .andExpect(jsonPath("$.code").value("UNSUPPORTED_MEDIA_TYPE"));
    }

    @Test
    void errorsAreJsonEvenWhenHtmlIsAsked() throws Exception {
        mvc.perform(get("/probe/in-use").accept(MediaType.TEXT_HTML))
                .andExpect(status().isConflict())
                .andExpect(content().contentTypeCompatibleWith(MediaType.APPLICATION_JSON))
                .andExpect(jsonPath("$.code").value("IN_USE"));
    }

    @Test
    void accessDeniedInsideAControllerIs403() throws Exception {
        mvc.perform(get("/probe/denied-inside"))
                .andExpect(status().isForbidden())
                .andExpect(jsonPath("$.code").value("PERMISSION_DENIED"));
    }

    @Test
    void aSpringStatusExceptionKeepsItsStatus() throws Exception {
        mvc.perform(get("/probe/status-conflict"))
                .andExpect(status().isConflict())
                .andExpect(jsonPath("$.code").value("STATE_CONFLICT"));
    }

    @Test
    void serverErrorsHideTheCause() throws Exception {
        mvc.perform(get("/probe/boom"))
                .andExpect(status().isInternalServerError())
                .andExpect(jsonPath("$.code").value("SERVER_ERROR"))
                .andExpect(content().string(not(containsString("secret"))));
    }

    @Test
    void anUnsafeRequestIdIsReplaced() throws Exception {
        mvc.perform(get("/probe/in-use").header(RequestIdFilter.HEADER, "<script>"))
                .andExpect(jsonPath("$.request_id", hasLength(32)));
    }

    @Test
    void theServletErrorPageUsesTheSameShape() throws Exception {
        mvc.perform(get("/error").requestAttr(RequestDispatcher.ERROR_STATUS_CODE, 404))
                .andExpect(status().isNotFound())
                .andExpect(jsonPath("$.code").value("NOT_FOUND"))
                .andExpect(jsonPath("$.success").value(false));
    }
}
