package com.studentoj.notification.config;

import static org.mockito.ArgumentMatchers.contains;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;

import org.junit.jupiter.api.Test;
import org.springframework.jdbc.core.JdbcTemplate;

class NotificationSchemaMigrationTests {
    @Test
    void startupBackfillsLegacyTicketNotificationRecipients() {
        JdbcTemplate jdbc = mock(JdbcTemplate.class);
        when(jdbc.queryForObject(org.mockito.ArgumentMatchers.anyString(),
                org.mockito.ArgumentMatchers.eq(Integer.class),
                org.mockito.ArgumentMatchers.any(), org.mockito.ArgumentMatchers.any()))
                .thenReturn(1);

        new NotificationSchemaMigration(jdbc).migrateBeforeSchedulersStart();

        verify(jdbc).update(contains("UPDATE notification n JOIN ticket t"));
    }
}
