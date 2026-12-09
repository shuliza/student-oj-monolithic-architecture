/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  org.slf4j.Logger
 *  org.slf4j.LoggerFactory
 *  org.springframework.beans.factory.annotation.Value
 *  org.springframework.stereotype.Service
 */
package com.studentoj.ai.service;

import com.studentoj.ai.client.DeepSeekClient;
import com.studentoj.ai.dto.AiSuggestionRequest;
import com.studentoj.ai.dto.AiSuggestionResponse;
import com.studentoj.ai.entity.AiSuggestionEntity;
import com.studentoj.ai.mapper.AiSuggestionMapper;
import com.studentoj.ai.service.RuleSuggestionGenerator;
import java.time.LocalDateTime;
import java.time.format.DateTimeFormatter;
import java.util.List;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Service;

@Service
public class AiService {
    private static final Logger log = LoggerFactory.getLogger(AiService.class);
    private static final DateTimeFormatter TS_FMT = DateTimeFormatter.ofPattern("yyyy-MM-dd HH:mm");
    private final AiSuggestionMapper mapper;
    private final RuleSuggestionGenerator generator;
    private final DeepSeekClient deepSeekClient;
    private final String mode;

    public AiService(AiSuggestionMapper mapper, RuleSuggestionGenerator generator, DeepSeekClient deepSeekClient, @Value(value="${studentoj.ai.mode:auto}") String mode) {
        this.mapper = mapper;
        this.generator = generator;
        this.deepSeekClient = deepSeekClient;
        this.mode = mode == null ? "auto" : mode.trim().toLowerCase();
    }

    public AiSuggestionResponse generate(Long userId, AiSuggestionRequest request) {
        String suggestion = this.resolveSuggestion(request);
        AiSuggestionEntity entity = new AiSuggestionEntity();
        entity.setUserId(userId == null ? 0L : userId);
        entity.setSubmissionId(request.submissionId());
        entity.setProblemId(request.problemId());
        entity.setSuggestion(suggestion);
        entity.setCreatedAt(LocalDateTime.now());
        this.mapper.insert(entity);
        return this.toResponse(entity);
    }

    private String resolveSuggestion(AiSuggestionRequest request) {
        block3: {
            boolean useDeepSeek;
            boolean bl = useDeepSeek = ("deepseek".equals(this.mode) || "auto".equals(this.mode)) && this.deepSeekClient.isConfigured();
            if (useDeepSeek) {
                try {
                    return this.deepSeekClient.generate(request);
                }
                catch (Exception e) {
                    log.warn("DeepSeek \u8c03\u7528\u5931\u8d25\uff0c\u56de\u9000\u89c4\u5219\u751f\u6210\u5668: {}", (Object)e.getMessage());
                    if (!"deepseek".equals(this.mode)) break block3;
                    return "AI \u670d\u52a1\u6682\u65f6\u4e0d\u53ef\u7528\uff0c\u8bf7\u7a0d\u540e\u91cd\u8bd5\u3002\u7cfb\u7edf\u63d0\u793a\uff1a" + this.generator.generate(request);
                }
            }
        }
        return this.generator.generate(request);
    }

    public List<AiSuggestionResponse> history(Long userId, Long problemId) {
        if (userId == null || userId <= 0L || problemId == null || problemId <= 0L) {
            return List.of();
        }
        return this.mapper.selectLatestByUserAndProblem(userId, problemId).stream().map(this::toResponse).toList();
    }

    private AiSuggestionResponse toResponse(AiSuggestionEntity entity) {
        return new AiSuggestionResponse(entity.getId(), entity.getUserId(), entity.getSubmissionId(), entity.getProblemId(), entity.getSuggestion(), entity.getCreatedAt() == null ? null : entity.getCreatedAt().format(TS_FMT));
    }
}

