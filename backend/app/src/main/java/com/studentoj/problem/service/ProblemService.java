/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.baomidou.mybatisplus.core.conditions.Wrapper
 *  com.baomidou.mybatisplus.core.conditions.query.QueryWrapper
 *  org.springframework.http.HttpStatus
 *  org.springframework.http.HttpStatusCode
 *  org.springframework.stereotype.Service
 *  org.springframework.web.server.ResponseStatusException
 */
package com.studentoj.problem.service;

import com.baomidou.mybatisplus.core.conditions.Wrapper;
import com.baomidou.mybatisplus.core.conditions.query.QueryWrapper;
import com.studentoj.common.web.HtmlSanitizer;
import com.studentoj.judge.dto.JudgeRequest;
import com.studentoj.judge.dto.JudgeResult;
import com.studentoj.judge.service.JudgeDetailStore;
import com.studentoj.judge.service.JudgeService;
import com.studentoj.problem.dto.ProblemFavoritePage;
import com.studentoj.problem.dto.ProblemResponse;
import com.studentoj.problem.dto.ProblemWindowResponse;
import com.studentoj.problem.dto.SandboxExecuteResponse;
import com.studentoj.problem.dto.SubmissionRequest;
import com.studentoj.problem.dto.SubmissionResponse;
import com.studentoj.problem.entity.ProblemEntity;
import com.studentoj.problem.entity.SubmissionEntity;
import com.studentoj.problem.mapper.ProblemMapper;
import com.studentoj.problem.mapper.SubmissionMapper;
import com.studentoj.problem.service.RunRateLimiter;
import com.studentoj.sandbox.dto.SandboxExecuteRequest;
import com.studentoj.sandbox.service.SandboxService;
import java.sql.Timestamp;
import java.time.LocalDateTime;
import java.time.format.DateTimeFormatter;
import java.util.Arrays;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.stream.Collectors;
import org.springframework.http.HttpStatus;
import org.springframework.http.HttpStatusCode;
import org.springframework.stereotype.Service;
import org.springframework.web.server.ResponseStatusException;

@Service
public class ProblemService {
    private static final DateTimeFormatter TS_FMT = DateTimeFormatter.ofPattern("yyyy-MM-dd HH:mm");
    private static final int FAVORITE_PAGE_SIZE = 30;
    private final ProblemMapper problemMapper;
    private final SubmissionMapper submissionMapper;
    private final JudgeService judgeService;
    private final SandboxService sandboxService;
    private final RunRateLimiter runRateLimiter;
    private final JudgeDetailStore detailStore;

    public ProblemService(ProblemMapper problemMapper, SubmissionMapper submissionMapper, JudgeService judgeService, SandboxService sandboxService, RunRateLimiter runRateLimiter, JudgeDetailStore detailStore) {
        this.problemMapper = problemMapper;
        this.submissionMapper = submissionMapper;
        this.judgeService = judgeService;
        this.sandboxService = sandboxService;
        this.runRateLimiter = runRateLimiter;
        this.detailStore = detailStore;
    }

    public List<ProblemResponse> list(Long viewerUserId) {
        return this.window(viewerUserId, null, 0, 40, null, null, null, null).items();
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
        Set<Long> favorites = favoriteIds(viewerUserId, ids);
        List<ProblemResponse> items = entities.stream()
                .map(p -> toResponse(p, stats.get(p.getId()), states.get(p.getId()), favorites.contains(p.getId())))
                .toList();
        return new ProblemWindowResponse(items, total, offset, offset > 0, offset + items.size() < total);
    }

    public ProblemResponse detail(Long id, Long viewerUserId) {
        ProblemEntity entity = this.problemMapper.selectPublicById(id);
        if (entity == null) {
            throw new ResponseStatusException((HttpStatusCode)HttpStatus.NOT_FOUND, "\u9898\u76ee\u4e0d\u5b58\u5728");
        }
        Map<Long, Map<String, Object>> stats = this.statsByIds(List.of(id));
        Map<Long, Integer> userState = this.userStateByIds(viewerUserId, List.of(id));
        return this.toResponse(entity, stats.get(id), userState.get(id), this.favoriteIds(viewerUserId, List.of(id)).contains(id));
    }

    public ProblemFavoritePage favorites(Long userId, long afterId) {
        List<ProblemFavoritePage.Item> items = this.problemMapper.selectFavorites(userId, Math.max(0L, afterId), 31);
        if (items.size() <= 30) {
            return new ProblemFavoritePage(items, null);
        }
        return new ProblemFavoritePage(items.subList(0, 30), items.get(29).id());
    }

