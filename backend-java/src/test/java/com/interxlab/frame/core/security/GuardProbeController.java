package com.interxlab.frame.core.security;

import java.util.Map;

import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

@RestController
@RequestMapping("/guard")
class GuardProbeController {

    @GetMapping("/undeclared")
    Map<String, Object> undeclared() {
        return Map.of("ok", true);
    }

    @AllowedRoles({})
    @GetMapping("/no-one")
    Map<String, Object> noOne() {
        return Map.of("ok", true);
    }

    @AllowedRoles({"role_a"})
    @GetMapping("/role-a")
    Map<String, Object> roleA() {
        return Map.of("ok", true);
    }
}
