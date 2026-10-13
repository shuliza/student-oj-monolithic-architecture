package com.studentoj.ticket.mapper;

import com.studentoj.ticket.entity.TicketEntity;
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
public interface TicketMapper {
    @Options(useGeneratedKeys = true, keyProperty = "id", keyColumn = "id")
    @Insert("INSERT INTO ticket(student_id, title, severity, content, original_content, status, created_at, updated_at) "
            + "VALUES(#{studentId}, #{title}, #{severity}, #{content}, #{originalContent}, #{status}, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)")
    int insert(TicketEntity ticket);

    @Select("SELECT t.id, t.student_id AS studentId, u.real_name AS studentName, u.username AS studentUsername, u.student_no AS studentNo, g.name AS groupName, u.status AS studentStatus, "
            + "t.title, t.severity, t.content, t.original_content AS originalContent, t.status, t.handler_id AS handlerId, h.real_name AS handlerName, "
            + "t.handling_description AS handlingDescription, t.created_at AS createdAt, t.updated_at AS updatedAt, t.closed_at AS closedAt "
            + "FROM ticket t JOIN user u ON u.id = t.student_id LEFT JOIN class_group g ON g.id = u.group_id LEFT JOIN user h ON h.id = t.handler_id WHERE t.id = #{id}")
    Map<String, Object> selectRow(@Param("id") Long id);

    @Select("SELECT id, student_id AS studentId, title, severity, content, original_content AS originalContent, status, handler_id AS handlerId, "
            + "handling_description AS handlingDescription, created_at AS createdAt, updated_at AS updatedAt, closed_at AS closedAt "
            + "FROM ticket WHERE id = #{id}")
    TicketEntity selectById(@Param("id") Long id);

    @Select("SELECT COUNT(*) FROM ticket WHERE student_id = #{studentId}")
    long countByStudent(@Param("studentId") Long studentId);

    @Select("SELECT t.id, t.student_id AS studentId, u.real_name AS studentName, u.username AS studentUsername, u.student_no AS studentNo, g.name AS groupName, u.status AS studentStatus, "
            + "t.title, t.severity, LEFT(t.content, 1000) AS content, t.status, t.handler_id AS handlerId, h.real_name AS handlerName, "
            + "t.handling_description AS handlingDescription, t.created_at AS createdAt, t.updated_at AS updatedAt, t.closed_at AS closedAt "
            + "FROM ticket t JOIN user u ON u.id = t.student_id LEFT JOIN class_group g ON g.id = u.group_id LEFT JOIN user h ON h.id = t.handler_id "
            + "WHERE t.student_id = #{studentId} ORDER BY t.updated_at DESC, t.id DESC LIMIT #{size} OFFSET #{offset}")
    List<Map<String, Object>> selectByStudent(@Param("studentId") Long studentId, @Param("size") int size, @Param("offset") int offset);

    @Select("<script>SELECT COUNT(*) FROM ticket t JOIN user u ON u.id = t.student_id LEFT JOIN class_group g ON g.id = u.group_id "
            + "WHERE 1=1 <if test='status != null and status.length() > 0'>AND t.status = #{status}</if> "
            + "<if test='severity != null and severity.length() > 0'>AND t.severity = #{severity}</if> "
            + "<if test='studentStatus != null and studentStatus.length() > 0'>AND u.status = #{studentStatus}</if> "
            + "<if test='groupName != null and groupName.length() > 0'>AND g.name = #{groupName}</if> "
            + "<if test='keyword != null and keyword.length() > 0'>AND (t.title LIKE CONCAT('%', #{keyword}, '%') OR t.content LIKE CONCAT('%', #{keyword}, '%') OR u.real_name LIKE CONCAT('%', #{keyword}, '%') OR u.username LIKE CONCAT('%', #{keyword}, '%') OR u.student_no LIKE CONCAT('%', #{keyword}, '%') OR g.name LIKE CONCAT('%', #{keyword}, '%'))</if></script>")
    long countForTeacher(@Param("status") String status, @Param("severity") String severity, @Param("studentStatus") String studentStatus,
                         @Param("groupName") String groupName, @Param("keyword") String keyword);

    @Select("<script>SELECT t.id, t.student_id AS studentId, u.real_name AS studentName, u.username AS studentUsername, u.student_no AS studentNo, g.name AS groupName, u.status AS studentStatus, "
            + "t.title, t.severity, LEFT(t.content, 1000) AS content, t.status, t.handler_id AS handlerId, h.real_name AS handlerName, "
            + "t.handling_description AS handlingDescription, t.created_at AS createdAt, t.updated_at AS updatedAt, t.closed_at AS closedAt "
            + "FROM ticket t JOIN user u ON u.id = t.student_id LEFT JOIN class_group g ON g.id = u.group_id LEFT JOIN user h ON h.id = t.handler_id WHERE 1=1 "
            + "<if test='status != null and status.length() > 0'>AND t.status = #{status}</if> "
            + "<if test='severity != null and severity.length() > 0'>AND t.severity = #{severity}</if> "
            + "<if test='studentStatus != null and studentStatus.length() > 0'>AND u.status = #{studentStatus}</if> "
            + "<if test='groupName != null and groupName.length() > 0'>AND g.name = #{groupName}</if> "
            + "<if test='keyword != null and keyword.length() > 0'>AND (t.title LIKE CONCAT('%', #{keyword}, '%') OR t.content LIKE CONCAT('%', #{keyword}, '%') OR u.real_name LIKE CONCAT('%', #{keyword}, '%') OR u.username LIKE CONCAT('%', #{keyword}, '%') OR u.student_no LIKE CONCAT('%', #{keyword}, '%') OR g.name LIKE CONCAT('%', #{keyword}, '%'))</if> "
            + "ORDER BY FIELD(t.status, 'UNREVIEWED', 'IN_PROGRESS', 'PLANNED', 'REJECTED', 'RESOLVED'), FIELD(t.severity, 'SEVERE', 'MODERATE', 'SUGGESTION'), t.updated_at DESC, t.id DESC LIMIT #{size} OFFSET #{offset}</script>")
    List<Map<String, Object>> selectForTeacher(@Param("status") String status, @Param("severity") String severity,
                                                @Param("studentStatus") String studentStatus, @Param("groupName") String groupName,
                                                @Param("keyword") String keyword, @Param("size") int size, @Param("offset") int offset);

