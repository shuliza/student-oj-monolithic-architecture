package com.studentoj.problem.config;

import com.baomidou.mybatisplus.core.conditions.query.QueryWrapper;
import com.studentoj.judge.entity.ProblemTestcaseEntity;
import com.studentoj.judge.mapper.ProblemTestcaseMapper;
import com.studentoj.problem.entity.ProblemEntity;
import com.studentoj.problem.mapper.ProblemMapper;
import java.util.List;
import java.util.regex.Pattern;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.boot.ApplicationArguments;
import org.springframework.boot.ApplicationRunner;
import org.springframework.core.annotation.Order;
import org.springframework.stereotype.Component;

/** Removes the imported DML exercises that are outside this query-only SQL OJ. */
@Component
@Order(110)
public class ProblemTypeCleanup implements ApplicationRunner {
    private static final Logger log = LoggerFactory.getLogger(ProblemTypeCleanup.class);
    private static final Pattern FIRST_QUERY = Pattern.compile(
            "^\\s*(?:\\(\\s*)*(?:SELECT|WITH)\\b", Pattern.CASE_INSENSITIVE);
    private static final Pattern DML_PROMPT = Pattern.compile(
            "(?i)(delete\\s*(?:语句|statement)|update\\s*(?:语句|statement)|insert\\s*(?:语句|statement)|"
                    + "直接修改|不能使用\\s*select|删除\\s*所有重复|交换\\s*所有)");

    private final ProblemMapper problemMapper;
    private final ProblemTestcaseMapper testcaseMapper;

    public ProblemTypeCleanup(ProblemMapper problemMapper, ProblemTestcaseMapper testcaseMapper) {
        this.problemMapper = problemMapper;
        this.testcaseMapper = testcaseMapper;
    }

    @Override
    public void run(ApplicationArguments args) {
        int removed = 0;
        List<ProblemEntity> problems = problemMapper.selectList(new QueryWrapper<ProblemEntity>());
        for (ProblemEntity problem : problems) {
            if (isQueryProblem(problem)) continue;
            testcaseMapper.delete(new QueryWrapper<ProblemTestcaseEntity>()
                    .eq("problem_id", problem.getId()));
            problemMapper.deleteById(problem.getId());
            removed++;
        }
        if (removed > 0) {
            log.info("已从查询题库移除 {} 道非查询题目", removed);
        }
    }

    private boolean isQueryProblem(ProblemEntity problem) {
        String answer = problem.getAnswerSql() == null ? "" : problem.getAnswerSql().trim();
        String description = problem.getDescription() == null ? "" : problem.getDescription();
        return FIRST_QUERY.matcher(answer).find() && !DML_PROMPT.matcher(description).find();
    }
}
