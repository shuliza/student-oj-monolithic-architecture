package com.studentoj.ticket.mapper;

import static org.junit.jupiter.api.Assertions.assertTrue;

import org.apache.ibatis.annotations.Select;
import org.junit.jupiter.api.Test;

class TicketMapperSqlTests {
    @Test
    void detailQueryUsesCurrentClosedAtAndOriginalContentColumns() throws Exception {
        String sql = String.join(" ", TicketMapper.class.getMethod("selectById", Long.class).getAnnotation(Select.class).value());

        assertTrue(sql.contains("original_content AS originalContent"));
        assertTrue(sql.contains("closed_at AS closedAt"));
        assertTrue(!sql.contains("resolved_at"));
    }
}
