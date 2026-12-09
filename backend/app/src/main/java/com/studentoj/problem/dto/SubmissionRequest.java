/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.fasterxml.jackson.annotation.JsonAlias
 */
package com.studentoj.problem.dto;

import com.fasterxml.jackson.annotation.JsonAlias;

public record SubmissionRequest(Long userId, Long problemId, @JsonAlias(value={"sql"}) String sqlContent) {
}