    public void addFavorite(Long userId, Long problemId) {
        if (this.problemMapper.addFavorite(userId, problemId) == 0 && this.problemMapper.selectCount((Wrapper)((QueryWrapper)new QueryWrapper().eq((Object)"id", (Object)problemId)).eq((Object)"status", (Object)1)) == 0L) {
            throw new ResponseStatusException((HttpStatusCode)HttpStatus.NOT_FOUND, "\u9898\u76ee\u4e0d\u5b58\u5728");
        }
    }

    public void removeFavorite(Long userId, Long problemId) {
        this.problemMapper.removeFavorite(userId, problemId);
    }

    private Set<Long> favoriteIds(Long userId, List<Long> ids) {
        if (userId == null || userId <= 0L || ids.isEmpty()) {
            return Set.of();
        }
        return new HashSet<Long>(this.problemMapper.selectFavoriteIds(userId, ids));
    }

    public List<Map<String, Object>> difficultyCounts() {
        return this.problemMapper.selectDifficultyCounts();
    }

    public List<String> tags() {
        return this.problemMapper.selectTagValues().stream().flatMap(value -> Arrays.stream(value.split(","))).map(String::trim).filter(value -> !value.isEmpty()).distinct().sorted().toList();
    }

    public SubmissionResponse submit(SubmissionRequest request) {
        if (request == null || request.problemId() == null || request.sqlContent() == null || request.sqlContent().isBlank()) {
            throw new ResponseStatusException((HttpStatusCode)HttpStatus.BAD_REQUEST, "\u63d0\u4ea4\u5185\u5bb9\u4e0d\u5b8c\u6574");
        }
        ProblemEntity problem = this.problemMapper.selectActiveById(request.problemId());
        if (problem == null) {
            throw new ResponseStatusException((HttpStatusCode)HttpStatus.NOT_FOUND, "\u9898\u76ee\u4e0d\u5b58\u5728");
        }
        Long userId = request.userId() == null ? 0L : request.userId();
        SubmissionEntity entity = new SubmissionEntity();
        entity.setUserId(userId);
        entity.setProblemId(request.problemId());
        entity.setSqlContent(request.sqlContent());
        entity.setStatus("PENDING");
        entity.setScore(0);
        entity.setRuntimeMs(0);
        entity.setMessage("\u6b63\u5728\u5224\u9898");
        entity.setSubmittedAt(LocalDateTime.now());
        this.submissionMapper.insert(entity);
        JudgeResult result = this.judgeService.judge(new JudgeRequest(entity.getId(), userId, request.problemId(), request.sqlContent()));
        SubmissionEntity judged = (SubmissionEntity)this.submissionMapper.selectById(entity.getId());
        if (judged == null) {
            judged = entity;
        }
        return new SubmissionResponse(judged.getId(), judged.getProblemId(), problem.getTitle(), judged.getUserId(), null, judged.getStatus(), judged.getScore() == null ? 0 : judged.getScore(), judged.getRuntimeMs() == null ? 0 : judged.getRuntimeMs(), (judged.getSubmittedAt() == null ? entity.getSubmittedAt() : judged.getSubmittedAt()).format(TS_FMT), judged.getMessage(), result.caseResults());
    }

    public SandboxExecuteResponse trialRun(Long userId, Long problemId, String sqlContent) {
        if (!this.runRateLimiter.tryAcquire(userId)) {
            long retryMs = this.runRateLimiter.retryAfter(userId).toMillis();
            throw new ResponseStatusException((HttpStatusCode)HttpStatus.TOO_MANY_REQUESTS, "Run too frequently. Please retry after " + retryMs + " ms.");
        }
        if (problemId == null || sqlContent == null || sqlContent.isBlank()) {
            throw new ResponseStatusException((HttpStatusCode)HttpStatus.BAD_REQUEST, "\u8fd0\u884c\u5185\u5bb9\u4e0d\u5b8c\u6574");
        }
        ProblemEntity problem = this.problemMapper.selectActiveById(problemId);
        if (problem == null) {
            throw new ResponseStatusException((HttpStatusCode)HttpStatus.NOT_FOUND, "\u9898\u76ee\u4e0d\u5b58\u5728");
        }
        com.studentoj.sandbox.dto.SandboxExecuteResponse resp = this.sandboxService.execute(new SandboxExecuteRequest(problem.getInitSql(), problem.getAnswerSql(), sqlContent));
        return new SandboxExecuteResponse(resp.status(), resp.runtimeMs(), resp.message(), resp.match(), resp.columns(), resp.rows());
    }

