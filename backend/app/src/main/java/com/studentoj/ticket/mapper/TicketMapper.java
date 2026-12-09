/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  org.apache.ibatis.annotations.Insert
 *  org.apache.ibatis.annotations.Mapper
 *  org.apache.ibatis.annotations.Options
 *  org.apache.ibatis.annotations.Param
 *  org.apache.ibatis.annotations.Select
 *  org.apache.ibatis.annotations.Update
 */
package com.studentoj.ticket.mapper;

import com.studentoj.ticket.entity.TicketAttachmentEntity;
import com.studentoj.ticket.entity.TicketEntity;
import java.time.LocalDateTime;
import java.util.List;
import java.util.Map;
import org.apache.ibatis.annotations.Insert;
import org.apache.ibatis.annotations.Mapper;
import org.apache.ibatis.annotations.Options;
import org.apache.ibatis.annotations.Param;
import org.apache.ibatis.annotations.Select;
import org.apache.ibatis.annotations.Update;

@Mapper
public interface TicketMapper {
    @Options(useGeneratedKeys=true, keyProperty="id", keyColumn="id")
    @Insert(value={"INSERT INTO ticket(student_id, title, severity, content, original_content, status, created_at, updated_at) VALUES(#{studentId}, #{title}, #{severity}, #{content}, #{originalContent}, #{status}, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)"})
    public int insert(TicketEntity var1);

    @Select(value={"SELECT t.id, t.student_id AS studentId, u.real_name AS studentName, u.username AS studentUsername, u.student_no AS studentNo, g.name AS groupName, u.status AS studentStatus, t.title, t.severity, t.content, t.original_content AS originalContent, t.status, t.handler_id AS handlerId, h.real_name AS handlerName, t.handling_description AS handlingDescription, t.created_at AS createdAt, t.updated_at AS updatedAt, t.closed_at AS closedAt FROM ticket t JOIN user u ON u.id = t.student_id LEFT JOIN class_group g ON g.id = u.group_id LEFT JOIN user h ON h.id = t.handler_id WHERE t.id = #{id}"})
    public Map<String, Object> selectRow(@Param(value="id") Long var1);

    @Select(value={"SELECT id, student_id AS studentId, title, severity, content, original_content AS originalContent, status, handler_id AS handlerId, handling_description AS handlingDescription, created_at AS createdAt, updated_at AS updatedAt, closed_at AS closedAt FROM ticket WHERE id = #{id}"})
    public TicketEntity selectById(@Param(value="id") Long var1);

    @Select(value={"SELECT COUNT(*) FROM ticket WHERE student_id = #{studentId}"})
    public long countByStudent(@Param(value="studentId") Long var1);

    @Select(value={"SELECT t.id, t.student_id AS studentId, u.real_name AS studentName, u.username AS studentUsername, u.student_no AS studentNo, g.name AS groupName, u.status AS studentStatus, t.title, t.severity, LEFT(t.content, 1000) AS content, t.status, t.handler_id AS handlerId, h.real_name AS handlerName, t.handling_description AS handlingDescription, t.created_at AS createdAt, t.updated_at AS updatedAt, t.closed_at AS closedAt FROM ticket t JOIN user u ON u.id = t.student_id LEFT JOIN class_group g ON g.id = u.group_id LEFT JOIN user h ON h.id = t.handler_id WHERE t.student_id = #{studentId} ORDER BY t.updated_at DESC, t.id DESC LIMIT #{size} OFFSET #{offset}"})
    public List<Map<String, Object>> selectByStudent(@Param(value="studentId") Long var1, @Param(value="size") int var2, @Param(value="offset") int var3);

