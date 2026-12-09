/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  jakarta.annotation.PostConstruct
 *  org.springframework.jdbc.core.JdbcTemplate
 *  org.springframework.stereotype.Component
 */
package com.studentoj.problem.config;

import jakarta.annotation.PostConstruct;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Component;

@Component
public class ProblemFavoriteSchemaMigration {
    private final JdbcTemplate jdbcTemplate;

    public ProblemFavoriteSchemaMigration(JdbcTemplate jdbcTemplate) {
        this.jdbcTemplate = jdbcTemplate;
    }

    @PostConstruct
    public void migrate() {
        this.jdbcTemplate.execute("CREATE TABLE IF NOT EXISTS problem_favorite (\n  user_id BIGINT NOT NULL,\n  problem_id BIGINT NOT NULL,\n  PRIMARY KEY (user_id, problem_id),\n  FOREIGN KEY (user_id) REFERENCES `user`(id) ON DELETE CASCADE,\n  FOREIGN KEY (problem_id) REFERENCES problem(id) ON DELETE CASCADE\n) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4\n");
    }
}

