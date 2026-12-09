/*
 * Decompiled with CFR 0.152.
 */
package com.studentoj.problem.dto;

import com.studentoj.problem.dto.ProblemResponse;
import java.util.List;

public record ProblemWindowResponse(List<ProblemResponse> items, long total, int offset, boolean hasPrevious, boolean hasNext) {
}

