package com.interxlab.frame.users.dto;

public record PasswordChangedView(boolean mustChangePassword, String access, String refresh) {
}
