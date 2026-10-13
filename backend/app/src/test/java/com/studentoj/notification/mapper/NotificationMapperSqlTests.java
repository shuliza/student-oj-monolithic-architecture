package com.studentoj.notification.mapper;

import static org.junit.jupiter.api.Assertions.assertTrue;

import java.lang.reflect.Method;
import org.apache.ibatis.annotations.Select;
import org.junit.jupiter.api.Test;

class NotificationMapperSqlTests {
    @Test
    void studentQueriesDoNotBroadcastUnassignedTicketNotifications() throws Exception {
        String listSql = String.join(" ", NotificationMapper.class
                .getMethod("selectVisibleWithRead", Long.class, java.time.LocalDateTime.class, int.class)
                .getAnnotation(Select.class).value());
        String countSql = String.join(" ", NotificationMapper.class
                .getMethod("countUnread", Long.class, java.time.LocalDateTime.class)
                .getAnnotation(Select.class).value());

        for (String sql : new String[] { listSql, countSql }) {
            assertTrue(sql.contains("n.recipient_user_id = #{userId}"));
            assertTrue(sql.contains("n.link IS NULL OR n.link NOT REGEXP"));
            assertTrue(sql.contains("n.title NOT IN ('工单已解决', '工单已驳回')"));
        }
    }
}
