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
import com.studentoj.judge.mapper.ProblemTestcaseMapper;
import com.studentoj.problem.entity.ProblemEntity;
import com.studentoj.problem.mapper.ProblemMapper;
import com.studentoj.problem.mapper.SubmissionMapper;
import java.util.List;
import java.util.regex.Pattern;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.boot.ApplicationArguments;
import org.springframework.boot.ApplicationRunner;
import org.springframework.core.annotation.Order;
import org.springframework.stereotype.Component;

@Component
@Order(value=110)
public class ProblemTypeCleanup
implements ApplicationRunner {
    private static final Logger log = LoggerFactory.getLogger(ProblemTypeCleanup.class);
    private static final Pattern FIRST_QUERY = Pattern.compile("^\\s*(?:\\(\\s*)*(?:SELECT|WITH)\\b", 2);
    private static final Pattern DML_PROMPT = Pattern.compile("(?i)(delete\\s*(?:\u8bed\u53e5|statement)|update\\s*(?:\u8bed\u53e5|statement)|insert\\s*(?:\u8bed\u53e5|statement)|\u76f4\u63a5\u4fee\u6539|\u4e0d\u80fd\u4f7f\u7528\\s*select|\u5220\u9664\\s*\u6240\u6709\u91cd\u590d|\u4ea4\u6362\\s*\u6240\u6709)");
    private final ProblemMapper problemMapper;
    private final ProblemTestcaseMapper testcaseMapper;
    private final SubmissionMapper submissionMapper;

    public ProblemTypeCleanup(ProblemMapper problemMapper, ProblemTestcaseMapper testcaseMapper, SubmissionMapper submissionMapper) {
        this.problemMapper = problemMapper;
        this.testcaseMapper = testcaseMapper;
        this.submissionMapper = submissionMapper;
    }

    public void run(ApplicationArguments args) {
        int removed = 0;
        List<ProblemEntity> problems = this.problemMapper.selectList(new QueryWrapper<ProblemEntity>());
        for (ProblemEntity problem : problems) {
            if (this.isQueryProblem(problem) || this.submissionMapper.exists((Wrapper)new QueryWrapper().eq((Object)"problem_id", (Object)problem.getId()))) continue;
            this.testcaseMapper.delete((Wrapper)new QueryWrapper().eq((Object)"problem_id", (Object)problem.getId()));
            this.problemMapper.deleteById(problem.getId());
            ++removed;
        }
        if (removed > 0) {
            log.info("\u5df2\u4ece\u67e5\u8be2\u9898\u5e93\u79fb\u9664 {} \u9053\u975e\u67e5\u8be2\u9898\u76ee", (Object)removed);
        }
    }

    private boolean isQueryProblem(ProblemEntity problem) {
        String answer = problem.getAnswerSql() == null ? "" : problem.getAnswerSql().trim();
        String description = problem.getDescription() == null ? "" : problem.getDescription();
        return FIRST_QUERY.matcher(answer).find() && !DML_PROMPT.matcher(description).find();
    }
}

