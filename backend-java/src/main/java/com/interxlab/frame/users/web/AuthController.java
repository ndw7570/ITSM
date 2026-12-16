package com.interxlab.frame.users.web;

import java.util.Map;

import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

import com.interxlab.frame.core.security.Public;
import com.interxlab.frame.core.security.RateLimited;
import com.interxlab.frame.core.security.SignedIn;
import com.interxlab.frame.users.dto.LoginBody;
import com.interxlab.frame.users.dto.RefreshBody;
import com.interxlab.frame.users.dto.TokensView;
import com.interxlab.frame.users.dto.VerifyBody;
import com.interxlab.frame.users.security.CurrentUser;
import com.interxlab.frame.users.security.OpenWithTempPassword;
import com.interxlab.frame.users.service.AuthService;
import com.interxlab.frame.users.service.TokenService;

@RestController
@RequestMapping("/users/auth")
public class AuthController {

    private final AuthService auth;

    public AuthController(AuthService auth) {
        this.auth = auth;
    }

    @Public
    @RateLimited(RateLimited.LOGIN)
    @PostMapping("/login")
    public TokensView login(@RequestBody LoginBody body) {
        return view(auth.login(body.username(), body.password()));
    }

    @Public
    @PostMapping("/refresh")
    public TokensView refresh(@RequestBody RefreshBody body) {
        return view(auth.refresh(body.refresh()));
    }

    @Public
    @PostMapping("/verify")
    public Map<String, Object> verify(@RequestBody VerifyBody body) {
        auth.verify(body.token());
        return Map.of();
    }

    @SignedIn
    @OpenWithTempPassword
    @PostMapping("/logout")
    public Map<String, Object> logout(@RequestBody RefreshBody body) {
        auth.logout(CurrentUser.require(), body.refresh());
        return Map.of("logged_out", true);
    }

    private static TokensView view(TokenService.Tokens tokens) {
        return new TokensView(tokens.access(), tokens.refresh());
    }
}
