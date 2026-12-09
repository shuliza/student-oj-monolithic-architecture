/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  org.springframework.web.bind.annotation.DeleteMapping
 *  org.springframework.web.bind.annotation.GetMapping
 *  org.springframework.web.bind.annotation.PathVariable
 *  org.springframework.web.bind.annotation.PostMapping
 *  org.springframework.web.bind.annotation.PutMapping
 *  org.springframework.web.bind.annotation.RequestBody
 *  org.springframework.web.bind.annotation.RequestMapping
 *  org.springframework.web.bind.annotation.RequestParam
 *  org.springframework.web.bind.annotation.RestController
 */
package com.studentoj.notification.controller;

import com.studentoj.common.auth.AuthContext;
import com.studentoj.common.auth.RequireRole;
import com.studentoj.common.auth.Role;
import com.studentoj.notification.dto.NotificationRequest;
import com.studentoj.notification.dto.NotificationResponse;
import com.studentoj.notification.service.NotificationService;
import java.util.List;
import java.util.Map;
import org.springframework.web.bind.annotation.DeleteMapping;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.PutMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

@RestController
@RequestMapping(value={"/api"})
public class NotificationController {
    private final NotificationService service;

    public NotificationController(NotificationService service) {
        this.service = service;
    }

    @GetMapping(value={"/teacher/notifications"})
    @RequireRole(value={Role.TEACHER})
    public List<NotificationResponse> teacherList() {
        return this.service.teacherList();
    }

    @PostMapping(value={"/teacher/notifications"})
    @RequireRole(value={Role.TEACHER})
    public NotificationResponse create(@RequestBody NotificationRequest request) {
        return this.service.create(request, AuthContext.userId());
    }

    @PutMapping(value={"/teacher/notifications/{id}"})
    @RequireRole(value={Role.TEACHER})
    public NotificationResponse update(@PathVariable Long id, @RequestBody NotificationRequest request) {
        return this.service.update(id, request);
    }

    @DeleteMapping(value={"/teacher/notifications/{id}"})
    @RequireRole(value={Role.TEACHER})
    public void delete(@PathVariable Long id) {
        this.service.delete(id);
    }

    @GetMapping(value={"/notifications"})
    @RequireRole(value={Role.STUDENT})
    public List<NotificationResponse> studentList(@RequestParam(defaultValue="30") int limit) {
        return this.service.studentList(AuthContext.userId(), limit);
    }

    @GetMapping(value={"/notifications/unread-count"})
    @RequireRole(value={Role.STUDENT})
    public Map<String, Integer> unreadCount() {
        return Map.of("count", this.service.unreadCount(AuthContext.userId()));
    }

    @PostMapping(value={"/notifications/{id}/read"})
    @RequireRole(value={Role.STUDENT})
    public void markRead(@PathVariable Long id) {
        this.service.markRead(AuthContext.userId(), id);
    }
}

