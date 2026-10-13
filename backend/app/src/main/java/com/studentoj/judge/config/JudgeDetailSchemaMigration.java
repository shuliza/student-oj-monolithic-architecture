package com.studentoj.judge.config;

import jakarta.annotation.PostConstruct;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Component;

/** Keep large failure payloads out of submission history list queries. */
@Component
public class JudgeDetailSchemaMigration {
    private final JdbcTemplate jdbc;

    public JudgeDetailSchemaMigration(JdbcTemplate jdbc) {
        this.jdbc = jdbc;
    }

    @PostConstruct
    public void migrate() {
        jdbc.execute("CREATE TABLE IF NOT EXISTS submission_judge_detail ("
                + "submission_id BIGINT NOT NULL PRIMARY KEY, result_json LONGTEXT NOT NULL, "
                + "updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP"
                + ") ENGINE=InnoDB DEFAULT CHARSET=utf8mb4");
    }
}