    @Select(value={"<script>SELECT COUNT(*) FROM ticket t JOIN user u ON u.id = t.student_id LEFT JOIN class_group g ON g.id = u.group_id WHERE 1=1 <if test='status != null and status.length() > 0'>AND t.status = #{status}</if> <if test='severity != null and severity.length() > 0'>AND t.severity = #{severity}</if> <if test='studentStatus != null and studentStatus.length() > 0'>AND u.status = #{studentStatus}</if> <if test='groupName != null and groupName.length() > 0'>AND g.name = #{groupName}</if> <if test='keyword != null and keyword.length() > 0'>AND (t.title LIKE CONCAT('%', #{keyword}, '%') OR t.content LIKE CONCAT('%', #{keyword}, '%') OR u.real_name LIKE CONCAT('%', #{keyword}, '%') OR u.username LIKE CONCAT('%', #{keyword}, '%') OR u.student_no LIKE CONCAT('%', #{keyword}, '%') OR g.name LIKE CONCAT('%', #{keyword}, '%'))</if></script>"})
    public long countForTeacher(@Param(value="status") String var1, @Param(value="severity") String var2, @Param(value="studentStatus") String var3, @Param(value="groupName") String var4, @Param(value="keyword") String var5);

    @Select(value={"<script>SELECT t.id, t.student_id AS studentId, u.real_name AS studentName, u.username AS studentUsername, u.student_no AS studentNo, g.name AS groupName, u.status AS studentStatus, t.title, t.severity, LEFT(t.content, 1000) AS content, t.status, t.handler_id AS handlerId, h.real_name AS handlerName, t.handling_description AS handlingDescription, t.created_at AS createdAt, t.updated_at AS updatedAt, t.closed_at AS closedAt FROM ticket t JOIN user u ON u.id = t.student_id LEFT JOIN class_group g ON g.id = u.group_id LEFT JOIN user h ON h.id = t.handler_id WHERE 1=1 <if test='status != null and status.length() > 0'>AND t.status = #{status}</if> <if test='severity != null and severity.length() > 0'>AND t.severity = #{severity}</if> <if test='studentStatus != null and studentStatus.length() > 0'>AND u.status = #{studentStatus}</if> <if test='groupName != null and groupName.length() > 0'>AND g.name = #{groupName}</if> <if test='keyword != null and keyword.length() > 0'>AND (t.title LIKE CONCAT('%', #{keyword}, '%') OR t.content LIKE CONCAT('%', #{keyword}, '%') OR u.real_name LIKE CONCAT('%', #{keyword}, '%') OR u.username LIKE CONCAT('%', #{keyword}, '%') OR u.student_no LIKE CONCAT('%', #{keyword}, '%') OR g.name LIKE CONCAT('%', #{keyword}, '%'))</if> ORDER BY FIELD(t.status, 'UNREVIEWED', 'IN_PROGRESS', 'PLANNED', 'REJECTED', 'RESOLVED'), FIELD(t.severity, 'SEVERE', 'MODERATE', 'SUGGESTION'), t.updated_at DESC, t.id DESC LIMIT #{size} OFFSET #{offset}</script>"})
    public List<Map<String, Object>> selectForTeacher(@Param(value="status") String var1, @Param(value="severity") String var2, @Param(value="studentStatus") String var3, @Param(value="groupName") String var4, @Param(value="keyword") String var5, @Param(value="size") int var6, @Param(value="offset") int var7);

    @Update(value={"UPDATE ticket SET status = #{status}, handler_id = #{handlerId}, handling_description = #{handlingDescription}, closed_at = #{closedAt}, updated_at = CURRENT_TIMESTAMP WHERE id = #{id}"})
    public int updateStatus(@Param(value="id") Long var1, @Param(value="status") String var2, @Param(value="handlerId") Long var3, @Param(value="handlingDescription") String var4, @Param(value="closedAt") LocalDateTime var5);

    @Update(value={"UPDATE ticket SET content = #{content}, updated_at = CURRENT_TIMESTAMP WHERE id = #{id}"})
    public int updateContent(@Param(value="id") Long var1, @Param(value="content") String var2);

