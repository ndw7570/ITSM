package com.interxlab.frame.core.web;

import org.springframework.context.MessageSource;
import org.springframework.context.i18n.LocaleContextHolder;
import org.springframework.stereotype.Component;

import com.interxlab.frame.core.error.ErrorCode;

@Component
public class Messages {

    private final MessageSource source;

    public Messages(MessageSource source) {
        this.source = source;
    }

    public String of(ErrorCode code) {
        return source.getMessage(code.messageKey(), null, code.defaultMessage(), LocaleContextHolder.getLocale());
    }
}
