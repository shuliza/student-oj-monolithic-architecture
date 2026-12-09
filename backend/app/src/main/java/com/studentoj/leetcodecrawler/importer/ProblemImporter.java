/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.baomidou.mybatisplus.core.conditions.Wrapper
 *  com.baomidou.mybatisplus.core.conditions.query.LambdaQueryWrapper
 *  lombok.Generated
 *  org.slf4j.Logger
 *  org.slf4j.LoggerFactory
 *  org.springframework.stereotype.Service
 *  org.springframework.transaction.annotation.Transactional
 *  org.springframework.util.StringUtils
 */
package com.studentoj.leetcodecrawler.importer;

import com.baomidou.mybatisplus.core.conditions.Wrapper;
import com.baomidou.mybatisplus.core.conditions.query.LambdaQueryWrapper;
import com.studentoj.leetcodecrawler.entity.SqlProblem;
import com.studentoj.leetcodecrawler.service.SqlProblemService;
import java.time.LocalDateTime;
import java.util.Collection;
import lombok.Generated;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.util.StringUtils;

@Service
public class ProblemImporter {
    @Generated
    private static final Logger log = LoggerFactory.getLogger(ProblemImporter.class);
    private final SqlProblemService sqlProblemService;

    @Transactional
    public ImportResult upsert(SqlProblem problem) {
        if (!StringUtils.hasText((String)problem.getTitleSlug())) {
            throw new IllegalArgumentException("titleSlug must not be blank");
        }
        LocalDateTime now = LocalDateTime.now();
        SqlProblem existing = this.sqlProblemService.getOne(new LambdaQueryWrapper<SqlProblem>()
                .eq(SqlProblem::getTitleSlug, problem.getTitleSlug())
                .last("LIMIT 1"));
        if (existing == null) {
            problem.setCreateTime(now);
            problem.setUpdateTime(now);
            this.sqlProblemService.save(problem);
            log.info("\u5bfc\u5165\u6210\u529f: {}", (Object)problem.getTitle());
            return ImportResult.INSERTED;
        }
        if (this.sameProblem(existing, problem)) {
            log.info("\u9898\u76ee\u672a\u53d8\u5316\uff0c\u8df3\u8fc7\u66f4\u65b0: {}", (Object)problem.getTitle());
            return ImportResult.SKIPPED;
        }
        problem.setId(existing.getId());
        problem.setCreateTime(existing.getCreateTime());
        problem.setUpdateTime(now);
        this.sqlProblemService.updateById(problem);
        log.info("\u66f4\u65b0\u6210\u529f: {}", (Object)problem.getTitle());
        return ImportResult.UPDATED;
    }

    private boolean sameProblem(SqlProblem existing, SqlProblem incoming) {
        return this.equals(existing.getTitle(), incoming.getTitle()) && this.equals(existing.getDifficulty(), incoming.getDifficulty()) && this.equals(existing.getContent(), incoming.getContent()) && this.equals(existing.getContentText(), incoming.getContentText()) && this.equals(existing.getExample(), incoming.getExample()) && this.equals(existing.getSchemaInfo(), incoming.getSchemaInfo()) && this.equals(existing.getSampleData(), incoming.getSampleData()) && this.equals(existing.getExpectedOutput(), incoming.getExpectedOutput()) && this.equals(existing.getTestCases(), incoming.getTestCases()) && this.equals(existing.getHint(), incoming.getHint()) && this.equals(existing.getTags(), incoming.getTags()) && this.equals(existing.getSourceUrl(), incoming.getSourceUrl());
    }

    private boolean equals(String left, String right) {
        return left == null ? right == null : left.equals(right);
    }

    @Transactional
    public BatchImportResult upsertBatch(Collection<SqlProblem> problems) {
        int inserted = 0;
        int updated = 0;
        int skipped = 0;
        for (SqlProblem problem : problems) {
            ImportResult result = this.upsert(problem);
            if (result == ImportResult.INSERTED) {
                ++inserted;
                continue;
            }
            if (result == ImportResult.UPDATED) {
                ++updated;
                continue;
            }
            ++skipped;
        }
        return new BatchImportResult(inserted, updated, skipped);
    }

    @Generated
    public ProblemImporter(SqlProblemService sqlProblemService) {
        this.sqlProblemService = sqlProblemService;
    }

    public static enum ImportResult {
        INSERTED,
        UPDATED,
        SKIPPED;

    }

    public record BatchImportResult(int inserted, int updated, int skipped) {
    }
}

