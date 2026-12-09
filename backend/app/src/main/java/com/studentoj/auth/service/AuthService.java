/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.baomidou.mybatisplus.core.conditions.Wrapper
 *  com.baomidou.mybatisplus.core.conditions.query.QueryWrapper
 *  org.springframework.http.HttpStatus
 *  org.springframework.http.HttpStatusCode
 *  org.springframework.security.crypto.password.PasswordEncoder
 *  org.springframework.stereotype.Service
 *  org.springframework.web.server.ResponseStatusException
 */
package com.studentoj.auth.service;

import com.baomidou.mybatisplus.core.conditions.Wrapper;
import com.baomidou.mybatisplus.core.conditions.query.QueryWrapper;
import com.studentoj.auth.dto.ChangePasswordRequest;
import com.studentoj.auth.dto.LoginRequest;
import com.studentoj.auth.dto.LoginResponse;
import com.studentoj.auth.dto.UpdateProfileRequest;
import com.studentoj.auth.entity.UserEntity;
import com.studentoj.auth.mapper.UserMapper;
import com.studentoj.auth.service.TokenStore;
import java.util.List;
import org.springframework.http.HttpStatus;
import org.springframework.http.HttpStatusCode;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.stereotype.Service;
import org.springframework.web.server.ResponseStatusException;

@Service
public class AuthService {
    private static final String DEFAULT_GROUP_NAME = "defaults";
    private final UserMapper userMapper;
    private final PasswordEncoder passwordEncoder;
    private final TokenStore tokenStore;

    public AuthService(UserMapper userMapper, PasswordEncoder passwordEncoder, TokenStore tokenStore) {
        this.userMapper = userMapper;
        this.passwordEncoder = passwordEncoder;
        this.tokenStore = tokenStore;
    }

    public LoginResponse login(LoginRequest request) {
        if (request == null || request.username() == null || request.password() == null) {
            throw new ResponseStatusException((HttpStatusCode)HttpStatus.BAD_REQUEST, "\u7528\u6237\u540d\u548c\u5bc6\u7801\u4e0d\u80fd\u4e3a\u7a7a");
        }
        String identity = request.username().trim();
        if (identity.isEmpty()) {
            throw new ResponseStatusException((HttpStatusCode)HttpStatus.BAD_REQUEST, "\u7528\u6237\u540d\u6216\u5b66\u53f7\u4e0d\u80fd\u4e3a\u7a7a");
        }
        String requestedRole = request.role() == null ? "" : request.role().trim().toUpperCase();
        UserEntity user = (UserEntity)this.userMapper.selectOne((Wrapper)new QueryWrapper().eq((Object)"username", (Object)identity));
        if (user == null && !"TEACHER".equals(requestedRole)) {
            List matches = this.userMapper.selectList((Wrapper)((QueryWrapper)((QueryWrapper)new QueryWrapper().eq((Object)"student_no", (Object)identity)).eq((Object)"role", (Object)"STUDENT")).ne((Object)"student_no", (Object)""));
            if (matches.size() > 1) {
                throw new ResponseStatusException((HttpStatusCode)HttpStatus.UNAUTHORIZED, "\u5b66\u53f7\u5bf9\u5e94\u591a\u4e2a\u8d26\u53f7\uff0c\u8bf7\u8054\u7cfb\u6559\u5e08\u5904\u7406");
            }
            UserEntity userEntity = user = matches.isEmpty() ? null : (UserEntity)matches.get(0);
        }
        if (user == null) {
            throw new ResponseStatusException((HttpStatusCode)HttpStatus.UNAUTHORIZED, "\u7528\u6237\u4e0d\u5b58\u5728");
        }
        if ("DISABLED".equalsIgnoreCase(user.getStatus())) {
            throw new ResponseStatusException((HttpStatusCode)HttpStatus.FORBIDDEN, "\u8d26\u53f7\u5df2\u88ab\u7981\u7528");
        }
        if (!this.passwordEncoder.matches((CharSequence)request.password(), user.getPasswordHash())) {
            throw new ResponseStatusException((HttpStatusCode)HttpStatus.UNAUTHORIZED, "\u5bc6\u7801\u9519\u8bef");
        }
        if (request.role() != null && !request.role().isBlank() && !user.getRole().equalsIgnoreCase(request.role())) {
            throw new ResponseStatusException((HttpStatusCode)HttpStatus.FORBIDDEN, "\u5f53\u524d\u8d26\u53f7\u8eab\u4efd\u4e3a " + user.getRole() + "\uff0c\u65e0\u6cd5\u4ee5 " + request.role() + " \u8eab\u4efd\u767b\u5f55");
        }
        LoginResponse payload = this.toResponse(null, user);
        String token = this.tokenStore.issue(payload);
        return this.toResponse(token, user);
    }

