/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  org.apache.ibatis.annotations.Delete
 *  org.apache.ibatis.annotations.Insert
 *  org.apache.ibatis.annotations.Mapper
 *  org.apache.ibatis.annotations.Param
 *  org.apache.ibatis.annotations.Select
 *  org.apache.ibatis.annotations.Update
 */
package com.studentoj.teacher.mapper;

import java.util.List;
import java.util.Map;
import org.apache.ibatis.annotations.Delete;
import org.apache.ibatis.annotations.Insert;
import org.apache.ibatis.annotations.Mapper;
import org.apache.ibatis.annotations.Param;
import org.apache.ibatis.annotations.Select;
import org.apache.ibatis.annotations.Update;

@Mapper
public interface TeacherMapper {
    @Select(value={"SELECT u.id, u.username, u.student_no AS studentNo, u.real_name AS realName, u.status, g.name AS groupName FROM user u LEFT JOIN class_group g ON g.id = u.group_id WHERE u.role = 'STUDENT' ORDER BY u.id"})
    public List<Map<String, Object>> selectStudents();

    @Select(value={"SELECT g.id, g.name, g.teacher_name AS teacherName, g.description, (SELECT COUNT(*) FROM user u WHERE u.group_id = g.id AND u.role = 'STUDENT') AS studentCount FROM class_group g ORDER BY g.id"})
    public List<Map<String, Object>> selectGroups();

    @Select(value={"SELECT u.id, u.username, u.student_no AS studentNo, u.real_name AS realName, u.status FROM user u WHERE u.group_id = #{groupId} AND u.role = 'STUDENT' ORDER BY u.student_no"})
    public List<Map<String, Object>> selectGroupMembers(@Param(value="groupId") Long var1);

    @Update(value={"UPDATE user SET group_id = #{groupId} WHERE id = #{userId} AND role = 'STUDENT'"})
    public int assignUserToGroup(@Param(value="userId") Long var1, @Param(value="groupId") Long var2);

    @Update(value={"UPDATE user SET group_id = NULL WHERE id = #{userId} AND role = 'STUDENT'"})
    public int removeUserFromGroup(@Param(value="userId") Long var1);

    @Insert(value={"INSERT INTO class_group(name, teacher_name, description) VALUES(#{name}, #{teacherName}, #{description})"})
    public int insertGroup(@Param(value="name") String var1, @Param(value="teacherName") String var2, @Param(value="description") String var3);

    @Update(value={"UPDATE class_group SET name = #{name}, teacher_name = #{teacherName}, description = #{description} WHERE id = #{id}"})
    public int updateGroup(@Param(value="id") Long var1, @Param(value="name") String var2, @Param(value="teacherName") String var3, @Param(value="description") String var4);

    @Delete(value={"DELETE FROM class_group WHERE id = #{id}"})
    public int deleteGroup(@Param(value="id") Long var1);

    @Select(value={"SELECT id FROM class_group WHERE id = #{id}"})
    public Long selectGroupById(@Param(value="id") Long var1);

    @Select(value={"SELECT id FROM class_group WHERE name = #{name}"})
    public Long selectGroupIdByName(@Param(value="name") String var1);

    @Select(value={"SELECT id FROM user WHERE id = #{id} AND role = 'STUDENT'"})
    public Long selectStudentId(@Param(value="id") Long var1);

    @Select(value={"SELECT username FROM user WHERE id = #{id} AND role = 'STUDENT'"})
    public String selectStudentUsername(@Param(value="id") Long var1);

    @Update(value={"UPDATE user SET username = #{username}, real_name = #{realName}, student_no = #{studentNo}, group_id = #{groupId} WHERE id = #{id} AND role = 'STUDENT'"})
    public int updateStudent(@Param(value="id") Long var1, @Param(value="realName") String var2, @Param(value="username") String var3, @Param(value="studentNo") String var4, @Param(value="groupId") Long var5);

    @Update(value={"UPDATE user SET status = #{status} WHERE id = #{id} AND role = 'STUDENT'"})
    public int updateStudentStatus(@Param(value="id") Long var1, @Param(value="status") String var2);

    @Update(value={"UPDATE user SET password_hash = #{passwordHash} WHERE id = #{id} AND role = 'STUDENT'"})
    public int updateStudentPassword(@Param(value="id") Long var1, @Param(value="passwordHash") String var2);

    @Select(value={"SELECT id FROM submission WHERE user_id = #{userId}"})
    public List<Long> selectSubmissionIdsByUser(@Param(value="userId") Long var1);

