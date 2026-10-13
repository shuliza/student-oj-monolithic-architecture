package com.studentoj.problem.service;

import com.baomidou.mybatisplus.core.conditions.query.QueryWrapper;
import com.studentoj.judge.dto.JudgeRequest;
import com.studentoj.judge.dto.JudgeResult;
import com.studentoj.judge.service.JudgeDetailStore;
import com.studentoj.judge.service.JudgeService;
import com.studentoj.common.web.HtmlSanitizer;
import com.studentoj.problem.dto.ProblemResponse;
import com.studentoj.problem.dto.ProblemWindowResponse;
import com.studentoj.problem.dto.SandboxExecuteResponse;
import com.studentoj.problem.dto.SubmissionRequest;
import com.studentoj.problem.dto.SubmissionResponse;
import com.studentoj.problem.entity.ProblemEntity;
import com.studentoj.problem.entity.SubmissionEntity;
import com.studentoj.problem.mapper.ProblemMapper;
import com.studentoj.problem.mapper.SubmissionMapper;
import com.studentoj.sandbox.dto.SandboxExecuteRequest;
import com.studentoj.sandbox.service.SandboxService;
import java.time.LocalDateTime;
import java.time.format.DateTimeFormatter;
import java.util.Arrays;
import java.util.List;
import java.util.Map;
import java.util.stream.Collectors;
import org.springframework.http.HttpStatus;
import org.springframework.stereotype.Service;
import org.springframework.web.server.ResponseStatusException;

@Service
public class ProblemService {

    private static final DateTimeFormatter TS_FMT = DateTimeFormatter.ofPattern("yyyy-MM-dd HH:mm");

    private final ProblemMapper problemMapper;
    private final SubmissionMapper submissionMapper;
    private final JudgeService judgeService;
    private final SandboxService sandboxService;
    private final RunRateLimiter runRateLimiter;
    private final JudgeDetailStore detailStore;
    public ProblemService(ProblemMapper problemMapper, SubmissionMapper submissionMapper,
                          JudgeService judgeService, SandboxService sandboxService,
                          RunRateLimiter runRateLimiter, JudgeDetailStore detailStore) {
        this.problemMapper = problemMapper;
        this.submissionMapper = submissionMapper;
        this.judgeService = judgeService;
        this.sandboxService = sandboxService;
        this.runRateLimiter = runRateLimiter;
        this.detailStore = detailStore;
    }

    public List<ProblemResponse> list(Long viewerUserId) {
        // 保留旧接口兼容性，但不再把整个题库和 SQL 字段一次性加载到内存。
        return window(viewerUserId, null, 0, 40, null, null, null, null).items();
    }

    public ProblemWindowResponse window(Long viewerUserId, Long centerId, Integer requestedOffset,
                                       int requestedLimit, String keyword, String difficulty, String status,
                                       String tag) {
        int limit = Math.min(80, Math.max(1, requestedLimit));
        QueryWrapper<ProblemEntity> condition = problemCondition(viewerUserId, keyword, difficulty, status, tag);
        long total = problemMapper.selectCount(condition);
        if (total == 0) return new ProblemWindowResponse(List.of(), 0, 0, false, false);

        int offset;
        if (requestedOffset != null) {
            offset = Math.max(0, requestedOffset);
        } else if (centerId != null) {
            ProblemEntity center = problemMapper.selectOne(problemCondition(viewerUserId, keyword, difficulty, status, tag)
                    .eq("id", centerId));
            offset = center == null
                    ? 0
                    : Math.max(0, problemMapper.selectCount(problemCondition(viewerUserId, keyword, difficulty, status, tag)
                            .lt("id", centerId)).intValue() - 20);
        } else {
            offset = 0;
        }
        offset = Math.min(offset, Math.max(0, (int) total - 1));
        List<ProblemEntity> entities = problemMapper.selectList(condition.clone()
                .select("id", "title", "difficulty", "tags", "status")
                .orderByAsc("id")
                .last("LIMIT " + limit + " OFFSET " + offset));
        List<Long> ids = entities.stream().map(ProblemEntity::getId).toList();
        Map<Long, Map<String, Object>> stats = statsByIds(ids);
        Map<Long, Integer> states = userStateByIds(viewerUserId, ids);
        List<ProblemResponse> items = entities.stream()
                .map(p -> toResponse(p, stats.get(p.getId()), states.get(p.getId())))
                .toList();
        return new ProblemWindowResponse(items, total, offset, offset > 0, offset + items.size() < total);
    }

    public ProblemResponse detail(Long id, Long viewerUserId) {
        ProblemEntity entity = problemMapper.selectPublicById(id);
        if (entity == null) {
            throw new ResponseStatusException(HttpStatus.NOT_FOUND, "题目不存在");
        }
        Map<Long, Map<String, Object>> stats = statsByIds(List.of(id));
        Map<Long, Integer> userState = userStateByIds(viewerUserId, List.of(id));
        return toResponse(entity, stats.get(entity.getId()), userState.get(entity.getId()));
    }

