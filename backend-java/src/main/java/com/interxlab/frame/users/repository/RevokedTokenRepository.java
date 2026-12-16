package com.interxlab.frame.users.repository;

import org.springframework.data.jpa.repository.JpaRepository;

import com.interxlab.frame.users.entity.RevokedToken;

public interface RevokedTokenRepository extends JpaRepository<RevokedToken, String> {
}
