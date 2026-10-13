package com.studentoj.problem.config;

import org.springframework.boot.ApplicationArguments;
import org.springframework.boot.ApplicationRunner;
import org.springframework.core.annotation.Order;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Component;

/**
 * Replaces the original LeetCode function-parameter exercise with the form
 * this OJ can actually execute: a fixed second-highest distinct salary query.
 * The submission interface accepts one SQL statement and has no runtime
 * function-argument channel, so exposing an unbound n made the old exercise
 * impossible to solve reliably.
 */
@Component
@Order(95)
public class FixedSecondHighestSalaryMigration implements ApplicationRunner {
    private static final String TITLE = "第二高的薪水（固定 n=2）";
    private static final String DESCRIPTION = """
            ## 题目要求

            表：`Employee`

            | 列名 | 类型 |
            | --- | --- |
            | id | INT |
            | salary | INT |

            `id` 是主键。请查询 `Employee` 表中**第二高的不同工资**。如果不存在第二个不同的工资，返回 `NULL`。

            本平台把 n 固定为 2。提交时只执行你编写的一条 `SELECT` 或 `WITH` 查询，不会额外传入函数参数，也不要求创建 `getNthHighestSalary(n)` 函数。

            示例数据为工资 100、200、300，结果列名为 `second_highest_salary`，结果为 200。

            ## 返回结果

            只返回一列 `second_highest_salary`，没有第二高工资时该列值为 `NULL`。

            请只提交一条 `SELECT` 或 `WITH` 查询，不要修改数据。
            """;
    private static final String ANSWER = "SELECT (\n"
            + "  SELECT DISTINCT Salary\n"
            + "  FROM Employee\n"
            + "  ORDER BY Salary DESC\n"
            + "  LIMIT 1 OFFSET 1\n"
            + ") AS second_highest_salary";
    private static final String SAMPLE_INPUT = "Employee =\n"
            + "+----+--------+\n"
            + "| id | salary |\n"
            + "+----+--------+\n"
            + "| 1  | 100    |\n"
            + "| 2  | 200    |\n"
            + "| 3  | 300    |\n"
            + "+----+--------+";
    private static final String SAMPLE_OUTPUT = "+----------------------+\n"
            + "| second_highest_salary |\n"
            + "+----------------------+\n"
            + "| 200                  |\n"
            + "+----------------------+";

    private final JdbcTemplate jdbc;

    public FixedSecondHighestSalaryMigration(JdbcTemplate jdbc) {
        this.jdbc = jdbc;
    }

    @Override
    public void run(ApplicationArguments args) {
        jdbc.update("UPDATE problem SET title = ?, description = ?, answer_sql = ?, sample_input = ?, sample_output = ? WHERE id = 3",
                TITLE, DESCRIPTION, ANSWER, SAMPLE_INPUT, SAMPLE_OUTPUT);
    }
}
