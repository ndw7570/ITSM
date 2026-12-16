package com.interxlab.frame.users.dto;

public record PasswordChangeBody(String currentPassword, String newPassword) {
}
