package com.studentoj.notification.mapper;

import static org.junit.jupiter.api.Assertions.*;

import com.studentoj.notification.config.NotificationSchemaMigration;
import com.studentoj.notification.service.NotificationService;
import java.time.LocalDateTime;
import java.util.Set;
import java.util.stream.Collectors;
import org.apache.ibatis.datasource.unpooled.UnpooledDataSource;
import org.apache.ibatis.mapping.Environment;
import org.apache.ibatis.session.Configuration;
import org.apache.ibatis.session.SqlSessionFactoryBuilder;
import org.apache.ibatis.transaction.jdbc.JdbcTransactionFactory;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.condition.EnabledIfEnvironmentVariable;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.web.server.ResponseStatusException;

/** Real MySQL + MyBatis tests. Use a dedicated, disposable database, never student_oj. */
@EnabledIfEnvironmentVariable(named = "NOTIFICATION_TEST_JDBC_URL", matches = ".+")
class NotificationPrivacyIntegrationTests {
    @Test
    void solvedAndRejectedTicketsArePrivateAcrossListCountReadAndLegacyMigration() {
        String url = System.getenv("NOTIFICATION_TEST_JDBC_URL");
        assertTrue(url.contains("/notification_privacy_test"), "A dedicated test database is required");
        var source = new UnpooledDataSource("com.mysql.cj.jdbc.Driver", url,
                System.getenv("NOTIFICATION_TEST_DB_USER"), System.getenv("NOTIFICATION_TEST_DB_PASSWORD"));
        JdbcTemplate jdbc = new JdbcTemplate(source);
        assertEquals("notification_privacy_test", jdbc.queryForObject("SELECT DATABASE()", String.class),
                "Refusing to alter a database other than the dedicated test database");
        jdbc.execute("CREATE TABLE IF NOT EXISTS ticket (id BIGINT PRIMARY KEY, student_id BIGINT NOT NULL)");
        NotificationSchemaMigration migration = new NotificationSchemaMigration(jdbc);
        migration.migrateBeforeSchedulersStart();
        jdbc.update("DELETE FROM notification_read");
        jdbc.update("DELETE FROM notification");
        jdbc.update("DELETE FROM ticket");
        var config = new Configuration(new Environment("privacy-test", new JdbcTransactionFactory(), source));
        config.setMapUnderscoreToCamelCase(true);
        config.addMapper(NotificationMapper.class);
        try (var session = new SqlSessionFactoryBuilder().build(config).openSession(true)) {
            var mapper = session.getMapper(NotificationMapper.class);
            var service = new NotificationService(mapper);
            service.createTicketStatusNotification(17L, 42L, "RESOLVED", 5L);
            service.createTicketStatusNotification(17L, 43L, "REJECTED", 5L);
            service.createTicketStatusNotification(18L, 44L, "RESOLVED", 5L);
            long publicId = service.create(new com.studentoj.notification.dto.NotificationRequest(
                    "课程公告", "所有学生可见", null, "PUBLISHED"), 5L).id();

            var a = service.studentList(17L, 100);
            var b = service.studentList(18L, 100);
            assertEquals(Set.of("/student/tickets?ticketId=42", "/student/tickets?ticketId=43"),
                    a.stream().filter(n -> n.link() != null).map(n -> n.link()).collect(Collectors.toSet()));
            assertEquals(Set.of("/student/tickets?ticketId=44"),
                    b.stream().filter(n -> n.link() != null).map(n -> n.link()).collect(Collectors.toSet()));
            assertEquals(3, service.unreadCount(17L));
            assertEquals(2, service.unreadCount(18L));
            assertEquals(1, service.unreadCount(19L));
            assertEquals(Set.of(publicId), service.teacherList().stream().map(n -> n.id()).collect(Collectors.toSet()));
            long aNoticeId = a.stream().filter(n -> "/student/tickets?ticketId=42".equals(n.link())).findFirst().orElseThrow().id();
            var error = assertThrows(ResponseStatusException.class, () -> service.markRead(18L, aNoticeId));
            assertEquals(404, error.getStatusCode().value());
            assertEquals(0, jdbc.queryForObject("SELECT COUNT(*) FROM notification_read WHERE user_id = 18", Integer.class));
            service.markRead(17L, aNoticeId);
            service.markRead(17L, aNoticeId); // Idempotent; B's count is unchanged.
            assertEquals(2, service.unreadCount(17L));
            assertEquals(2, service.unreadCount(18L));
            assertTrue(service.studentList(17L, 100).stream().filter(n -> n.id() == aNoticeId).findFirst().orElseThrow().read());

            jdbc.update("INSERT INTO ticket(id, student_id) VALUES (45, 17)");
            jdbc.update("INSERT INTO notification(title, content, link, status, created_by) VALUES "
                    + "('历史工单通知', '旧数据', '/student/tickets?ticketId=45', 'PUBLISHED', 5), "
                    + "('历史工单通知', '孤立数据', '/student/tickets?ticketId=999', 'PUBLISHED', 5), "
                    + "('工单已解决', '没有链接的旧数据', NULL, 'PUBLISHED', 5)");
            migration.migrateBeforeSchedulersStart();
            migration.migrateBeforeSchedulersStart(); // Repeat migration safely.
            assertEquals(17L, jdbc.queryForObject("SELECT recipient_user_id FROM notification WHERE link = '/student/tickets?ticketId=45'", Long.class));
            assertEquals(3, service.unreadCount(17L));
            assertEquals(2, service.unreadCount(18L));
            assertEquals(1, service.teacherList().size());
            assertFalse(service.studentList(18L, 100).stream().anyMatch(n -> "历史工单通知".equals(n.title())));

            jdbc.update("INSERT INTO notification(title, content, recipient_user_id, status, publish_at, created_by) VALUES "
                    + "('私人草稿', '未发布', 17, 'DRAFT', NULL, 5), "
                    + "('未来通知', '尚未生效', 17, 'PUBLISHED', ?, 5)", LocalDateTime.now().plusDays(1));
            for (long id : jdbc.queryForList("SELECT id FROM notification WHERE title IN ('私人草稿', '未来通知')", Long.class)) {
                assertEquals(0, mapper.countVisibleById(17L, id, LocalDateTime.now()));
                assertThrows(ResponseStatusException.class, () -> service.markRead(17L, id));
            }
        } finally {
            jdbc.update("DELETE FROM notification_read");
            jdbc.update("DELETE FROM notification");
            jdbc.update("DELETE FROM ticket");
        }
    }
}
