package com.studentoj.notification.config;

import org.springframework.boot.ApplicationArguments;
import org.springframework.boot.ApplicationRunner;
import org.springframework.core.annotation.Order;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Component;
import jakarta.annotation.PostConstruct;
import org.springframework.context.annotation.DependsOn;

@Component
@Order(70)
@DependsOn("ticketSchemaMigration")
public class NotificationSchemaMigration implements ApplicationRunner {
    private final JdbcTemplate jdbc;
    public NotificationSchemaMigration(JdbcTemplate jdbc) { this.jdbc = jdbc; }
    /**
     * ApplicationRunner runs after the scheduler has already been registered.
     * Creating the tables during bean initialization removes the startup race
     * on databases upgraded from a release that predates notifications.
     */
    @PostConstruct
    public void migrateBeforeSchedulersStart() {
        jdbc.execute("CREATE TABLE IF NOT EXISTS notification (id BIGINT NOT NULL AUTO_INCREMENT, title VARCHAR(200) NOT NULL, content LONGTEXT NOT NULL, publish_at DATETIME NULL, status VARCHAR(16) NOT NULL DEFAULT 'DRAFT', created_by BIGINT NOT NULL, created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP, updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP, PRIMARY KEY (id), KEY idx_notification_publish (status, publish_at), KEY idx_notification_creator (created_by)) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4");
        addColumnIfMissing("notification", "link", "VARCHAR(500) NULL");
        addColumnIfMissing("notification", "recipient_user_id", "BIGINT NULL");
        jdbc.execute("CREATE TABLE IF NOT EXISTS notification_read (user_id BIGINT NOT NULL, notification_id BIGINT NOT NULL, read_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP, PRIMARY KEY (user_id, notification_id), KEY idx_notification_read_notification (notification_id)) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4");
        // Notifications created before recipient_user_id existed can be recovered
        // from their ticket link. Keep unresolvable legacy ticket notices hidden
        // from students; public teacher announcements remain unaffected.
        jdbc.update("UPDATE notification n JOIN ticket t ON t.id = CAST(REGEXP_SUBSTR(n.link, '[0-9]+$') AS UNSIGNED) "
                + "SET n.recipient_user_id = t.student_id "
                + "WHERE n.recipient_user_id IS NULL AND n.link REGEXP '^/student/tickets\\\\?ticketId=[0-9]+$'");
    }

    private void addColumnIfMissing(String table, String column, String definition) {
        Integer count = jdbc.queryForObject("SELECT COUNT(*) FROM information_schema.columns WHERE table_schema = DATABASE() AND table_name = ? AND column_name = ?", Integer.class, table, column);
        if (count != null && count == 0) jdbc.execute("ALTER TABLE " + table + " ADD COLUMN " + column + " " + definition);
    }

    @Override public void run(ApplicationArguments args) {
        // Kept as an idempotent compatibility hook for callers that explicitly
        // invoke ApplicationRunner during tests or maintenance startup.
        migrateBeforeSchedulersStart();
    }
}
