package com.interxlab.frame.core.security;

import java.util.Map;

import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

@RestController
@AllowedRoles({"role_b"})
@RequestMapping("/guard-class")
class ClassLevelGuardProbeController {

    @GetMapping("/inherited")
    Map<String, Object> inherited() {
        return Map.of("ok", true);
    }

    @AllowedRoles({"role_c"})
    @GetMapping("/overridden")
    Map<String, Object> overridden() {
        return Map.of("ok", true);
    }
}
