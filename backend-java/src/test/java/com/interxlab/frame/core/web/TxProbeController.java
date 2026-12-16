package com.interxlab.frame.core.web;

import java.util.Map;

import org.springframework.http.HttpStatus;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.ResponseStatus;
import org.springframework.web.bind.annotation.RestController;

import com.interxlab.frame.core.error.CoreCodes;
import com.interxlab.frame.core.error.FrameException;
import com.interxlab.frame.core.security.Public;
import com.interxlab.frame.sample.entity.Category;
import com.interxlab.frame.sample.repository.CategoryRepository;

@Public
@RestController
@RequestMapping("/tx")
class TxProbeController {

    private final CategoryRepository categories;

    TxProbeController(CategoryRepository categories) {
        this.categories = categories;
    }

    @PostMapping("/ok")
    @ResponseStatus(HttpStatus.CREATED)
    Map<String, Object> ok(@RequestParam String code) {
        categories.save(new Category(code, "쓰기"));
        return Map.of("code", code);
    }

    @PostMapping("/refused")
    Map<String, Object> refused(@RequestParam String code) {
        categories.save(new Category(code, "쓰기"));
        throw new FrameException(CoreCodes.STATE_CONFLICT);
    }

    @PostMapping("/boom")
    Map<String, Object> boom(@RequestParam String code) {
        categories.save(new Category(code, "쓰기"));
        throw new IllegalStateException("터짐");
    }
}
