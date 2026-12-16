package com.interxlab.frame.businessprobe;

import java.util.Map;

import org.springframework.web.bind.annotation.DeleteMapping;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PatchMapping;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.PutMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

import com.interxlab.frame.core.security.AllowedRoles;

@RestController
@RequestMapping("/api/business")
@AllowedRoles({"role_a"})
class BusinessProbeController {

    @GetMapping
    Map<String, Object> read() {
        return Map.of("ok", true);
    }

    @PostMapping
    Map<String, Object> write() {
        return Map.of("ok", true);
    }

    @PatchMapping("/1")
    Map<String, Object> patch() {
        return Map.of("ok", true);
    }

    @PutMapping("/1")
    Map<String, Object> put() {
        return Map.of("ok", true);
    }

    @DeleteMapping("/1")
    Map<String, Object> delete() {
        return Map.of("ok", true);
    }
}
