/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.baomidou.mybatisplus.core.conditions.Wrapper
 *  com.baomidou.mybatisplus.core.conditions.query.QueryWrapper
 *  org.slf4j.Logger
 *  org.slf4j.LoggerFactory
 *  org.springframework.boot.ApplicationArguments
 *  org.springframework.boot.ApplicationRunner
 *  org.springframework.core.annotation.Order
 *  org.springframework.stereotype.Component
 */
package com.studentoj.problem.config;

import com.baomidou.mybatisplus.core.conditions.Wrapper;
import com.baomidou.mybatisplus.core.conditions.query.QueryWrapper;
import com.studentoj.common.web.HtmlSanitizer;
import com.studentoj.problem.entity.ProblemEntity;
import com.studentoj.problem.mapper.ProblemMapper;
import java.time.LocalDateTime;
import java.util.List;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.boot.ApplicationArguments;
import org.springframework.boot.ApplicationRunner;
import org.springframework.core.annotation.Order;
import org.springframework.stereotype.Component;

@Component
@Order(value=100)
public class ProblemDescriptionMigration
implements ApplicationRunner {
    private static final Logger log = LoggerFactory.getLogger(ProblemDescriptionMigration.class);
    private final ProblemMapper problemMapper;

    public ProblemDescriptionMigration(ProblemMapper problemMapper) {
        this.problemMapper = problemMapper;
    }

    public void run(ApplicationArguments args) {
        try {
            List<ProblemEntity> problems = this.problemMapper.selectList(new QueryWrapper<ProblemEntity>());
            int migrated = 0;
            for (ProblemEntity problem : problems) {
                String before = problem.getDescription();
                String after = HtmlSanitizer.normalizeLegacyTables(before);
                if (after.equals(before == null ? "" : before)) continue;
                problem.setDescription(after);
                problem.setUpdatedAt(LocalDateTime.now());
                this.problemMapper.updateById(problem);
                ++migrated;
            }
            if (migrated > 0) {
                log.info("\u9898\u76ee\u63cf\u8ff0\u517c\u5bb9\u8fc1\u79fb\u5b8c\u6210\uff1a{} \u6761\u5386\u53f2\u9898\u76ee\u5df2\u8f6c\u6362\u4e3a Markdown \u8868\u683c", (Object)migrated);
            }
        }
        catch (Exception ex) {
            log.warn("\u9898\u76ee\u63cf\u8ff0\u517c\u5bb9\u8fc1\u79fb\u5931\u8d25\uff0c\u5c06\u5728\u4e0b\u6b21\u542f\u52a8\u91cd\u8bd5: {}", (Object)ex.getMessage());
        }
    }
}

