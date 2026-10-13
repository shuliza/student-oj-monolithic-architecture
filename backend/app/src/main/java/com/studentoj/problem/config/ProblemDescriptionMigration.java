package com.studentoj.problem.config;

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

/**
 * One-time compatibility migration for descriptions imported before Markdown
 * support. It is safe to run on every startup because normalization is idempotent.
 */
@Component
@Order(100)
public class ProblemDescriptionMigration implements ApplicationRunner {
    private static final Logger log = LoggerFactory.getLogger(ProblemDescriptionMigration.class);

    private final ProblemMapper problemMapper;

    public ProblemDescriptionMigration(ProblemMapper problemMapper) {
        this.problemMapper = problemMapper;
    }

    @Override
    public void run(ApplicationArguments args) {
        try {
            List<ProblemEntity> problems = problemMapper.selectList(new QueryWrapper<ProblemEntity>());
            int migrated = 0;
            for (ProblemEntity problem : problems) {
                String before = problem.getDescription();
                String after = HtmlSanitizer.normalizeLegacyTables(before);
                if (!after.equals(before == null ? "" : before)) {
                    problem.setDescription(after);
                    problem.setUpdatedAt(LocalDateTime.now());
                    problemMapper.updateById(problem);
                    migrated++;
                }
            }
            if (migrated > 0) {
                log.info("题目描述兼容迁移完成：{} 条历史题目已转换为 Markdown 表格", migrated);
            }
        } catch (Exception ex) {
            // A formatting migration must not prevent the application from serving
            // requests; the response layer still normalizes descriptions on read.
            log.warn("题目描述兼容迁移失败，将在下次启动重试: {}", ex.getMessage());
        }
    }
}
