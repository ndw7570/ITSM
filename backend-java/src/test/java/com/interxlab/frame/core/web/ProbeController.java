package com.interxlab.frame.core.web;

import java.util.List;
import java.util.Map;

import jakarta.validation.Valid;
import jakarta.validation.constraints.NotBlank;

import org.springframework.http.HttpStatus;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.ResponseStatus;
import org.springframework.web.bind.annotation.RestController;

import com.interxlab.frame.core.error.CoreCodes;
import com.interxlab.frame.core.error.FrameException;
import com.interxlab.frame.core.security.Public;

@Public
@RestController
@RequestMapping("/probe")
class ProbeController {

    record NewThing(@NotBlank String itemTitle) {
    }

    @GetMapping("/one")
    Map<String, Object> one() {
        return Map.of("id", 1);
    }

    @GetMapping("/many")
    List<Map<String, Object>> many() {
        return List.of(Map.of("id", 1), Map.of("id", 2));
    }

    @PostMapping("/things")
    @ResponseStatus(HttpStatus.CREATED)
    Map<String, Object> create(@Valid @RequestBody NewThing thing) {
        return Map.of("item_title", thing.itemTitle());
    }

    @GetMapping("/things/{id}")
    Map<String, Object> thing(@PathVariable Long id) {
        return Map.of("id", id);
    }

    @GetMapping("/search")
    Map<String, Object> search(@RequestParam Integer size) {
        return Map.of("size", size);
    }

    @GetMapping("/in-use")
    Map<String, Object> inUse() {
        throw new FrameException(CoreCodes.IN_USE);
    }

    @GetMapping("/denied-inside")
    Map<String, Object> deniedInside() {
        throw new org.springframework.security.access.AccessDeniedException("x");
    }

    @GetMapping("/status-conflict")
    Map<String, Object> statusConflict() {
        throw new org.springframework.web.server.ResponseStatusException(HttpStatus.CONFLICT);
    }

    @GetMapping("/boom")
    Map<String, Object> boom() {
        throw new IllegalStateException("db password=secret");
    }
}
