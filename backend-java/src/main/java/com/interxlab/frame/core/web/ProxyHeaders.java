package com.interxlab.frame.core.web;

import java.io.IOException;
import java.util.Arrays;
import java.util.List;

import jakarta.servlet.FilterChain;
import jakarta.servlet.ServletException;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletRequestWrapper;
import jakarta.servlet.http.HttpServletResponse;

import org.springframework.core.Ordered;
import org.springframework.core.annotation.Order;
import org.springframework.stereotype.Component;
import org.springframework.web.filter.OncePerRequestFilter;

import com.interxlab.frame.config.FrameProperties;

@Component
@Order(Ordered.HIGHEST_PRECEDENCE + 1)
public class ProxyHeaders extends OncePerRequestFilter {

    public static final String FORWARDED_FOR = "X-Forwarded-For";
    public static final String FORWARDED_PROTO = "X-Forwarded-Proto";

    private final int proxies;

    public ProxyHeaders(FrameProperties properties) {
        this.proxies = properties.proxy().count();
    }

    @Override
    protected void doFilterInternal(HttpServletRequest request, HttpServletResponse response, FilterChain chain)
            throws ServletException, IOException {
        chain.doFilter(proxies == 0 ? request : new Behind(request, proxies), response);
    }

    public static String clientOf(String forwardedFor, String remoteAddr, int proxies) {
        if (proxies == 0 || forwardedFor == null || forwardedFor.isBlank()) {
            return remoteAddr;
        }
        List<String> hops = Arrays.stream(forwardedFor.split(",")).map(String::strip).filter(h -> !h.isEmpty()).toList();
        if (hops.isEmpty()) {
            return remoteAddr;
        }
        return hops.get(hops.size() - Math.min(proxies, hops.size()));
    }

    private static final class Behind extends HttpServletRequestWrapper {

        private final String client;
        private final boolean https;

        Behind(HttpServletRequest request, int proxies) {
            super(request);
            this.client = clientOf(request.getHeader(FORWARDED_FOR), request.getRemoteAddr(), proxies);
            String proto = request.getHeader(FORWARDED_PROTO);
            this.https = proto == null ? request.isSecure() : "https".equalsIgnoreCase(proto.strip());
        }

        @Override
        public String getRemoteAddr() {
            return client;
        }

        @Override
        public String getRemoteHost() {
            return client;
        }

        @Override
        public boolean isSecure() {
            return https;
        }

        @Override
        public String getScheme() {
            return https ? "https" : "http";
        }
    }
}
