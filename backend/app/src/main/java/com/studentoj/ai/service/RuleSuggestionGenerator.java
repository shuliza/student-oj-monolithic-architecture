/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  org.springframework.stereotype.Component
 */
package com.studentoj.ai.service;

import com.studentoj.ai.dto.AiSuggestionRequest;
import org.springframework.stereotype.Component;

@Component
public class RuleSuggestionGenerator {
    public String generate(AiSuggestionRequest request) {
        String status = this.firstNonBlank(request.status(), request.judgeStatus()).toUpperCase();
        String sql = this.firstNonBlank(request.studentSql(), request.sqlContent()).toLowerCase();
        String error = this.firstNonBlank(request.errorMessage(), "");
        if ("ACCEPTED".equals(status)) {
            return "SQL \u5df2\u901a\u8fc7\u3002\u8fdb\u9636\u5efa\u8bae\uff1a\u4f7f\u7528 EXPLAIN \u89c2\u5bdf\u6267\u884c\u8ba1\u5212\uff0c\u4f18\u5148\u68c0\u67e5 JOIN \u5b57\u6bb5\u548c WHERE \u8fc7\u6ee4\u5b57\u6bb5\u662f\u5426\u9002\u5408\u5efa\u7acb\u7d22\u5f15\uff1b\u540c\u65f6\u4fdd\u6301\u5217\u540d\u522b\u540d\u6e05\u6670\uff0c\u63d0\u5347\u53ef\u8bfb\u6027\u3002";
        }
        if ("WRONG_ANSWER".equals(status) || "WA".equals(status)) {
            if (sql.contains("avg(") && !sql.contains("group by")) {
                return "\u7ed3\u679c\u4e0d\u6b63\u786e\u3002\u4f60\u4f7f\u7528\u4e86\u805a\u5408\u51fd\u6570\uff0c\u4f46 SQL \u4e2d\u7f3a\u5c11 GROUP BY\uff0c\u8bf7\u786e\u8ba4\u662f\u5426\u9700\u8981\u6309\u8bfe\u7a0b\u3001\u5b66\u751f\u6216\u9898\u76ee\u8981\u6c42\u7684\u7ef4\u5ea6\u5206\u7ec4\u3002";
            }
            if (sql.contains("order by")) {
                return "\u7ed3\u679c\u4e0d\u6b63\u786e\u3002\u8bf7\u68c0\u67e5 ORDER BY \u7684\u6392\u5e8f\u5b57\u6bb5\u548c\u5347\u964d\u5e8f\u662f\u5426\u4e0e\u9898\u76ee\u8981\u6c42\u4e00\u81f4\uff0c\u90e8\u5206\u9898\u76ee\u4f1a\u4e25\u683c\u6bd4\u8f83\u7ed3\u679c\u987a\u5e8f\u3002";
            }
            if (sql.contains("join") && !sql.contains(" on ")) {
                return "\u7ed3\u679c\u4e0d\u6b63\u786e\u3002JOIN \u8bed\u53e5\u7f3a\u5c11\u660e\u786e\u7684 ON \u6761\u4ef6\uff0c\u8bf7\u68c0\u67e5\u4e24\u5f20\u8868\u4e4b\u95f4\u7684\u5173\u8054\u5b57\u6bb5\u662f\u5426\u6b63\u786e\u3002";
            }
            if (!sql.contains("join") && (sql.contains("student") || sql.contains("score") || sql.contains("enroll"))) {
                return "\u7ed3\u679c\u4e0d\u6b63\u786e\u3002\u8bf7\u786e\u8ba4\u9898\u76ee\u662f\u5426\u9700\u8981\u591a\u8868\u8fde\u63a5\uff0c\u91cd\u70b9\u68c0\u67e5\u8868\u540d\u3001\u5b57\u6bb5\u540d\u3001\u8fde\u63a5\u6761\u4ef6\u548c\u7b5b\u9009\u6761\u4ef6\u3002";
            }
            return "\u7ed3\u679c\u4e0d\u6b63\u786e\u3002\u5efa\u8bae\u9010\u9879\u6838\u5bf9 SELECT \u8f93\u51fa\u5217\u3001WHERE \u6761\u4ef6\u3001GROUP BY \u5206\u7ec4\u3001ORDER BY \u6392\u5e8f\u4ee5\u53ca\u9898\u76ee\u8981\u6c42\u7684\u522b\u540d\u3002";
        }
        if ("RUNTIME_ERROR".equals(status) || "RE".equals(status)) {
            if (!error.isBlank()) {
                return "SQL \u6267\u884c\u5f02\u5e38\u3002\u9519\u8bef\u4fe1\u606f\uff1a" + error + "\u3002\u8bf7\u4f18\u5148\u68c0\u67e5\u8be5\u4f4d\u7f6e\u9644\u8fd1\u7684\u5173\u952e\u5b57\u3001\u62ec\u53f7\u3001\u9017\u53f7\u3001\u8868\u540d\u548c\u5b57\u6bb5\u540d\u3002";
            }
            return "SQL \u6267\u884c\u5f02\u5e38\u3002\u8bf7\u68c0\u67e5\u8bed\u6cd5\u7ed3\u6784\u3001\u8868\u540d\u5b57\u6bb5\u540d\u662f\u5426\u5b58\u5728\uff0c\u4ee5\u53ca\u51fd\u6570\u548c\u7a97\u53e3\u8bed\u53e5\u7684\u5199\u6cd5\u662f\u5426\u88ab\u5f53\u524d MySQL \u7248\u672c\u652f\u6301\u3002";
        }
        if ("TIME_LIMIT".equals(status) || "TLE".equals(status)) {
            return "SQL \u6267\u884c\u8d85\u65f6\u3002\u5efa\u8bae\u51cf\u5c11\u65e0\u6761\u4ef6\u7b1b\u5361\u5c14\u79ef\uff0c\u8865\u5145 JOIN \u6761\u4ef6\uff0c\u907f\u514d\u5728\u5927\u7ed3\u679c\u96c6\u4e0a\u505a\u4e0d\u5fc5\u8981\u7684\u6392\u5e8f\u6216\u91cd\u590d\u5b50\u67e5\u8be2\u3002";
        }
        return "\u5efa\u8bae\u68c0\u67e5\u8868\u540d\u3001\u5b57\u6bb5\u540d\u3001\u8fde\u63a5\u6761\u4ef6\u3001\u7b5b\u9009\u6761\u4ef6\u548c\u7ed3\u679c\u5217\u522b\u540d\uff1b\u5982\u679c\u4ecd\u4e0d\u901a\u8fc7\uff0c\u53ef\u5148\u7528\u5c0f\u6837\u4f8b\u624b\u5de5\u63a8\u5bfc\u671f\u671b\u8f93\u51fa\uff0c\u518d\u5bf9\u7167 SQL \u7ed3\u679c\u3002";
    }

    private String firstNonBlank(String first, String second) {
        if (first != null && !first.isBlank()) {
            return first.trim();
        }
        return second == null ? "" : second.trim();
    }
}

