/*
 * Decompiled with CFR 0.152.
 */
package com.studentoj.problem.dto;

import com.studentoj.problem.dto.ProblemAdminResponse;
import java.util.List;

public record ProblemAdminPageResponse(List<ProblemAdminResponse> items, long total, int page, int pageSize) {
}

