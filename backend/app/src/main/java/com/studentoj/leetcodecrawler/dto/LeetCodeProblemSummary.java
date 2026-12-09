/*
 * Decompiled with CFR 0.152.
 */
package com.studentoj.leetcodecrawler.dto;

import java.util.List;

public record LeetCodeProblemSummary(String title, String titleSlug, String difficulty, List<String> tags, boolean paidOnly) {
    public boolean isSqlProblem() {
        if (this.tags == null) {
            return false;
        }
        return this.tags.stream().anyMatch(tag -> "Database".equalsIgnoreCase((String)tag) || "SQL".equalsIgnoreCase((String)tag) || "\u6570\u636e\u5e93".equals(tag));
    }
}

