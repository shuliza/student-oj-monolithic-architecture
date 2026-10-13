package com.studentoj.ticket.config;

import jakarta.annotation.PostConstruct;
import org.springframework.core.annotation.Order;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Component;

/** Creates the ticket tables for existing installations. Every statement is idempotent. */
@Component
@Order(75)
public class TicketSchemaMigration {
    private final JdbcTemplate jdbc;

    public TicketSchemaMigration(JdbcTemplate jdbc) { this.jdbc = jdbc; }

    @PostConstruct
    public void migrate() {
        jdbc.execute("CREATE TABLE IF NOT EXISTS ticket ("
                + "id BIGINT NOT NULL AUTO_INCREMENT, student_id BIGINT NOT NULL, title VARCHAR(200) NOT NULL, "
                + "severity VARCHAR(16) NOT NULL DEFAULT 'SUGGESTION', content LONGTEXT NOT NULL, original_content LONGTEXT NOT NULL, "
                + "status VARCHAR(16) NOT NULL DEFAULT 'UNREVIEWED', handler_id BIGINT NULL, handling_description LONGTEXT NULL, "
                + "created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP, updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP, "
                + "closed_at DATETIME NULL, PRIMARY KEY (id), KEY idx_ticket_student (student_id, updated_at), "
                + "KEY idx_ticket_status (status, severity, updated_at), KEY idx_ticket_handler (handler_id)) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4");
        if (!columnExists("closed_at")) {
            if (columnExists("resolved_at")) {
                jdbc.execute("ALTER TABLE ticket CHANGE COLUMN resolved_at closed_at DATETIME NULL");
            } else {
                jdbc.execute("ALTER TABLE ticket ADD COLUMN closed_at DATETIME NULL");
            }
        }
        if (!columnExists("original_content")) {
            jdbc.execute("ALTER TABLE ticket ADD COLUMN original_content LONGTEXT NULL AFTER content");
            jdbc.execute("UPDATE ticket SET original_content = content WHERE original_content IS NULL");
            jdbc.execute("ALTER TABLE ticket MODIFY COLUMN original_content LONGTEXT NOT NULL");
        }
        jdbc.execute("CREATE TABLE IF NOT EXISTS ticket_attachment ("
                + "id BIGINT NOT NULL AUTO_INCREMENT, ticket_id BIGINT NOT NULL, original_name VARCHAR(255) NOT NULL, "
                + "storage_name VARCHAR(255) NOT NULL, storage_path VARCHAR(512) NOT NULL, content_type VARCHAR(128) NOT NULL, "
                + "file_size BIGINT NOT NULL, created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP, PRIMARY KEY (id), "
                + "KEY idx_ticket_attachment_ticket (ticket_id)) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4");
        jdbc.execute("CREATE TABLE IF NOT EXISTS ticket_status_history ("
                + "id BIGINT NOT NULL AUTO_INCREMENT, ticket_id BIGINT NOT NULL, from_status VARCHAR(16) NULL, "
                + "to_status VARCHAR(16) NOT NULL, changed_by BIGINT NOT NULL, note LONGTEXT NULL, "
                + "created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP, PRIMARY KEY (id), "
                + "KEY idx_ticket_history_ticket (ticket_id, id), KEY idx_ticket_history_actor (changed_by)) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4");
        jdbc.execute("CREATE TABLE IF NOT EXISTS ticket_edit_history ("
                + "id BIGINT NOT NULL AUTO_INCREMENT, ticket_id BIGINT NOT NULL, changed_by BIGINT NOT NULL, "
                + "old_title VARCHAR(200) NOT NULL, new_title VARCHAR(200) NOT NULL, old_severity VARCHAR(16) NOT NULL, new_severity VARCHAR(16) NOT NULL, "
                + "old_content LONGTEXT NOT NULL, new_content LONGTEXT NOT NULL, created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP, "
                + "PRIMARY KEY (id), KEY idx_ticket_edit_ticket (ticket_id, id), KEY idx_ticket_edit_actor (changed_by)) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4");
    }

    private boolean columnExists(String column) {
        Integer count = jdbc.queryForObject("SELECT COUNT(*) FROM information_schema.columns "
                + "WHERE table_schema = DATABASE() AND table_name = ? AND column_name = ?", Integer.class, "ticket", column);
        return count != null && count > 0;
    }
}
