package com.studentoj.auth.service;

import com.baomidou.mybatisplus.core.conditions.query.QueryWrapper;
import com.studentoj.auth.dto.ChangePasswordRequest;
import com.studentoj.auth.dto.LoginRequest;
import com.studentoj.auth.dto.LoginResponse;
import com.studentoj.auth.dto.UpdateProfileRequest;
import com.studentoj.auth.entity.UserEntity;
import com.studentoj.auth.mapper.UserMapper;
import org.springframework.http.HttpStatus;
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
            throw new ResponseStatusException(HttpStatus.BAD_REQUEST, "用户名和密码不能为空");
        }

        String identity = request.username().trim();
        if (identity.isEmpty()) {
            throw new ResponseStatusException(HttpStatus.BAD_REQUEST, "用户名或学号不能为空");
        }

        // Teachers must always use their account name. Students may use either
        // the account name or the student number. Resolve the username first so
        // an accidentally duplicated/blank student_no can never make login
        // ambiguous for an existing account.
        String requestedRole = request.role() == null ? "" : request.role().trim().toUpperCase();
        UserEntity user = userMapper.selectOne(new QueryWrapper<UserEntity>().eq("username", identity));
        if (user == null && !"TEACHER".equals(requestedRole)) {
            var matches = userMapper.selectList(new QueryWrapper<UserEntity>()
                    .eq("student_no", identity)
                    .eq("role", "STUDENT")
                    .ne("student_no", ""));
            if (matches.size() > 1) {
                throw new ResponseStatusException(HttpStatus.UNAUTHORIZED, "学号对应多个账号，请联系教师处理");
            }
            user = matches.isEmpty() ? null : matches.get(0);
        }
        if (user == null) {
            throw new ResponseStatusException(HttpStatus.UNAUTHORIZED, "用户不存在");
        }
        if ("DISABLED".equalsIgnoreCase(user.getStatus())) {
            throw new ResponseStatusException(HttpStatus.FORBIDDEN, "账号已被禁用");
        }
        if (!passwordEncoder.matches(request.password(), user.getPasswordHash())) {
            throw new ResponseStatusException(HttpStatus.UNAUTHORIZED, "密码错误");
        }
        if (request.role() != null && !request.role().isBlank() && !user.getRole().equalsIgnoreCase(request.role())) {
            throw new ResponseStatusException(HttpStatus.FORBIDDEN,
                    "当前账号身份为 " + user.getRole() + "，无法以 " + request.role() + " 身份登录");
        }

        LoginResponse payload = toResponse(null, user);
        String token = tokenStore.issue(payload);
        return toResponse(token, user);
    }

    public LoginResponse me(String token) {
        LoginResponse cached = tokenStore.resolve(token);
        if (cached == null) {
            throw new ResponseStatusException(HttpStatus.UNAUTHORIZED, "会话已过期");
        }
        return cached;
    }

    public void logout(String token) {
        tokenStore.revoke(token);
    }

    public void changePassword(String token, ChangePasswordRequest request) {
        LoginResponse session = me(token);
        if (request == null || request.oldPassword() == null || request.newPassword() == null) {
            throw new ResponseStatusException(HttpStatus.BAD_REQUEST, "旧密码和新密码不能为空");
        }
        if (request.newPassword().trim().length() < 6) {
            throw new ResponseStatusException(HttpStatus.BAD_REQUEST, "新密码长度至少 6 位");
        }
        UserEntity user = userMapper.selectById(session.userId());
        if (user == null) {
            throw new ResponseStatusException(HttpStatus.UNAUTHORIZED, "用户不存在");
        }
        if (!passwordEncoder.matches(request.oldPassword(), user.getPasswordHash())) {
            throw new ResponseStatusException(HttpStatus.BAD_REQUEST, "原密码错误");
        }
        user.setPasswordHash(passwordEncoder.encode(request.newPassword().trim()));
        userMapper.updateById(user);
    }

    public LoginResponse updateProfile(String token, UpdateProfileRequest request) {
        LoginResponse session = me(token);
        UserEntity user = userMapper.selectById(session.userId());
        if (user == null) {
            throw new ResponseStatusException(HttpStatus.UNAUTHORIZED, "用户不存在");
        }
        if (request != null) {
            if (request.realName() != null && !request.realName().isBlank()) {
                user.setRealName(request.realName().trim());
            }
            if (request.email() != null) {
                user.setEmail(request.email().trim());
            }
        }
        userMapper.updateById(user);
        LoginResponse refreshed = toResponse(session.token(), user);
        tokenStore.update(token, refreshed);
        return refreshed;
    }

    private LoginResponse toResponse(String token, UserEntity user) {
        // Keep the ungrouped state explicit across login/profile responses.  A
        // deleted class clears group_id, so returning null here made the same
        // student appear with different class labels in the student and
        // teacher views.
        String groupName = user.getGroupId() == null ? DEFAULT_GROUP_NAME : userMapper.selectGroupName(user.getGroupId());
        if (groupName == null || groupName.isBlank()) {
            groupName = DEFAULT_GROUP_NAME;
        }
        return new LoginResponse(
                token,
                user.getId(),
                user.getUsername(),
                user.getRole(),
                user.getRealName(),
                user.getStudentNo(),
                user.getEmail(),
                groupName,
                user.getStatus()
        );
    }
}
