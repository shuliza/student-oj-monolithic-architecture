/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  jakarta.servlet.http.HttpServletRequest
 *  org.springframework.http.ResponseEntity
 *  org.springframework.web.bind.annotation.GetMapping
 *  org.springframework.web.bind.annotation.PostMapping
 *  org.springframework.web.bind.annotation.PutMapping
 *  org.springframework.web.bind.annotation.RequestBody
 *  org.springframework.web.bind.annotation.RequestMapping
 *  org.springframework.web.bind.annotation.RestController
 */
package com.studentoj.auth.controller;

import com.studentoj.auth.dto.ChangePasswordRequest;
import com.studentoj.auth.dto.LoginRequest;
import com.studentoj.auth.dto.LoginResponse;
import com.studentoj.auth.dto.UpdateProfileRequest;
import com.studentoj.auth.service.AuthService;
import jakarta.servlet.http.HttpServletRequest;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.PutMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

@RestController
@RequestMapping(value={"/api/auth"})
public class AuthController {
    private final AuthService authService;

    public AuthController(AuthService authService) {
        this.authService = authService;
    }

    @PostMapping(value={"/login"})
    public LoginResponse login(@RequestBody LoginRequest request) {
        return this.authService.login(request);
    }

    @PostMapping(value={"/logout"})
    public void logout(HttpServletRequest request) {
        this.authService.logout(this.extractToken(request));
    }

    @GetMapping(value={"/me"})
    public LoginResponse me(HttpServletRequest request) {
        return this.authService.me(this.extractToken(request));
    }

    @PostMapping(value={"/password"})
    public void changePassword(HttpServletRequest request, @RequestBody ChangePasswordRequest body) {
        this.authService.changePassword(this.extractToken(request), body);
    }

    @PutMapping(value={"/profile"})
    public LoginResponse updateProfile(HttpServletRequest request, @RequestBody UpdateProfileRequest body) {
        return this.authService.updateProfile(this.extractToken(request), body);
    }

    @GetMapping(value={"/introspect"})
    public ResponseEntity<Void> introspect(HttpServletRequest request) {
        LoginResponse user = this.authService.me(this.extractToken(request));
        return ResponseEntity.noContent().header("X-Auth-User-Id", new String[]{String.valueOf(user.userId())}).header("X-Auth-Username", new String[]{user.username()}).header("X-Auth-User-Role", new String[]{user.role()}).header("Cache-Control", new String[]{"no-store"}).build();
    }

    private String extractToken(HttpServletRequest request) {
        String header = request.getHeader("Authorization");
        if (header == null) {
            return null;
        }
        if (header.startsWith("Bearer ")) {
            return header.substring(7).trim();
        }
        return header.trim();
    }
}

