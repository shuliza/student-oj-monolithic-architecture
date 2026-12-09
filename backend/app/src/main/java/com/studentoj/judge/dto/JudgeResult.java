/*
 * Decompiled with CFR 0.152.
 */
package com.studentoj.judge.dto;

import com.studentoj.judge.dto.TestcaseResult;
import java.util.List;

public record JudgeResult(Long submissionId, String status, Integer score, Integer runtimeMs, String message, List<TestcaseResult> caseResults) {
    public JudgeResult(Long submissionId, String status, Integer score, Integer runtimeMs, String message) {
        this(submissionId, status, score, runtimeMs, message, List.of());
    }
}