    @Update("UPDATE ticket SET status = #{status}, handler_id = #{handlerId}, handling_description = #{handlingDescription}, "
            + "closed_at = #{closedAt}, updated_at = CURRENT_TIMESTAMP WHERE id = #{id}")
    int updateStatus(@Param("id") Long id, @Param("status") String status, @Param("handlerId") Long handlerId,
                     @Param("handlingDescription") String handlingDescription, @Param("closedAt") java.time.LocalDateTime closedAt);

    @Update("UPDATE ticket SET content = #{content}, updated_at = CURRENT_TIMESTAMP WHERE id = #{id}")
    int updateContent(@Param("id") Long id, @Param("content") String content);

    @Update("UPDATE ticket SET title = #{title}, severity = #{severity}, content = #{content}, updated_at = CURRENT_TIMESTAMP WHERE id = #{id}")
    int updateTicketFields(@Param("id") Long id, @Param("title") String title, @Param("severity") String severity,
                           @Param("content") String content);

    @Insert("INSERT INTO ticket_edit_history(ticket_id, changed_by, old_title, new_title, old_severity, new_severity, old_content, new_content, created_at) "
            + "VALUES(#{ticketId}, #{changedBy}, #{oldTitle}, #{newTitle}, #{oldSeverity}, #{newSeverity}, #{oldContent}, #{newContent}, CURRENT_TIMESTAMP)")
    int insertEditHistory(@Param("ticketId") Long ticketId, @Param("changedBy") Long changedBy,
                          @Param("oldTitle") String oldTitle, @Param("newTitle") String newTitle,
                          @Param("oldSeverity") String oldSeverity, @Param("newSeverity") String newSeverity,
                          @Param("oldContent") String oldContent, @Param("newContent") String newContent);

    @Select("SELECT id, changed_by AS changedBy, old_title AS oldTitle, new_title AS newTitle, old_severity AS oldSeverity, "
            + "new_severity AS newSeverity, old_content AS oldContent, new_content AS newContent, created_at AS createdAt "
            + "FROM ticket_edit_history WHERE ticket_id = #{ticketId} ORDER BY id")
    List<Map<String, Object>> selectEditHistory(@Param("ticketId") Long ticketId);

    @Insert("INSERT INTO ticket_attachment(ticket_id, original_name, storage_name, storage_path, content_type, file_size, created_at) "
            + "VALUES(#{ticketId}, #{originalName}, #{storageName}, #{storagePath}, #{contentType}, #{fileSize}, CURRENT_TIMESTAMP)")
    @Options(useGeneratedKeys = true, keyProperty = "id", keyColumn = "id")
    int insertAttachment(com.studentoj.ticket.entity.TicketAttachmentEntity attachment);

    @Select("SELECT id, ticket_id AS ticketId, original_name AS originalName, storage_name AS storageName, storage_path AS storagePath, "
            + "content_type AS contentType, file_size AS fileSize, created_at AS createdAt FROM ticket_attachment WHERE ticket_id = #{ticketId} ORDER BY id")
    List<com.studentoj.ticket.entity.TicketAttachmentEntity> selectAttachments(@Param("ticketId") Long ticketId);

    @Select("SELECT id, ticket_id AS ticketId, original_name AS originalName, storage_name AS storageName, storage_path AS storagePath, "
            + "content_type AS contentType, file_size AS fileSize, created_at AS createdAt FROM ticket_attachment WHERE id = #{id}")
    com.studentoj.ticket.entity.TicketAttachmentEntity selectAttachment(@Param("id") Long id);

    @Insert("INSERT INTO ticket_status_history(ticket_id, from_status, to_status, changed_by, note, created_at) "
            + "VALUES(#{ticketId}, #{fromStatus}, #{toStatus}, #{changedBy}, #{note}, CURRENT_TIMESTAMP)")
    int insertHistory(@Param("ticketId") Long ticketId, @Param("fromStatus") String fromStatus, @Param("toStatus") String toStatus,
                      @Param("changedBy") Long changedBy, @Param("note") String note);

    @Select("SELECT h.id, h.ticket_id AS ticketId, h.from_status AS fromStatus, h.to_status AS toStatus, h.changed_by AS changedBy, "
            + "u.real_name AS changedByName, h.note, h.created_at AS createdAt FROM ticket_status_history h "
            + "LEFT JOIN user u ON u.id = h.changed_by WHERE h.ticket_id = #{ticketId} ORDER BY h.id")
    List<Map<String, Object>> selectHistory(@Param("ticketId") Long ticketId);

    @Select("SELECT id, real_name AS realName, username FROM user WHERE id = #{id}")
    Map<String, Object> selectUser(@Param("id") Long id);
}
