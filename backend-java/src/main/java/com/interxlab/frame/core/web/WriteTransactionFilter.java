package com.interxlab.frame.core.web;

import java.io.IOException;
import java.util.List;
import java.util.Set;

import jakarta.servlet.FilterChain;
import jakarta.servlet.ServletException;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.stereotype.Component;
import org.springframework.transaction.TransactionException;
import org.springframework.transaction.support.TransactionTemplate;
import org.springframework.web.filter.OncePerRequestFilter;
import org.springframework.web.util.ContentCachingResponseWrapper;

import com.interxlab.frame.core.error.CoreCodes;

@Component
public class WriteTransactionFilter extends OncePerRequestFilter {

    private static final Logger log = LoggerFactory.getLogger(WriteTransactionFilter.class);
    private static final Set<String> READ_METHODS = Set.of("GET", "HEAD", "OPTIONS");

    private final TransactionTemplate transactions;
    private final ErrorWriter errors;

    public WriteTransactionFilter(TransactionTemplate transactions, ErrorWriter errors) {
        this.transactions = transactions;
        this.errors = errors;
    }

    @Override
    protected boolean shouldNotFilter(HttpServletRequest request) {
        return READ_METHODS.contains(request.getMethod());
    }

    @Override
    protected void doFilterInternal(HttpServletRequest request, HttpServletResponse response, FilterChain chain)
            throws ServletException, IOException {
        ContentCachingResponseWrapper buffered = new ContentCachingResponseWrapper(response);
        try {
            transactions.executeWithoutResult(status -> {
                try {
                    chain.doFilter(request, buffered);
                } catch (IOException | ServletException ex) {
                    throw new FilterFailure(ex);
                }
                if (buffered.getStatus() >= 400) {
                    status.setRollbackOnly();
                }
            });
        } catch (FilterFailure failure) {
            throw failure.unwrap();
        } catch (TransactionException ex) {
            log.error("쓰기 요청을 확정하지 못했습니다 request_id={}", RequestIdFilter.of(request), ex);
            buffered.resetBuffer();
            errors.write(request, buffered, CoreCodes.SERVER_ERROR, null, List.of());
        }
        buffered.copyBodyToResponse();
    }

    private static final class FilterFailure extends RuntimeException {

        FilterFailure(Exception cause) {
            super(cause);
        }

        ServletException unwrap() throws IOException {
            if (getCause() instanceof IOException io) {
                throw io;
            }
            return (ServletException) getCause();
        }
    }
}