    public List<SubmissionResponse> recent(String groupName, Long studentId) {
        String normalizedGroupName = groupName == null || groupName.isBlank() ? null : groupName.trim();
        Long normalizedStudentId = studentId == null || studentId <= 0L ? null : studentId;
        return this.submissionMapper.selectRecent(normalizedGroupName, normalizedStudentId).stream().map(this::rowToSubmission).toList();
    }

    public List<SubmissionResponse> mine(Long userId, Long problemId) {
        if (userId == null || userId <= 0L) {
            return List.of();
        }
        return this.submissionMapper.selectByUser(userId, problemId).stream().map(this::rowToSubmission).toList();
    }

    public SubmissionResponse getSubmission(Long id) {
        SubmissionEntity entity = (SubmissionEntity)this.submissionMapper.selectById(id);
        if (entity == null) {
            throw new ResponseStatusException((HttpStatusCode)HttpStatus.NOT_FOUND, "\u63d0\u4ea4\u8bb0\u5f55\u4e0d\u5b58\u5728");
        }
        ProblemEntity problem = (ProblemEntity)this.problemMapper.selectById(entity.getProblemId());
        return new SubmissionResponse(entity.getId(), entity.getProblemId(), problem == null ? null : problem.getTitle(), entity.getUserId(), null, entity.getStatus(), entity.getScore(), entity.getRuntimeMs(), entity.getSubmittedAt() == null ? null : entity.getSubmittedAt().format(TS_FMT), entity.getMessage(), this.detailStore.load(entity.getId(), entity.getStatus()));
    }

    private ProblemResponse toResponse(ProblemEntity entity, Map<String, Object> stats, Integer userState, boolean favorited) {
        List<String> tags = entity.getTags() == null || entity.getTags().isBlank() ? List.of() : Arrays.stream(entity.getTags().split(",")).map(String::trim).filter(s -> !s.isEmpty()).toList();
        int submissions = stats == null ? 0 : ((Number)stats.getOrDefault("submissions", 0)).intValue();
        int passRate = stats == null ? 0 : ((Number)stats.getOrDefault("pass_rate", 0)).intValue();
        String status = "TODO";
        if (userState != null) {
            status = userState == 2 ? "ACCEPTED" : "FAILED";
        }
        return new ProblemResponse(entity.getId(), entity.getTitle(), entity.getDifficulty(), tags, passRate, submissions, status, HtmlSanitizer.cleanDescription(entity.getDescription()), entity.getSampleInput(), entity.getSampleOutput(), favorited);
    }

    private SubmissionResponse rowToSubmission(Map<String, Object> row) {
        Object submittedAt = row.get("submitted_at");
        String submittedStr = null;
        if (submittedAt instanceof LocalDateTime) {
            LocalDateTime ldt = (LocalDateTime)submittedAt;
            submittedStr = ldt.format(TS_FMT);
        } else if (submittedAt instanceof Timestamp) {
            Timestamp ts = (Timestamp)submittedAt;
            submittedStr = ts.toLocalDateTime().format(TS_FMT);
        } else if (submittedAt != null) {
            submittedStr = submittedAt.toString();
        }
        return new SubmissionResponse(((Number)row.get("id")).longValue(), row.get("problem_id") == null ? null : Long.valueOf(((Number)row.get("problem_id")).longValue()), (String)row.get("problem_title"), row.get("user_id") == null ? null : Long.valueOf(((Number)row.get("user_id")).longValue()), (String)row.get("user_name"), (String)row.get("status"), row.get("score") == null ? 0 : ((Number)row.get("score")).intValue(), row.get("runtime_ms") == null ? 0 : ((Number)row.get("runtime_ms")).intValue(), submittedStr, (String)row.get("message"));
    }

    private Map<Long, Map<String, Object>> statsByIds(List<Long> ids) {
        if (ids.isEmpty()) {
            return Map.of();
        }
        return this.problemMapper.selectStatsByIds(ids).stream().collect(Collectors.toMap(row -> ((Number)row.get("problem_id")).longValue(), row -> row));
    }

    private Map<Long, Integer> userStateByIds(Long userId, List<Long> ids) {
        if (userId == null || userId <= 0L || ids.isEmpty()) {
            return Map.of();
        }
        return this.problemMapper.selectUserStateByIds(userId, ids).stream().collect(Collectors.toMap(row -> ((Number)row.get("problem_id")).longValue(), row -> ((Number)row.get("best_state")).intValue()));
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

