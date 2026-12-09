/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  org.apache.ibatis.annotations.Delete
 *  org.apache.ibatis.annotations.Insert
 *  org.apache.ibatis.annotations.Mapper
 *  org.apache.ibatis.annotations.Options
 *  org.apache.ibatis.annotations.Param
 *  org.apache.ibatis.annotations.Select
 *  org.apache.ibatis.annotations.Update
 */
package com.studentoj.notification.mapper;

import com.studentoj.notification.entity.NotificationEntity;
import java.time.LocalDateTime;
import java.util.List;
import java.util.Map;
import org.apache.ibatis.annotations.Delete;
import org.apache.ibatis.annotations.Insert;
import org.apache.ibatis.annotations.Mapper;
import org.apache.ibatis.annotations.Options;
import org.apache.ibatis.annotations.Param;
import org.apache.ibatis.annotations.Select;
import org.apache.ibatis.annotations.Update;

@Mapper
public interface NotificationMapper {
    public static final String PUBLIC_AUDIENCE = "recipient_user_id IS NULL AND (link IS NULL OR link NOT REGEXP '^/student/tickets\\\\?ticketId=[0-9]+$') AND title NOT IN ('\u5de5\u5355\u5df2\u89e3\u51b3', '\u5de5\u5355\u5df2\u9a73\u56de')";
    public static final String STUDENT_VISIBILITY = "n.status = 'PUBLISHED' AND (n.publish_at IS NULL OR n.publish_at <= #{now}) AND (n.recipient_user_id = #{userId} OR (n.recipient_user_id IS NULL AND (n.link IS NULL OR n.link NOT REGEXP '^/student/tickets\\\\?ticketId=[0-9]+$') AND n.title NOT IN ('\u5de5\u5355\u5df2\u89e3\u51b3', '\u5de5\u5355\u5df2\u9a73\u56de'))) ";

    @Select(value={"SELECT id, title, content, link, recipient_user_id AS recipientUserId, publish_at AS publishAt, status, created_at AS createdAt, updated_at AS updatedAt, created_by AS createdBy FROM notification WHERE recipient_user_id IS NULL AND (link IS NULL OR link NOT REGEXP '^/student/tickets\\\\?ticketId=[0-9]+$') AND title NOT IN ('\u5de5\u5355\u5df2\u89e3\u51b3', '\u5de5\u5355\u5df2\u9a73\u56de') ORDER BY COALESCE(publish_at, created_at) DESC, id DESC"})
    public List<NotificationEntity> selectAll();

    @Select(value={"SELECT id, title, content, link, recipient_user_id AS recipientUserId, publish_at AS publishAt, status, created_at AS createdAt, updated_at AS updatedAt, created_by AS createdBy FROM notification WHERE id = #{id}"})
    public NotificationEntity selectById(@Param(value="id") Long var1);

    @Select(value={"SELECT n.id, n.title, n.content, n.link, n.recipient_user_id AS recipientUserId, n.publish_at AS publishAt, n.status, n.created_at AS createdAt, n.updated_at AS updatedAt, n.created_by AS createdBy, CASE WHEN r.user_id IS NULL THEN 0 ELSE 1 END AS readFlag FROM notification n LEFT JOIN notification_read r ON r.notification_id = n.id AND r.user_id = #{userId} WHERE n.status = 'PUBLISHED' AND (n.publish_at IS NULL OR n.publish_at <= #{now}) AND (n.recipient_user_id = #{userId} OR (n.recipient_user_id IS NULL AND (n.link IS NULL OR n.link NOT REGEXP '^/student/tickets\\\\?ticketId=[0-9]+$') AND n.title NOT IN ('\u5de5\u5355\u5df2\u89e3\u51b3', '\u5de5\u5355\u5df2\u9a73\u56de'))) ORDER BY n.publish_at DESC, n.id DESC LIMIT #{limit}"})
    public List<Map<String, Object>> selectVisibleWithRead(@Param(value="userId") Long var1, @Param(value="now") LocalDateTime var2, @Param(value="limit") int var3);

    @Select(value={"SELECT COUNT(*) FROM notification n LEFT JOIN notification_read r ON r.notification_id = n.id AND r.user_id = #{userId} WHERE n.status = 'PUBLISHED' AND (n.publish_at IS NULL OR n.publish_at <= #{now}) AND (n.recipient_user_id = #{userId} OR (n.recipient_user_id IS NULL AND (n.link IS NULL OR n.link NOT REGEXP '^/student/tickets\\\\?ticketId=[0-9]+$') AND n.title NOT IN ('\u5de5\u5355\u5df2\u89e3\u51b3', '\u5de5\u5355\u5df2\u9a73\u56de'))) AND r.user_id IS NULL"})
    public int countUnread(@Param(value="userId") Long var1, @Param(value="now") LocalDateTime var2);

    @Select(value={"SELECT COUNT(*) FROM notification n WHERE n.id = #{id} AND n.status = 'PUBLISHED' AND (n.publish_at IS NULL OR n.publish_at <= #{now}) AND (n.recipient_user_id = #{userId} OR (n.recipient_user_id IS NULL AND (n.link IS NULL OR n.link NOT REGEXP '^/student/tickets\\\\?ticketId=[0-9]+$') AND n.title NOT IN ('\u5de5\u5355\u5df2\u89e3\u51b3', '\u5de5\u5355\u5df2\u9a73\u56de'))) "})
    public int countVisibleById(@Param(value="userId") Long var1, @Param(value="id") Long var2, @Param(value="now") LocalDateTime var3);

    @Insert(value={"INSERT INTO notification_read(user_id, notification_id, read_at) VALUES(#{userId}, #{notificationId}, CURRENT_TIMESTAMP) ON DUPLICATE KEY UPDATE read_at = read_at"})
    public int markRead(@Param(value="userId") Long var1, @Param(value="notificationId") Long var2);

    @Options(useGeneratedKeys=true, keyProperty="id", keyColumn="id")
    @Insert(value={"INSERT INTO notification(title, content, link, recipient_user_id, publish_at, status, created_by) VALUES(#{title}, #{content}, #{link}, #{recipientUserId}, #{publishAt}, #{status}, #{createdBy})"})
    public int insert(NotificationEntity var1);

    @Update(value={"UPDATE notification SET title = #{title}, content = #{content}, publish_at = #{publishAt}, status = #{status} WHERE id = #{id}"})
    public int update(@Param(value="id") Long var1, @Param(value="title") String var2, @Param(value="content") String var3, @Param(value="publishAt") LocalDateTime var4, @Param(value="status") String var5);

    @Delete(value={"DELETE FROM notification WHERE id = #{id}"})
    public int delete(@Param(value="id") Long var1);

    @Update(value={"UPDATE notification SET status = 'PUBLISHED' WHERE status = 'SCHEDULED' AND publish_at IS NOT NULL AND publish_at <= #{now}"})
    public int publishDue(@Param(value="now") LocalDateTime var1);
}

