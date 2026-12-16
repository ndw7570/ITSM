package com.interxlab.frame.core.web;

import static org.assertj.core.api.Assertions.assertThat;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

import org.junit.jupiter.api.Nested;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.servlet.AutoConfigureMockMvc;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.test.web.servlet.MockMvc;

class ProxyHeadersTest {

    @Test
    void theClientIsTheAddressTheLastTrustedProxySaw() {
        String chain = "198.51.100.7, 203.0.113.9";

        assertThat(ProxyHeaders.clientOf(chain, "192.0.2.10", 1)).isEqualTo("203.0.113.9");
        assertThat(ProxyHeaders.clientOf(chain, "192.0.2.10", 2)).isEqualTo("198.51.100.7");
        assertThat(ProxyHeaders.clientOf(chain, "192.0.2.10", 5)).isEqualTo("198.51.100.7");
        assertThat(ProxyHeaders.clientOf(chain, "192.0.2.10", 0)).isEqualTo("192.0.2.10");
        assertThat(ProxyHeaders.clientOf(null, "192.0.2.10", 1)).isEqualTo("192.0.2.10");
        assertThat(ProxyHeaders.clientOf(" , ", "192.0.2.10", 1)).isEqualTo("192.0.2.10");
    }

    @Nested
    @SpringBootTest
    @AutoConfigureMockMvc
    class BehindOneProxy {

        @Autowired
        MockMvc mvc;

        @Test
        void aSpoofedLeftmostAddressIsIgnored() throws Exception {
            mvc.perform(get("/probe/client").with(r -> {
                        r.setRemoteAddr("192.0.2.10");
                        return r;
                    }).header(ProxyHeaders.FORWARDED_FOR, "198.51.100.7, 203.0.113.9"))
                    .andExpect(jsonPath("$.results.ip").value("203.0.113.9"));
        }

        @Test
        void theForwardedProtocolDecidesHttps() throws Exception {
            mvc.perform(get("/probe/client").header(ProxyHeaders.FORWARDED_PROTO, "https"))
                    .andExpect(jsonPath("$.results.secure").value(true));
            mvc.perform(get("/probe/client").header(ProxyHeaders.FORWARDED_PROTO, "http"))
                    .andExpect(jsonPath("$.results.secure").value(false));
        }
    }

    @Nested
    @SpringBootTest(properties = "frame.proxy.count=0")
    @AutoConfigureMockMvc
    class WithoutAProxy {

        @Autowired
        MockMvc mvc;

        @Test
        void forwardedHeadersAreNotTrusted() throws Exception {
            mvc.perform(get("/probe/client").with(r -> {
                        r.setRemoteAddr("192.0.2.10");
                        return r;
                    }).header(ProxyHeaders.FORWARDED_FOR, "203.0.113.9").header(ProxyHeaders.FORWARDED_PROTO, "https"))
                    .andExpect(jsonPath("$.results.ip").value("192.0.2.10"))
                    .andExpect(jsonPath("$.results.secure").value(false));
        }
    }

    @Nested
    @SpringBootTest(properties = "frame.security.https-redirect=true")
    @AutoConfigureMockMvc
    class RedirectBehindAProxy {

        @Autowired
        MockMvc mvc;

        @Test
        void httpsAtTheProxyIsNotRedirectedAgain() throws Exception {
            mvc.perform(get("/probe/client").header(ProxyHeaders.FORWARDED_PROTO, "https"))
                    .andExpect(status().isOk());
            mvc.perform(get("/probe/client").header(ProxyHeaders.FORWARDED_PROTO, "http"))
                    .andExpect(status().is3xxRedirection());
        }
    }
}
