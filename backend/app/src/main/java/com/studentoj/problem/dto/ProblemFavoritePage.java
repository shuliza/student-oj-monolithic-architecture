/*
 * Decompiled with CFR 0.152.
 */
package com.studentoj.problem.dto;

import java.util.List;

public record ProblemFavoritePage(List<Item> items, Long nextCursor) {

    public record Item(Long id, String title, String difficulty) {
    }
}

