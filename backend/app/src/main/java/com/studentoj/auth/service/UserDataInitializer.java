/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  org.slf4j.Logger
 *  org.slf4j.LoggerFactory
 *  org.springframework.boot.CommandLineRunner
 *  org.springframework.context.annotation.Profile
 *  org.springframework.core.annotation.Order
 *  org.springframework.security.crypto.password.PasswordEncoder
 *  org.springframework.stereotype.Component
 */
package com.studentoj.auth.service;

import com.studentoj.auth.entity.UserEntity;
import com.studentoj.auth.mapper.UserMapper;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.boot.CommandLineRunner;
import org.springframework.context.annotation.Profile;
import org.springframework.core.annotation.Order;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.stereotype.Component;

@Component
@Profile(value={"!test"})
@Order(value=1)
public class UserDataInitializer
implements CommandLineRunner {
    private static final Logger log = LoggerFactory.getLogger(UserDataInitializer.class);
    private static final String DEFAULT_PASSWORD = "123456";
    private final UserMapper userMapper;
    private final PasswordEncoder passwordEncoder;

    public UserDataInitializer(UserMapper userMapper, PasswordEncoder passwordEncoder) {
        this.userMapper = userMapper;
        this.passwordEncoder = passwordEncoder;
    }

    public void run(String ... args) {
        int updated = 0;
        for (UserEntity user : this.userMapper.selectList(null)) {
            if (user.getPasswordHash() != null && !user.getPasswordHash().isBlank()) continue;
            user.setPasswordHash(this.passwordEncoder.encode((CharSequence)DEFAULT_PASSWORD));
            this.userMapper.updateById(user);
            ++updated;
        }
        if (updated > 0) {
            log.info("BCrypt-initialized password hash for {} seed user(s) using default password.", (Object)updated);
        }
    }
}

