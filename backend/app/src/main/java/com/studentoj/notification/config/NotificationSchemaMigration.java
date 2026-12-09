/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  jakarta.annotation.PostConstruct
 *  org.springframework.boot.ApplicationArguments
 *  org.springframework.boot.ApplicationRunner
 *  org.springframework.context.annotation.DependsOn
 *  org.springframework.core.annotation.Order
 *  org.springframework.jdbc.core.JdbcTemplate
 *  org.springframework.stereotype.Component
 */
package com.studentoj.notification.config;

import jakarta.annotation.PostConstruct;
import org.springframework.boot.ApplicationArguments;
import org.springframework.boot.ApplicationRunner;
import org.springframework.context.annotation.DependsOn;
import org.springframework.core.annotation.Order;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Component;

@Component
@Order(value=70)
@DependsOn(value={"ticketSchemaMigration"})
public class NotificationSchemaMigration
implements ApplicationRunner {
    private final JdbcTemplate jdbc;

    public NotificationSchemaMigration(JdbcTemplate jdbc) {
        this.jdbc = jdbc;
    }

    @PostConstruct
    public void migrateBeforeSchedulersStart() {
        this.jdbc.execute("CREATE TABLE IF NOT EXISTS notification (id BIGINT NOT NULL AUTO_INCREMENT, title VARCHAR(200) NOT NULL, content LONGTEXT NOT NULL, publish_at DATETIME NULL, status VARCHAR(16) NOT NULL DEFAULT 'DRAFT', created_by BIGINT NOT NULL, created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP, updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP, PRIMARY KEY (id), KEY idx_notification_publish (status, publish_at), KEY idx_notification_creator (created_by)) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4");
        this.addColumnIfMissing("notification", "link", "VARCHAR(500) NULL");
        this.addColumnIfMissing("notification", "recipient_user_id", "BIGINT NULL");
        this.jdbc.execute("CREATE TABLE IF NOT EXISTS notification_read (user_id BIGINT NOT NULL, notification_id BIGINT NOT NULL, read_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP, PRIMARY KEY (user_id, notification_id), KEY idx_notification_read_notification (notification_id)) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4");
        this.jdbc.update("UPDATE notification n JOIN ticket t ON t.id = CAST(REGEXP_SUBSTR(n.link, '[0-9]+$') AS UNSIGNED) SET n.recipient_user_id = t.student_id WHERE n.recipient_user_id IS NULL AND n.link REGEXP '^/student/tickets\\\\?ticketId=[0-9]+$'");
    }

    private void addColumnIfMissing(String table, String column, String definition) {
        Integer count = (Integer)this.jdbc.queryForObject("SELECT COUNT(*) FROM information_schema.columns WHERE table_schema = DATABASE() AND table_name = ? AND column_name = ?", Integer.class, new Object[]{table, column});
        if (count != null && count == 0) {
            this.jdbc.execute("ALTER TABLE " + table + " ADD COLUMN " + column + " " + definition);
        }
    }

    public void run(ApplicationArguments args) {
        this.migrateBeforeSchedulersStart();
    }
}

