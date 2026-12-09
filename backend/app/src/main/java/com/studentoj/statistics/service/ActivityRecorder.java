/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  org.slf4j.Logger
 *  org.slf4j.LoggerFactory
 *  org.springframework.stereotype.Service
 *  org.springframework.transaction.annotation.Transactional
 */
package com.studentoj.statistics.service;

import com.studentoj.statistics.mapper.StudentActivityMapper;
import java.time.LocalDate;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

@Service
public class ActivityRecorder {
    private static final Logger log = LoggerFactory.getLogger(ActivityRecorder.class);
    private final StudentActivityMapper activityMapper;

    public ActivityRecorder(StudentActivityMapper activityMapper) {
        this.activityMapper = activityMapper;
    }

    @Transactional
    public void record(Long submissionId, Long userId, LocalDate date, boolean accepted) {
        if (submissionId == null || userId == null || userId <= 0L) {
            return;
        }
        if (this.activityMapper.markProcessed(submissionId) == 0) {
            return;
        }
        this.activityMapper.upsertIncrement(userId, date, accepted ? 1 : 0);
    }
}

