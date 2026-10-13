package com.studentoj.problem.config;

import org.springframework.boot.ApplicationArguments;
import org.springframework.boot.ApplicationRunner;
import org.springframework.core.annotation.Order;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Component;

/** Adds query-bank provenance columns to databases created before the expansion. */
@Component
@Order(90)
public class ProblemSchemaMigration implements ApplicationRunner {
    private final JdbcTemplate jdbcTemplate;

    public ProblemSchemaMigration(JdbcTemplate jdbcTemplate) {
        this.jdbcTemplate = jdbcTemplate;
    }

    @Override
    public void run(ApplicationArguments args) {
        addColumnIfMissing("source", "VARCHAR(64) NOT NULL DEFAULT 'builtin'");
        addColumnIfMissing("source_id", "VARCHAR(128) NULL");
        addColumnIfMissing("source_level", "TINYINT NULL");
        widenTextColumns();
    }

    private void widenTextColumns() {
        widenColumnIfNeeded("problem", "init_sql");
        widenColumnIfNeeded("problem", "answer_sql");
        widenColumnIfNeeded("problem_testcase", "init_sql");
    }

    private void widenColumnIfNeeded(String table, String column) {
        String dataType = jdbcTemplate.query(
                "SELECT data_type FROM information_schema.columns "
                        + "WHERE table_schema = DATABASE() AND table_name = ? AND column_name = ?",
                resultSet -> resultSet.next() ? resultSet.getString(1) : null,
                table,
                column);
        if (dataType == null || "longtext".equalsIgnoreCase(dataType)) {
            return;
        }
        jdbcTemplate.execute("ALTER TABLE " + table + " MODIFY COLUMN " + column + " LONGTEXT");
    }

    private void addColumnIfMissing(String column, String definition) {
        Integer count = jdbcTemplate.queryForObject(
                "SELECT COUNT(*) FROM information_schema.columns "
                        + "WHERE table_schema = DATABASE() AND table_name = 'problem' AND column_name = ?",
                Integer.class,
                column);
        if (count != null && count > 0) {
            return;
        }
        jdbcTemplate.execute("ALTER TABLE problem ADD COLUMN " + column + " " + definition);
    }
}