    @Update(value={"UPDATE ticket SET title = #{title}, severity = #{severity}, content = #{content}, updated_at = CURRENT_TIMESTAMP WHERE id = #{id}"})
    public int updateTicketFields(@Param(value="id") Long var1, @Param(value="title") String var2, @Param(value="severity") String var3, @Param(value="content") String var4);

    @Insert(value={"INSERT INTO ticket_edit_history(ticket_id, changed_by, old_title, new_title, old_severity, new_severity, old_content, new_content, created_at) VALUES(#{ticketId}, #{changedBy}, #{oldTitle}, #{newTitle}, #{oldSeverity}, #{newSeverity}, #{oldContent}, #{newContent}, CURRENT_TIMESTAMP)"})
    public int insertEditHistory(@Param(value="ticketId") Long var1, @Param(value="changedBy") Long var2, @Param(value="oldTitle") String var3, @Param(value="newTitle") String var4, @Param(value="oldSeverity") String var5, @Param(value="newSeverity") String var6, @Param(value="oldContent") String var7, @Param(value="newContent") String var8);

    @Select(value={"SELECT id, changed_by AS changedBy, old_title AS oldTitle, new_title AS newTitle, old_severity AS oldSeverity, new_severity AS newSeverity, old_content AS oldContent, new_content AS newContent, created_at AS createdAt FROM ticket_edit_history WHERE ticket_id = #{ticketId} ORDER BY id"})
    public List<Map<String, Object>> selectEditHistory(@Param(value="ticketId") Long var1);

    @Insert(value={"INSERT INTO ticket_attachment(ticket_id, original_name, storage_name, storage_path, content_type, file_size, created_at) VALUES(#{ticketId}, #{originalName}, #{storageName}, #{storagePath}, #{contentType}, #{fileSize}, CURRENT_TIMESTAMP)"})
    @Options(useGeneratedKeys=true, keyProperty="id", keyColumn="id")
    public int insertAttachment(TicketAttachmentEntity var1);

    @Select(value={"SELECT id, ticket_id AS ticketId, original_name AS originalName, storage_name AS storageName, storage_path AS storagePath, content_type AS contentType, file_size AS fileSize, created_at AS createdAt FROM ticket_attachment WHERE ticket_id = #{ticketId} ORDER BY id"})
    public List<TicketAttachmentEntity> selectAttachments(@Param(value="ticketId") Long var1);

    @Select(value={"SELECT id, ticket_id AS ticketId, original_name AS originalName, storage_name AS storageName, storage_path AS storagePath, content_type AS contentType, file_size AS fileSize, created_at AS createdAt FROM ticket_attachment WHERE id = #{id}"})
    public TicketAttachmentEntity selectAttachment(@Param(value="id") Long var1);

    @Insert(value={"INSERT INTO ticket_status_history(ticket_id, from_status, to_status, changed_by, note, created_at) VALUES(#{ticketId}, #{fromStatus}, #{toStatus}, #{changedBy}, #{note}, CURRENT_TIMESTAMP)"})
    public int insertHistory(@Param(value="ticketId") Long var1, @Param(value="fromStatus") String var2, @Param(value="toStatus") String var3, @Param(value="changedBy") Long var4, @Param(value="note") String var5);

    @Select(value={"SELECT h.id, h.ticket_id AS ticketId, h.from_status AS fromStatus, h.to_status AS toStatus, h.changed_by AS changedBy, u.real_name AS changedByName, h.note, h.created_at AS createdAt FROM ticket_status_history h LEFT JOIN user u ON u.id = h.changed_by WHERE h.ticket_id = #{ticketId} ORDER BY h.id"})
    public List<Map<String, Object>> selectHistory(@Param(value="ticketId") Long var1);

    @Select(value={"SELECT id, real_name AS realName, username FROM user WHERE id = #{id}"})
    public Map<String, Object> selectUser(@Param(value="id") Long var1);
}

