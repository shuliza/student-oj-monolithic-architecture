package com.studentoj.ticket.config;

import static org.mockito.ArgumentMatchers.anyString;
import static org.mockito.ArgumentMatchers.eq;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;

import org.junit.jupiter.api.Test;
import org.springframework.jdbc.core.JdbcTemplate;

class TicketSchemaMigrationTests {
    @Test
    void addsAndBackfillsOriginalDescriptionForExistingTicketTables() {
        JdbcTemplate jdbc = mock(JdbcTemplate.class);
        when(jdbc.queryForObject(anyString(), eq(Integer.class), any(Object[].class))).thenReturn(0);

        new TicketSchemaMigration(jdbc).migrate();

        verify(jdbc).execute("ALTER TABLE ticket ADD COLUMN closed_at DATETIME NULL");
        verify(jdbc).execute("ALTER TABLE ticket ADD COLUMN original_content LONGTEXT NULL AFTER content");
        verify(jdbc).execute("UPDATE ticket SET original_content = content WHERE original_content IS NULL");
        verify(jdbc).execute("ALTER TABLE ticket MODIFY COLUMN original_content LONGTEXT NOT NULL");
    }

    @Test
    void renamesLegacyResolvedAtColumn() {
        JdbcTemplate jdbc = mock(JdbcTemplate.class);
        when(jdbc.queryForObject(anyString(), eq(Integer.class), any(Object[].class))).thenAnswer(invocation -> {
            String column = invocation.getArgument(3);
            return "resolved_at".equals(column) ? 1 : 0;
        });

        new TicketSchemaMigration(jdbc).migrate();

        verify(jdbc).execute("ALTER TABLE ticket CHANGE COLUMN resolved_at closed_at DATETIME NULL");
    }
}
