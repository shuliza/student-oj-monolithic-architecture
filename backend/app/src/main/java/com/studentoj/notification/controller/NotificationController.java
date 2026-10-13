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
@RequestMapping("/api")
public class NotificationController {
    private final NotificationService service;
    public NotificationController(NotificationService service) { this.service = service; }

    @GetMapping("/teacher/notifications")
    @RequireRole(Role.TEACHER)
    public List<NotificationResponse> teacherList() { return service.teacherList(); }

    @PostMapping("/teacher/notifications")
    @RequireRole(Role.TEACHER)
    public NotificationResponse create(@RequestBody NotificationRequest request) { return service.create(request, AuthContext.userId()); }

    @PutMapping("/teacher/notifications/{id}")
    @RequireRole(Role.TEACHER)
    public NotificationResponse update(@PathVariable Long id, @RequestBody NotificationRequest request) { return service.update(id, request); }

    @DeleteMapping("/teacher/notifications/{id}")
    @RequireRole(Role.TEACHER)
    public void delete(@PathVariable Long id) { service.delete(id); }

    @GetMapping("/notifications")
    @RequireRole(Role.STUDENT)
    public List<NotificationResponse> studentList(@RequestParam(defaultValue = "30") int limit) { return service.studentList(AuthContext.userId(), limit); }

    @GetMapping("/notifications/unread-count")
    @RequireRole(Role.STUDENT)
    public Map<String, Integer> unreadCount() { return Map.of("count", service.unreadCount(AuthContext.userId())); }

    @PostMapping("/notifications/{id}/read")
    @RequireRole(Role.STUDENT)
    public void markRead(@PathVariable Long id) { service.markRead(AuthContext.userId(), id); }
}
