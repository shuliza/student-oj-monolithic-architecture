package com.studentoj.judge.dto;

import com.studentoj.sandbox.dto.SandboxExecuteResponse;
import java.util.List;
import java.util.Map;

/** A failed submission keeps all case outcomes, including the cases that passed. */
public record TestcaseResult(int ordinal, String label, String status, Integer runtimeMs,
                             String message, Boolean match, List<String> columns,
                             List<Map<String, Object>> rows, List<String> expectedColumns,
                             List<Map<String, Object>> expectedRows) {
    public static TestcaseResult from(int ordinal, SandboxExecuteResponse response) {
        String label = switch (ordinal) {
            case 1 -> "基础测试集";
            case 2 -> "边界测试集一";
            default -> "边界测试集二";
        };
        if (response == null) {
            return new TestcaseResult(ordinal, label, "RUNTIME_ERROR", 0, "沙箱无响应", false,
                    List.of(), List.of(), List.of(), List.of());
        }
        return new TestcaseResult(ordinal, label, response.status(), response.runtimeMs(),
                response.message(), response.match(), response.columns(), response.rows(),
                response.expectedColumns(), response.expectedRows());
    }
}
