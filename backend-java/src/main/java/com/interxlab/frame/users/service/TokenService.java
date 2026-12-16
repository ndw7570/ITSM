package com.interxlab.frame.users.service;

import java.time.Instant;
import java.util.UUID;

import org.springframework.security.oauth2.jose.jws.MacAlgorithm;
import org.springframework.security.oauth2.jwt.JwsHeader;
import org.springframework.security.oauth2.jwt.JwtClaimsSet;
import org.springframework.security.oauth2.jwt.JwtEncoder;
import org.springframework.security.oauth2.jwt.JwtEncoderParameters;
import org.springframework.stereotype.Service;

import com.interxlab.frame.config.FrameProperties;
import com.interxlab.frame.users.entity.Account;

@Service
public class TokenService {

    public static final String TYPE = "typ";
    public static final String VERSION = "ver";
    public static final String ACCESS = "access";
    public static final String REFRESH = "refresh";

    private final JwtEncoder encoder;
    private final FrameProperties properties;

    public TokenService(JwtEncoder encoder, FrameProperties properties) {
        this.encoder = encoder;
        this.properties = properties;
    }

    public record Tokens(String access, String refresh) {
    }

    public Tokens issue(Account account) {
        return new Tokens(encode(account, ACCESS), encode(account, REFRESH));
    }

    private String encode(Account account, String type) {
        Instant now = Instant.now();
        Instant expires = now.plus(ACCESS.equals(type) ? properties.jwt().accessTtl() : properties.jwt().refreshTtl());
        JwtClaimsSet claims = JwtClaimsSet.builder()
                .subject(String.valueOf(account.getId()))
                .issuedAt(now)
                .expiresAt(expires)
                .id(UUID.randomUUID().toString())
                .claim(TYPE, type)
                .claim(VERSION, account.getTokenVersion())
                .build();
        JwsHeader header = JwsHeader.with(MacAlgorithm.HS256).build();
        return encoder.encode(JwtEncoderParameters.from(header, claims)).getTokenValue();
    }
}
