package com.studentoj.notification.dto;

import java.time.LocalDateTime;

public record NotificationRequest(String title, String content, LocalDateTime publishAt, String status) {}
