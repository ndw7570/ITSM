package com.interxlab.frame.users;

import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.request;

import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.servlet.AutoConfigureMockMvc;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.http.HttpHeaders;
import org.springframework.http.HttpMethod;
import org.springframework.http.MediaType;
import org.springframework.test.web.servlet.MockMvc;
import org.springframework.test.web.servlet.MvcResult;
import org.springframework.test.web.servlet.request.MockHttpServletRequestBuilder;
import org.springframework.transaction.annotation.Transactional;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.interxlab.frame.core.audit.AuditEntry;
import com.interxlab.frame.core.audit.AuditRepository;
import com.interxlab.frame.users.entity.Account;
import com.interxlab.frame.users.entity.Tier;
import com.interxlab.frame.users.repository.AccountRepository;

import jakarta.persistence.EntityManager;

@SpringBootTest
@AutoConfigureMockMvc
@Transactional
public abstract class AccountApiSupport {

    @Autowired
    protected MockMvc mvc;
    @Autowired
    protected TestAccounts testAccounts;
    @Autowired
    protected AccountRepository accounts;
    @Autowired
    protected AuditRepository audits;
    @Autowired
    protected ObjectMapper json;
    @Autowired
    protected EntityManager em;

    public record Res(int status, JsonNode body) {

        public String code() {
            return body.path("code").asText();
        }

        public String message() {
            return body.path("message").asText();
        }

        public JsonNode results() {
            return body.path("results");
        }
    }

    protected Account who(String name, Tier tier, String role) {
        return testAccounts.create(name, tier, role);
    }

    protected Account who(String name, Tier tier) {
        return who(name, tier, null);
    }

    protected Res call(HttpMethod method, String path, Account actor, Object body) throws Exception {
        return callWith(method, path, actor == null ? null : testAccounts.bearer(actor), body);
    }

    protected Res callWith(HttpMethod method, String path, String bearer, Object body) throws Exception {
        em.flush();
        em.clear();
        MockHttpServletRequestBuilder builder = request(method, path);
        if (bearer != null) {
            builder.header(HttpHeaders.AUTHORIZATION, bearer);
        }
        if (body != null) {
            builder.contentType(MediaType.APPLICATION_JSON).content(json.writeValueAsString(body));
        }
        MvcResult result = mvc.perform(builder).andReturn();
        String text = result.getResponse().getContentAsString(java.nio.charset.StandardCharsets.UTF_8);
        JsonNode node = text.isEmpty() ? json.createObjectNode() : json.readTree(text);
        return new Res(result.getResponse().getStatus(), node);
    }

    protected Account reload(Account account) {
        em.flush();
        em.clear();
        return accounts.findById(account.getId()).orElseThrow();
    }

    protected java.util.List<AuditEntry> auditsOf(String action) {
        em.flush();
        return audits.findAll(org.springframework.data.domain.Sort.by("id")).stream()
                .filter(e -> e.getAction().equals(action)).toList();
    }
}
