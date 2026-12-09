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
@Order(value=90)
public class ProblemSchemaMigration
implements ApplicationRunner {
    private final JdbcTemplate jdbcTemplate;

    public ProblemSchemaMigration(JdbcTemplate jdbcTemplate) {
        this.jdbcTemplate = jdbcTemplate;
    }

    public void run(ApplicationArguments args) {
        this.addColumnIfMissing("source", "VARCHAR(64) NOT NULL DEFAULT 'builtin'");
        this.addColumnIfMissing("source_id", "VARCHAR(128) NULL");
        this.addColumnIfMissing("source_level", "TINYINT NULL");
        this.widenTextColumns();
    }

    private void widenTextColumns() {
        this.widenColumnIfNeeded("problem", "init_sql");
        this.widenColumnIfNeeded("problem", "answer_sql");
        this.widenColumnIfNeeded("problem_testcase", "init_sql");
    }

    private void widenColumnIfNeeded(String table, String column) {
        String dataType = (String)this.jdbcTemplate.query("SELECT data_type FROM information_schema.columns WHERE table_schema = DATABASE() AND table_name = ? AND column_name = ?", resultSet -> resultSet.next() ? resultSet.getString(1) : null, new Object[]{table, column});
        if (dataType == null || "longtext".equalsIgnoreCase(dataType)) {
            return;
        }
        this.jdbcTemplate.execute("ALTER TABLE " + table + " MODIFY COLUMN " + column + " LONGTEXT");
    }

    private void addColumnIfMissing(String column, String definition) {
        Integer count = (Integer)this.jdbcTemplate.queryForObject("SELECT COUNT(*) FROM information_schema.columns WHERE table_schema = DATABASE() AND table_name = 'problem' AND column_name = ?", Integer.class, new Object[]{column});
        if (count != null && count > 0) {
            return;
        }
        this.jdbcTemplate.execute("ALTER TABLE problem ADD COLUMN " + column + " " + definition);
    }
}

