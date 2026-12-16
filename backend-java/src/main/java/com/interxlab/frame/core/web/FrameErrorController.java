package com.interxlab.frame.core.web;

import java.io.IOException;
import java.util.List;

import jakarta.servlet.RequestDispatcher;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;

import org.springframework.boot.web.servlet.error.ErrorController;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

import com.interxlab.frame.core.error.CoreCodes;
import com.interxlab.frame.core.error.ErrorCode;
import com.interxlab.frame.core.error.ErrorCodes;
import com.interxlab.frame.core.security.Public;

@Public
@RestController
public class FrameErrorController implements ErrorController {

    private final ErrorWriter writer;
    private final ErrorCodes codes;

    public FrameErrorController(ErrorWriter writer, ErrorCodes codes) {
        this.writer = writer;
        this.codes = codes;
    }

    @RequestMapping("/error")
    public void error(HttpServletRequest request, HttpServletResponse response) throws IOException {
        Object raw = request.getAttribute(RequestDispatcher.ERROR_STATUS_CODE);
        int status = raw instanceof Integer value && value >= 400 ? value : 500;
        ErrorCode code = codes.all().stream()
                .filter(c -> c.status() == status)
                .findFirst()
                .orElse(CoreCodes.SERVER_ERROR);
        writer.write(request, response, code, null, List.of());
    }
}
