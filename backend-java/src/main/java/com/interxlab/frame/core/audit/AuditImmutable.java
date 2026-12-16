package com.interxlab.frame.core.audit;

public class AuditImmutable extends RuntimeException {

    public AuditImmutable(String message) {
        super(message);
    }
}
