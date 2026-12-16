package com.interxlab.frame.users.web;

import java.util.List;
import java.util.Map;

import org.springframework.http.HttpStatus;
import org.springframework.web.bind.annotation.DeleteMapping;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PatchMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.ResponseStatus;
import org.springframework.web.bind.annotation.RestController;

import com.interxlab.frame.core.security.SignedIn;
import com.interxlab.frame.core.web.EnvelopeAdvice;
import com.interxlab.frame.core.web.SuccessBody;
import com.interxlab.frame.users.dto.AccountCreateBody;
import com.interxlab.frame.users.dto.AccountView;
import com.interxlab.frame.users.dto.ActiveBody;
import com.interxlab.frame.users.dto.IssuedView;
import com.interxlab.frame.users.dto.ResetView;
import com.interxlab.frame.users.dto.TierBody;
import com.interxlab.frame.users.security.CurrentUser;
import com.interxlab.frame.users.service.AccountService;
import com.interxlab.frame.users.service.PasswordPolicy;

@RestController
@RequestMapping("/users/accounts")
@SignedIn
public class AccountController {

    private final AccountService service;

    public AccountController(AccountService service) {
        this.service = service;
    }

    @GetMapping
    public List<AccountView> list() {
        return service.list(CurrentUser.require()).stream().map(AccountView::of).toList();
    }

    @PostMapping
    @ResponseStatus(HttpStatus.CREATED)
    public IssuedView create(@RequestBody AccountCreateBody body) {
        AccountService.Issued issued = service.create(CurrentUser.require(), body.loginId(), body.role());
        return IssuedView.of(issued.account(), issued.tempPassword());
    }

    @PatchMapping("/{id}/role")
    public AccountView assignRole(@PathVariable long id, @RequestBody Map<String, Object> body) {
        return AccountView.of(service.assignRole(CurrentUser.require(), id, body));
    }

    @PatchMapping("/{id}/tier")
    public AccountView assignTier(@PathVariable long id, @RequestBody TierBody body) {
        return AccountView.of(service.assignTier(CurrentUser.require(), id, body.tier()));
    }

    @PatchMapping("/{id}/active")
    public AccountView setActive(@PathVariable long id, @RequestBody ActiveBody body) {
        return AccountView.of(service.setActive(CurrentUser.require(), id, body.isActive(), body.reason()));
    }

    @DeleteMapping("/{id}")
    public SuccessBody delete(@PathVariable long id) {
        service.delete(CurrentUser.require(), id);
        return EnvelopeAdvice.envelope(Map.of("id", id, "anonymized", true), 200, "계정을 잠그고 개인정보를 지웠습니다.");
    }

    @PostMapping("/{id}/password/reset")
    public ResetView resetPassword(@PathVariable long id) {
        AccountService.Issued issued = service.resetPassword(CurrentUser.require(), id);
        return new ResetView(issued.account().getUsername(), issued.tempPassword(), PasswordPolicy.TEMP_DAYS);
    }
}
