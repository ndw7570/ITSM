package com.interxlab.frame.config;

import org.springframework.context.annotation.Configuration;
import org.springframework.web.servlet.config.annotation.InterceptorRegistry;
import org.springframework.web.servlet.config.annotation.WebMvcConfigurer;

import com.interxlab.frame.core.security.RateLimitGate;
import com.interxlab.frame.core.security.RoleGuard;
import com.interxlab.frame.users.security.SystemAdminReadOnly;
import com.interxlab.frame.users.security.TempPasswordGate;

@Configuration
public class WebConfig implements WebMvcConfigurer {

    private final SystemAdminReadOnly systemAdminReadOnly;
    private final TempPasswordGate tempPasswordGate;
    private final RoleGuard roleGuard;
    private final RateLimitGate rateLimitGate;

    public WebConfig(SystemAdminReadOnly systemAdminReadOnly, TempPasswordGate tempPasswordGate, RoleGuard roleGuard,
                     RateLimitGate rateLimitGate) {
        this.systemAdminReadOnly = systemAdminReadOnly;
        this.tempPasswordGate = tempPasswordGate;
        this.roleGuard = roleGuard;
        this.rateLimitGate = rateLimitGate;
    }

    @Override
    public void addInterceptors(InterceptorRegistry registry) {
        registry.addInterceptor(systemAdminReadOnly);
        registry.addInterceptor(tempPasswordGate);
        registry.addInterceptor(roleGuard);
        registry.addInterceptor(rateLimitGate);
    }
}