    public List<Map<String, Object>> difficultyCounts() {
        return problemMapper.selectDifficultyCounts();
    }

    public List<String> tags() {
        return problemMapper.selectTagValues().stream()
                .flatMap(value -> Arrays.stream(value.split(",")))
                .map(String::trim)
                .filter(value -> !value.isEmpty())
                .distinct()
                .sorted()
                .toList();
    }

    public SubmissionResponse submit(SubmissionRequest request) {
        if (request == null || request.problemId() == null || request.sqlContent() == null || request.sqlContent().isBlank()) {
            throw new ResponseStatusException(HttpStatus.BAD_REQUEST, "提交内容不完整");
        }
        ProblemEntity problem = problemMapper.selectActiveById(request.problemId());
        if (problem == null) {
            throw new ResponseStatusException(HttpStatus.NOT_FOUND, "题目不存在");
        }

        Long userId = request.userId() == null ? 0L : request.userId();
        SubmissionEntity entity = new SubmissionEntity();
        entity.setUserId(userId);
        entity.setProblemId(request.problemId());
        entity.setSqlContent(request.sqlContent());
        entity.setStatus("PENDING");
        entity.setScore(0);
        entity.setRuntimeMs(0);
        entity.setMessage("正在判题");
        entity.setSubmittedAt(LocalDateTime.now());
        submissionMapper.insert(entity);

        // 单体内同步判题：JudgeService 会在执行后直接更新本条 submission 记录及学生活跃度。
        JudgeResult result = judgeService.judge(new JudgeRequest(entity.getId(), userId, request.problemId(), request.sqlContent()));

        // 重新读取判题后的最终状态返回给前端。
        SubmissionEntity judged = submissionMapper.selectById(entity.getId());
        if (judged == null) {
            judged = entity;
        }
        return new SubmissionResponse(
                judged.getId(),
                judged.getProblemId(),
                problem.getTitle(),
                judged.getUserId(),
                null,
                judged.getStatus(),
                judged.getScore() == null ? 0 : judged.getScore(),
                judged.getRuntimeMs() == null ? 0 : judged.getRuntimeMs(),
                (judged.getSubmittedAt() == null ? entity.getSubmittedAt() : judged.getSubmittedAt()).format(TS_FMT),
                judged.getMessage(),
                result.caseResults()
        );
    }

    /**
     * 试运行：同步在沙箱中执行学生 SQL（沙箱仍做白名单/危险拦截），与参考答案比对结果，
     * 不落库、不进 MQ。用于编辑器「运行」按钮，给学生即时反馈。
     */
    public SandboxExecuteResponse trialRun(Long userId, Long problemId, String sqlContent) {
        if (!runRateLimiter.tryAcquire(userId)) {
            long retryMs = runRateLimiter.retryAfter(userId).toMillis();
            throw new ResponseStatusException(HttpStatus.TOO_MANY_REQUESTS,
                    "Run too frequently. Please retry after " + retryMs + " ms.");
        }
        if (problemId == null || sqlContent == null || sqlContent.isBlank()) {
            throw new ResponseStatusException(HttpStatus.BAD_REQUEST, "运行内容不完整");
        }
        ProblemEntity problem = problemMapper.selectActiveById(problemId);
        if (problem == null) {
            throw new ResponseStatusException(HttpStatus.NOT_FOUND, "题目不存在");
        }
        com.studentoj.sandbox.dto.SandboxExecuteResponse resp = sandboxService.execute(
                new SandboxExecuteRequest(problem.getInitSql(), problem.getAnswerSql(), sqlContent));
        return new SandboxExecuteResponse(
                resp.status(), resp.runtimeMs(), resp.message(),
                resp.match(), resp.columns(), resp.rows());
    }

    public List<SubmissionResponse> recent(String groupName, Long studentId) {
        String normalizedGroupName = groupName == null || groupName.isBlank() ? null : groupName.trim();
        Long normalizedStudentId = studentId == null || studentId <= 0 ? null : studentId;
        return submissionMapper.selectRecent(normalizedGroupName, normalizedStudentId).stream().map(this::rowToSubmission).toList();
    }

    public List<SubmissionResponse> mine(Long userId, Long problemId) {
        if (userId == null || userId <= 0) {
            return List.of();
        }
        return submissionMapper.selectByUser(userId, problemId).stream().map(this::rowToSubmission).toList();
    }

    public SubmissionResponse getSubmission(Long id) {
        SubmissionEntity entity = submissionMapper.selectById(id);
        if (entity == null) {
            throw new ResponseStatusException(HttpStatus.NOT_FOUND, "提交记录不存在");
        }
        ProblemEntity problem = problemMapper.selectById(entity.getProblemId());
        return new SubmissionResponse(
                entity.getId(),
                entity.getProblemId(),
                problem == null ? null : problem.getTitle(),
                entity.getUserId(),
                null,
                entity.getStatus(),
                entity.getScore(),
                entity.getRuntimeMs(),
                entity.getSubmittedAt() == null ? null : entity.getSubmittedAt().format(TS_FMT),
                entity.getMessage(),
                detailStore.load(entity.getId(), entity.getStatus())
        );
    }

