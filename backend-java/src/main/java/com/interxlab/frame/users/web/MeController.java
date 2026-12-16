package com.interxlab.frame.users.web;

import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

import com.interxlab.frame.core.error.CoreCodes;
import com.interxlab.frame.core.error.FrameException;
import com.interxlab.frame.core.security.SignedIn;
import com.interxlab.frame.users.dto.MeView;
import com.interxlab.frame.users.dto.PasswordChangeBody;
import com.interxlab.frame.users.dto.PasswordChangedView;
import com.interxlab.frame.users.repository.AccountRepository;
import com.interxlab.frame.users.security.CurrentUser;
import com.interxlab.frame.users.security.OpenWithTempPassword;
import com.interxlab.frame.users.service.AuthService;
import com.interxlab.frame.users.service.RoleRules;
import com.interxlab.frame.users.service.TokenService;

@RestController
@RequestMapping("/users")
@SignedIn
@OpenWithTempPassword
public class MeController {

    private final AccountRepository accounts;
    private final RoleRules roles;
    private final AuthService auth;

    public MeController(AccountRepository accounts, RoleRules roles, AuthService auth) {
        this.accounts = accounts;
        this.roles = roles;
        this.auth = auth;
    }

    @GetMapping("/me")
    public MeView me() {
        CurrentUser user = CurrentUser.require();
        return accounts.findById(user.id())
                .map(account -> MeView.of(account, roles.grantable(user)))
                .orElseThrow(() -> new FrameException(CoreCodes.NOT_FOUND));
    }

    @PostMapping("/password")
    public PasswordChangedView changePassword(@RequestBody PasswordChangeBody body) {
        TokenService.Tokens tokens = auth.changePassword(CurrentUser.require(), body.currentPassword(), body.newPassword());
        return new PasswordChangedView(false, tokens.access(), tokens.refresh());
    }
}
