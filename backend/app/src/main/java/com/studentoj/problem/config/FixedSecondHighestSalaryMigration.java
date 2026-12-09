/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  org.springframework.boot.ApplicationArguments
 *  org.springframework.boot.ApplicationRunner
 *  org.springframework.core.annotation.Order
 *  org.springframework.jdbc.core.JdbcTemplate
 *  org.springframework.stereotype.Component
 */
package com.studentoj.problem.config;

import org.springframework.boot.ApplicationArguments;
import org.springframework.boot.ApplicationRunner;
import org.springframework.core.annotation.Order;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Component;

@Component
@Order(value=95)
public class FixedSecondHighestSalaryMigration
implements ApplicationRunner {
    private static final String TITLE = "\u7b2c\u4e8c\u9ad8\u7684\u85aa\u6c34\uff08\u56fa\u5b9a n=2\uff09";
    private static final String DESCRIPTION = "## \u9898\u76ee\u8981\u6c42\n\n\u8868\uff1a`Employee`\n\n| \u5217\u540d | \u7c7b\u578b |\n| --- | --- |\n| id | INT |\n| salary | INT |\n\n`id` \u662f\u4e3b\u952e\u3002\u8bf7\u67e5\u8be2 `Employee` \u8868\u4e2d**\u7b2c\u4e8c\u9ad8\u7684\u4e0d\u540c\u5de5\u8d44**\u3002\u5982\u679c\u4e0d\u5b58\u5728\u7b2c\u4e8c\u4e2a\u4e0d\u540c\u7684\u5de5\u8d44\uff0c\u8fd4\u56de `NULL`\u3002\n\n\u672c\u5e73\u53f0\u628a n \u56fa\u5b9a\u4e3a 2\u3002\u63d0\u4ea4\u65f6\u53ea\u6267\u884c\u4f60\u7f16\u5199\u7684\u4e00\u6761 `SELECT` \u6216 `WITH` \u67e5\u8be2\uff0c\u4e0d\u4f1a\u989d\u5916\u4f20\u5165\u51fd\u6570\u53c2\u6570\uff0c\u4e5f\u4e0d\u8981\u6c42\u521b\u5efa `getNthHighestSalary(n)` \u51fd\u6570\u3002\n\n\u793a\u4f8b\u6570\u636e\u4e3a\u5de5\u8d44 100\u3001200\u3001300\uff0c\u7ed3\u679c\u5217\u540d\u4e3a `second_highest_salary`\uff0c\u7ed3\u679c\u4e3a 200\u3002\n\n## \u8fd4\u56de\u7ed3\u679c\n\n\u53ea\u8fd4\u56de\u4e00\u5217 `second_highest_salary`\uff0c\u6ca1\u6709\u7b2c\u4e8c\u9ad8\u5de5\u8d44\u65f6\u8be5\u5217\u503c\u4e3a `NULL`\u3002\n\n\u8bf7\u53ea\u63d0\u4ea4\u4e00\u6761 `SELECT` \u6216 `WITH` \u67e5\u8be2\uff0c\u4e0d\u8981\u4fee\u6539\u6570\u636e\u3002\n";
    private static final String ANSWER = "SELECT (\n  SELECT DISTINCT Salary\n  FROM Employee\n  ORDER BY Salary DESC\n  LIMIT 1 OFFSET 1\n) AS second_highest_salary";
    private static final String SAMPLE_INPUT = "Employee =\n+----+--------+\n| id | salary |\n+----+--------+\n| 1  | 100    |\n| 2  | 200    |\n| 3  | 300    |\n+----+--------+";
    private static final String SAMPLE_OUTPUT = "+----------------------+\n| second_highest_salary |\n+----------------------+\n| 200                  |\n+----------------------+";
    private final JdbcTemplate jdbc;

    public FixedSecondHighestSalaryMigration(JdbcTemplate jdbc) {
        this.jdbc = jdbc;
    }

    public void run(ApplicationArguments args) {
        this.jdbc.update("UPDATE problem SET title = ?, description = ?, answer_sql = ?, sample_input = ?, sample_output = ? WHERE id = 3", new Object[]{TITLE, DESCRIPTION, ANSWER, SAMPLE_INPUT, SAMPLE_OUTPUT});
    }
}