    private ProblemResponse toResponse(ProblemEntity entity, Map<String, Object> stats, Integer userState) {
        List<String> tags = entity.getTags() == null || entity.getTags().isBlank()
                ? List.of()
                : Arrays.stream(entity.getTags().split(",")).map(String::trim).filter(s -> !s.isEmpty()).toList();
        int submissions = stats == null ? 0 : ((Number) stats.getOrDefault("submissions", 0)).intValue();
        int passRate = stats == null ? 0 : ((Number) stats.getOrDefault("pass_rate", 0)).intValue();
        String status = "TODO";
        if (userState != null) {
            status = userState == 2 ? "ACCEPTED" : "FAILED";
        }
        return new ProblemResponse(
                entity.getId(),
                entity.getTitle(),
                entity.getDifficulty(),
                tags,
                passRate,
                submissions,
                status,
                HtmlSanitizer.cleanDescription(entity.getDescription()),
                entity.getSampleInput(),
                entity.getSampleOutput()
        );
    }

    private SubmissionResponse rowToSubmission(Map<String, Object> row) {
        Object submittedAt = row.get("submitted_at");
        String submittedStr = null;
        if (submittedAt instanceof LocalDateTime ldt) {
            submittedStr = ldt.format(TS_FMT);
        } else if (submittedAt instanceof java.sql.Timestamp ts) {
            submittedStr = ts.toLocalDateTime().format(TS_FMT);
        } else if (submittedAt != null) {
            submittedStr = submittedAt.toString();
        }
        return new SubmissionResponse(
                ((Number) row.get("id")).longValue(),
                row.get("problem_id") == null ? null : ((Number) row.get("problem_id")).longValue(),
                (String) row.get("problem_title"),
                row.get("user_id") == null ? null : ((Number) row.get("user_id")).longValue(),
                (String) row.get("user_name"),
                (String) row.get("status"),
                row.get("score") == null ? 0 : ((Number) row.get("score")).intValue(),
                row.get("runtime_ms") == null ? 0 : ((Number) row.get("runtime_ms")).intValue(),
                submittedStr,
                (String) row.get("message")
        );
    }

    private Map<Long, Map<String, Object>> statsByIds(List<Long> ids) {
        if (ids.isEmpty()) return Map.of();
        return problemMapper.selectStatsByIds(ids).stream().collect(Collectors.toMap(
                row -> ((Number) row.get("problem_id")).longValue(), row -> row));
    }

    private Map<Long, Integer> userStateByIds(Long userId, List<Long> ids) {
        if (userId == null || userId <= 0 || ids.isEmpty()) return Map.of();
        return problemMapper.selectUserStateByIds(userId, ids).stream().collect(Collectors.toMap(
                row -> ((Number) row.get("problem_id")).longValue(),
                row -> ((Number) row.get("best_state")).intValue()));
    }

    private QueryWrapper<ProblemEntity> problemCondition(Long userId, String keyword, String difficulty, String status,
                                                          String tag) {
        QueryWrapper<ProblemEntity> wrapper = new QueryWrapper<ProblemEntity>().eq("status", 1);
        if (keyword != null && !keyword.isBlank()) {
            String value = keyword.trim();
            wrapper.and(w -> {
                if (value.matches("\\d+")) w.eq("id", Long.parseLong(value));
                w.or().like("title", value);
            });
        }
        if (difficulty != null && !difficulty.isBlank()) wrapper.eq("difficulty", difficulty.trim().toUpperCase());
        if (tag != null && !tag.isBlank()) wrapper.apply("FIND_IN_SET({0}, tags) > 0", tag.trim());
        if (status != null && !status.isBlank() && userId != null && userId > 0) {
            String exists = "SELECT 1 FROM submission s WHERE s.problem_id = problem.id AND s.user_id = {0}";
            switch (status.trim().toUpperCase()) {
                case "ACCEPTED" -> wrapper.apply("EXISTS (" + exists + " AND s.status = 'ACCEPTED')", userId);
                case "FAILED" -> wrapper.apply(
                        "EXISTS (SELECT 1 FROM submission s WHERE s.problem_id = problem.id AND s.user_id = {0}) "
                                + "AND NOT EXISTS (SELECT 1 FROM submission sa WHERE sa.problem_id = problem.id "
                                + "AND sa.user_id = {1} AND sa.status = 'ACCEPTED')",
                        userId, userId);
                case "TODO" -> wrapper.apply("NOT EXISTS (" + exists + ")", userId);
                default -> { }
            }
        }
        return wrapper;
    }

}