    public LoginResponse me(String token) {
        LoginResponse cached = this.tokenStore.resolve(token);
        if (cached == null) {
            throw new ResponseStatusException((HttpStatusCode)HttpStatus.UNAUTHORIZED, "\u4f1a\u8bdd\u5df2\u8fc7\u671f");
        }
        return cached;
    }

    public void logout(String token) {
        this.tokenStore.revoke(token);
    }

    public void changePassword(String token, ChangePasswordRequest request) {
        LoginResponse session = this.me(token);
        if (request == null || request.oldPassword() == null || request.newPassword() == null) {
            throw new ResponseStatusException((HttpStatusCode)HttpStatus.BAD_REQUEST, "\u65e7\u5bc6\u7801\u548c\u65b0\u5bc6\u7801\u4e0d\u80fd\u4e3a\u7a7a");
        }
        if (request.newPassword().trim().length() < 6) {
            throw new ResponseStatusException((HttpStatusCode)HttpStatus.BAD_REQUEST, "\u65b0\u5bc6\u7801\u957f\u5ea6\u81f3\u5c11 6 \u4f4d");
        }
        UserEntity user = (UserEntity)this.userMapper.selectById(session.userId());
        if (user == null) {
            throw new ResponseStatusException((HttpStatusCode)HttpStatus.UNAUTHORIZED, "\u7528\u6237\u4e0d\u5b58\u5728");
        }
        if (!this.passwordEncoder.matches((CharSequence)request.oldPassword(), user.getPasswordHash())) {
            throw new ResponseStatusException((HttpStatusCode)HttpStatus.BAD_REQUEST, "\u539f\u5bc6\u7801\u9519\u8bef");
        }
        user.setPasswordHash(this.passwordEncoder.encode((CharSequence)request.newPassword().trim()));
        this.userMapper.updateById(user);
    }

    public LoginResponse updateProfile(String token, UpdateProfileRequest request) {
        LoginResponse session = this.me(token);
        UserEntity user = (UserEntity)this.userMapper.selectById(session.userId());
        if (user == null) {
            throw new ResponseStatusException((HttpStatusCode)HttpStatus.UNAUTHORIZED, "\u7528\u6237\u4e0d\u5b58\u5728");
        }
        if (request != null) {
            if (request.realName() != null && !request.realName().isBlank()) {
                user.setRealName(request.realName().trim());
            }
            if (request.email() != null) {
                user.setEmail(request.email().trim());
            }
        }
        this.userMapper.updateById(user);
        LoginResponse refreshed = this.toResponse(session.token(), user);
        this.tokenStore.update(token, refreshed);
        return refreshed;
    }

    private LoginResponse toResponse(String token, UserEntity user) {
        String groupName;
        String string = groupName = user.getGroupId() == null ? DEFAULT_GROUP_NAME : this.userMapper.selectGroupName(user.getGroupId());
        if (groupName == null || groupName.isBlank()) {
            groupName = DEFAULT_GROUP_NAME;
        }
        return new LoginResponse(token, user.getId(), user.getUsername(), user.getRole(), user.getRealName(), user.getStudentNo(), user.getEmail(), groupName, user.getStatus());
    }
}

