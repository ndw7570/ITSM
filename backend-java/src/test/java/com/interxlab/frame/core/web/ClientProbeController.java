package com.interxlab.frame.core.web;

import java.util.Map;

import jakarta.servlet.http.HttpServletRequest;

import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RestController;

import com.interxlab.frame.core.security.Public;

@RestController
class ClientProbeController {

    @Public
    @GetMapping("/probe/client")
    Map<String, Object> client(HttpServletRequest request) {
        return Map.of("ip", request.getRemoteAddr(), "secure", request.isSecure());
    }
}
