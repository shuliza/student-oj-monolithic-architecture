package com.studentoj.judge.service;

import com.fasterxml.jackson.core.JsonProcessingException;
import com.fasterxml.jackson.core.type.TypeReference;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.studentoj.judge.dto.TestcaseResult;
import com.studentoj.judge.mapper.JudgeDetailMapper;
import java.util.List;
import org.springframework.context.annotation.DependsOn;
import org.springframework.stereotype.Service;

@Service
@DependsOn("judgeDetailSchemaMigration")
public class JudgeDetailStore {
    private final JudgeDetailMapper mapper;
    private final ObjectMapper json;

    public JudgeDetailStore(JudgeDetailMapper mapper, ObjectMapper json) {
        this.mapper = mapper;
        this.json = json;
    }

    public void save(Long submissionId, List<TestcaseResult> cases) {
        if (cases == null || cases.isEmpty()) {
            mapper.delete(submissionId);
            return;
        }
        try {
            mapper.save(submissionId, json.writeValueAsString(cases));
        } catch (JsonProcessingException e) {
            throw new IllegalStateException("无法保存测试集结果", e);
        }
    }

    public List<TestcaseResult> load(Long submissionId, String status) {
        // Also prevents exposing stale failures after a successful rejudge.
        if ("ACCEPTED".equals(status)) return List.of();
        String payload = mapper.select(submissionId);
        if (payload == null || payload.isBlank()) return List.of();
        try {
            return json.readValue(payload, new TypeReference<List<TestcaseResult>>() { });
        } catch (JsonProcessingException e) {
            throw new IllegalStateException("无法读取测试集结果", e);
        }
    }
}
