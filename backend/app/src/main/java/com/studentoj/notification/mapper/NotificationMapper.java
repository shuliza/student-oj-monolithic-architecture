package com.studentoj.notification.mapper;

import com.studentoj.notification.entity.NotificationEntity;
import java.time.LocalDateTime;
import java.util.List;
import org.apache.ibatis.annotations.Delete;
import org.apache.ibatis.annotations.Insert;
import org.apache.ibatis.annotations.Mapper;
import org.apache.ibatis.annotations.Options;
import org.apache.ibatis.annotations.Param;
import org.apache.ibatis.annotations.Select;
import org.apache.ibatis.annotations.Update;

@Mapper
public interface NotificationMapper {
    String PUBLIC_AUDIENCE = "recipient_user_id IS NULL " +
            "AND (link IS NULL OR link NOT REGEXP '^/student/tickets\\\\?ticketId=[0-9]+$') " +
            "AND title NOT IN ('工单已解决', '工单已驳回')";
    String STUDENT_VISIBILITY = "n.status = 'PUBLISHED' AND (n.publish_at IS NULL OR n.publish_at <= #{now}) " +
            "AND (n.recipient_user_id = #{userId} OR (n.recipient_user_id IS NULL " +
            "AND (n.link IS NULL OR n.link NOT REGEXP '^/student/tickets\\\\?ticketId=[0-9]+$') " +
            "AND n.title NOT IN ('工单已解决', '工单已驳回'))) ";

    @Select("SELECT id, title, content, link, recipient_user_id AS recipientUserId, publish_at AS publishAt, status, created_at AS createdAt, updated_at AS updatedAt, created_by AS createdBy " +
            "FROM notification WHERE " + PUBLIC_AUDIENCE + " ORDER BY COALESCE(publish_at, created_at) DESC, id DESC")
    List<NotificationEntity> selectAll();

    @Select("SELECT id, title, content, link, recipient_user_id AS recipientUserId, publish_at AS publishAt, status, created_at AS createdAt, updated_at AS updatedAt, created_by AS createdBy " +
            "FROM notification WHERE id = #{id}")
    NotificationEntity selectById(@Param("id") Long id);

    @Select("SELECT n.id, n.title, n.content, n.link, n.recipient_user_id AS recipientUserId, n.publish_at AS publishAt, n.status, n.created_at AS createdAt, n.updated_at AS updatedAt, n.created_by AS createdBy, " +
            "CASE WHEN r.user_id IS NULL THEN 0 ELSE 1 END AS readFlag " +
            "FROM notification n LEFT JOIN notification_read r ON r.notification_id = n.id AND r.user_id = #{userId} " +
            "WHERE " + STUDENT_VISIBILITY +
            "ORDER BY n.publish_at DESC, n.id DESC LIMIT #{limit}")
    List<java.util.Map<String, Object>> selectVisibleWithRead(@Param("userId") Long userId, @Param("now") LocalDateTime now, @Param("limit") int limit);

    @Select("SELECT COUNT(*) FROM notification n LEFT JOIN notification_read r ON r.notification_id = n.id AND r.user_id = #{userId} " +
            "WHERE " + STUDENT_VISIBILITY + "AND r.user_id IS NULL")
    int countUnread(@Param("userId") Long userId, @Param("now") LocalDateTime now);

    @Select("SELECT COUNT(*) FROM notification n WHERE n.id = #{id} AND " + STUDENT_VISIBILITY)
    int countVisibleById(@Param("userId") Long userId, @Param("id") Long id, @Param("now") LocalDateTime now);

    @Insert("INSERT INTO notification_read(user_id, notification_id, read_at) VALUES(#{userId}, #{notificationId}, CURRENT_TIMESTAMP) " +
            "ON DUPLICATE KEY UPDATE read_at = read_at")
    int markRead(@Param("userId") Long userId, @Param("notificationId") Long notificationId);

    @Options(useGeneratedKeys = true, keyProperty = "id", keyColumn = "id")
    @Insert("INSERT INTO notification(title, content, link, recipient_user_id, publish_at, status, created_by) VALUES(#{title}, #{content}, #{link}, #{recipientUserId}, #{publishAt}, #{status}, #{createdBy})")
    int insert(NotificationEntity notification);

    @Update("UPDATE notification SET title = #{title}, content = #{content}, publish_at = #{publishAt}, status = #{status} WHERE id = #{id}")
    int update(@Param("id") Long id, @Param("title") String title, @Param("content") String content, @Param("publishAt") LocalDateTime publishAt,
               @Param("status") String status);

    @Delete("DELETE FROM notification WHERE id = #{id}")
    int delete(@Param("id") Long id);

    @Update("UPDATE notification SET status = 'PUBLISHED' WHERE status = 'SCHEDULED' AND publish_at IS NOT NULL AND publish_at <= #{now}")
    int publishDue(@Param("now") LocalDateTime now);
}