    @Delete(value={"<script>DELETE FROM processed_judge_event WHERE submission_id IN <foreach collection='submissionIds' item='submissionId' open='(' separator=',' close=')'>#{submissionId}</foreach></script>"})
    public int deleteProcessedJudgeEvents(@Param(value="submissionIds") List<Long> var1);

    @Delete(value={"DELETE FROM ai_suggestion WHERE user_id = #{userId}"})
    public int deleteAiSuggestions(@Param(value="userId") Long var1);

    @Delete(value={"DELETE FROM student_activity WHERE user_id = #{userId}"})
    public int deleteStudentActivity(@Param(value="userId") Long var1);

    @Delete(value={"DELETE FROM notification_read WHERE user_id = #{userId}"})
    public int deleteNotificationReads(@Param(value="userId") Long var1);

    @Delete(value={"DELETE FROM sql_submission WHERE user_id = #{userId}"})
    public int deleteLegacySqlSubmissions(@Param(value="userId") Long var1);

    @Delete(value={"DELETE FROM submission WHERE user_id = #{userId}"})
    public int deleteSubmissions(@Param(value="userId") Long var1);

    @Delete(value={"DELETE FROM user WHERE id = #{id} AND role = 'STUDENT'"})
    public int deleteStudent(@Param(value="id") Long var1);

    @Insert(value={"INSERT INTO user(username, password_hash, real_name, student_no, group_id, role, status) VALUES(#{username}, #{passwordHash}, #{realName}, #{studentNo}, #{groupId}, 'STUDENT', 'ACTIVE')"})
    public int insertStudent(@Param(value="username") String var1, @Param(value="passwordHash") String var2, @Param(value="realName") String var3, @Param(value="studentNo") String var4, @Param(value="groupId") Long var5);

    @Select(value={"SELECT u.id, u.username, u.real_name AS realName, u.email, u.status FROM user u WHERE u.role = 'TEACHER' ORDER BY u.id"})
    public List<Map<String, Object>> selectTeachers();

    @Select(value={"SELECT COUNT(*) FROM user WHERE username = #{username}"})
    public int countByUsername(@Param(value="username") String var1);

    @Insert(value={"INSERT INTO user(username, password_hash, real_name, email, student_no, role, status) VALUES(#{username}, #{passwordHash}, #{realName}, #{email}, '', 'TEACHER', 'ACTIVE')"})
    public int insertTeacher(@Param(value="username") String var1, @Param(value="passwordHash") String var2, @Param(value="realName") String var3, @Param(value="email") String var4);

    @Select(value={"SELECT id FROM user WHERE id = #{id} AND role = 'TEACHER'"})
    public Long selectTeacherId(@Param(value="id") Long var1);

    @Update(value={"UPDATE user SET status = #{status} WHERE id = #{id} AND role = 'TEACHER'"})
    public int updateTeacherStatus(@Param(value="id") Long var1, @Param(value="status") String var2);

    @Update(value={"UPDATE user SET password_hash = #{passwordHash} WHERE id = #{id} AND role = 'TEACHER'"})
    public int updateTeacherPassword(@Param(value="id") Long var1, @Param(value="passwordHash") String var2);

    @Select(value={"SELECT u.student_no AS studentNo, u.real_name AS realName, g.name AS groupName,\n       p.title AS problemTitle,\n       COUNT(s.id) AS submitCount,\n       MAX(s.score) AS bestScore,\n       MAX(CASE WHEN s.status = 'ACCEPTED' THEN 1 ELSE 0 END) AS passed\nFROM user u\nLEFT JOIN class_group g ON g.id = u.group_id\nCROSS JOIN problem p\nLEFT JOIN submission s ON s.user_id = u.id AND s.problem_id = p.id\n  AND (#{startDate} IS NULL OR DATE(s.submitted_at) >= #{startDate})\n  AND (#{endDate} IS NULL OR DATE(s.submitted_at) <= #{endDate})\nWHERE u.role = 'STUDENT' AND p.status = 1\n  AND (#{groupId} IS NULL OR u.group_id = #{groupId})\n  AND (#{studentId} IS NULL OR u.id = #{studentId})\nGROUP BY u.id, u.student_no, u.real_name, g.name, p.id, p.title\nORDER BY u.student_no, p.id\n"})
    public List<Map<String, Object>> selectGradeData(@Param(value="groupId") Long var1, @Param(value="studentId") Long var2, @Param(value="startDate") String var3, @Param(value="endDate") String var4);
}

