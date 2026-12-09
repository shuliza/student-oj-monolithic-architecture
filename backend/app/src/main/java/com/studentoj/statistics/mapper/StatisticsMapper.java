/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  org.apache.ibatis.annotations.Mapper
 *  org.apache.ibatis.annotations.Param
 *  org.apache.ibatis.annotations.Select
 */
package com.studentoj.statistics.mapper;

import java.time.LocalDate;
import java.util.List;
import java.util.Map;
import org.apache.ibatis.annotations.Mapper;
import org.apache.ibatis.annotations.Param;
import org.apache.ibatis.annotations.Select;

@Mapper
public interface StatisticsMapper {
    @Select(value={"SELECT COUNT(*) FROM user WHERE role = 'STUDENT'"})
    public int countStudents();

    @Select(value={"SELECT COUNT(*)\nFROM user u\nLEFT JOIN class_group g ON g.id = u.group_id\nWHERE u.role = 'STUDENT' AND g.name = #{groupName}\n"})
    public int countStudentsByGroupName(@Param(value="groupName") String var1);

    @Select(value={"SELECT COUNT(*) FROM problem WHERE status = 1"})
    public int countProblems();

    @Select(value={"SELECT COUNT(*) FROM submission"})
    public int countSubmissions();

    @Select(value={"SELECT COUNT(*) FROM submission WHERE status = 'ACCEPTED'"})
    public int countAccepted();

    @Select(value={"SELECT COUNT(*)\nFROM (\n    SELECT DISTINCT s.user_id, s.problem_id\n    FROM submission s\n    WHERE s.status = 'ACCEPTED'\n      AND DATE(s.submitted_at) = CURRENT_DATE\n      AND NOT EXISTS (\n          SELECT 1\n          FROM submission old\n          WHERE old.user_id = s.user_id\n            AND old.problem_id = s.problem_id\n            AND old.status = 'ACCEPTED'\n            AND DATE(old.submitted_at) < CURRENT_DATE\n      )\n) today_new\n"})
    public int countTodaySolved();

    @Select(value={"SELECT COUNT(*) FROM submission WHERE DATE(submitted_at) = CURRENT_DATE"})
    public int countTodaySubmissions();

    @Select(value={"SELECT COUNT(DISTINCT activity_date) FROM student_activity"})
    public int countActiveDays();

    @Select(value={"SELECT COUNT(*) FROM submission WHERE user_id = #{userId}"})
    public int countSubmissionsByUser(@Param(value="userId") Long var1);

    @Select(value={"SELECT COUNT(*) FROM submission WHERE user_id = #{userId} AND DATE(submitted_at) = CURRENT_DATE"})
    public int countTodaySubmissionsByUser(@Param(value="userId") Long var1);

    @Select(value={"SELECT COUNT(*)\nFROM submission s\nLEFT JOIN user u ON u.id = s.user_id\nLEFT JOIN class_group g ON g.id = u.group_id\nWHERE g.name = #{groupName}\n"})
    public int countSubmissionsByGroupName(@Param(value="groupName") String var1);

    @Select(value={"SELECT COUNT(*)\nFROM submission s\nLEFT JOIN user u ON u.id = s.user_id\nLEFT JOIN class_group g ON g.id = u.group_id\nWHERE g.name = #{groupName} AND DATE(s.submitted_at) = CURRENT_DATE\n"})
    public int countTodaySubmissionsByGroupName(@Param(value="groupName") String var1);

    @Select(value={"SELECT COUNT(*) FROM submission WHERE user_id = #{userId} AND status = 'ACCEPTED'"})
    public int countAcceptedByUser(@Param(value="userId") Long var1);

    @Select(value={"SELECT COUNT(*)\nFROM (\n    SELECT DISTINCT s.user_id, s.problem_id\n    FROM submission s\n    WHERE s.user_id = #{userId}\n      AND s.status = 'ACCEPTED'\n      AND DATE(s.submitted_at) = CURRENT_DATE\n      AND NOT EXISTS (\n          SELECT 1\n          FROM submission old\n          WHERE old.user_id = s.user_id\n            AND old.problem_id = s.problem_id\n            AND old.status = 'ACCEPTED'\n            AND DATE(old.submitted_at) < CURRENT_DATE\n      )\n) today_new\n"})
    public int countTodaySolvedByUser(@Param(value="userId") Long var1);

    @Select(value={"SELECT COUNT(*)\nFROM submission s\nLEFT JOIN user u ON u.id = s.user_id\nLEFT JOIN class_group g ON g.id = u.group_id\nWHERE s.status = 'ACCEPTED' AND g.name = #{groupName}\n"})
    public int countAcceptedByGroupName(@Param(value="groupName") String var1);

    @Select(value={"SELECT COUNT(*)\nFROM (\n    SELECT DISTINCT s.user_id, s.problem_id\n    FROM submission s\n    LEFT JOIN user u ON u.id = s.user_id\n    LEFT JOIN class_group g ON g.id = u.group_id\n    WHERE g.name = #{groupName}\n      AND s.status = 'ACCEPTED'\n      AND DATE(s.submitted_at) = CURRENT_DATE\n      AND NOT EXISTS (\n          SELECT 1\n          FROM submission old\n          WHERE old.user_id = s.user_id\n            AND old.problem_id = s.problem_id\n            AND old.status = 'ACCEPTED'\n            AND DATE(old.submitted_at) < CURRENT_DATE\n      )\n) today_new\n"})
    public int countTodaySolvedByGroupName(@Param(value="groupName") String var1);

    @Select(value={"SELECT COUNT(DISTINCT problem_id) FROM submission WHERE user_id = #{userId} AND status = 'ACCEPTED'"})
    public int countSolvedByUser(@Param(value="userId") Long var1);

    @Select(value={"SELECT COUNT(DISTINCT problem_id) FROM submission WHERE DATE(submitted_at) = CURRENT_DATE"})
    public int countTodayAttempted();

    @Select(value={"SELECT COUNT(DISTINCT problem_id) FROM submission WHERE user_id = #{userId} AND DATE(submitted_at) = CURRENT_DATE"})
    public int countTodayAttemptedByUser(@Param(value="userId") Long var1);

    @Select(value={"SELECT COUNT(DISTINCT problem_id) FROM submission s\nLEFT JOIN user u ON u.id = s.user_id\nLEFT JOIN class_group g ON g.id = u.group_id\nWHERE g.name = #{groupName} AND DATE(s.submitted_at) = CURRENT_DATE\n"})
    public int countTodayAttemptedByGroupName(@Param(value="groupName") String var1);

    @Select(value={"SELECT COUNT(*) FROM (\n    SELECT DISTINCT s.user_id, s.problem_id\n    FROM submission s\n    WHERE s.status = 'ACCEPTED'\n      AND DATE(s.submitted_at) = CURRENT_DATE\n      AND NOT EXISTS (\n          SELECT 1 FROM submission old\n          WHERE old.user_id = s.user_id\n            AND old.problem_id = s.problem_id\n            AND old.status = 'ACCEPTED'\n            AND DATE(old.submitted_at) < CURRENT_DATE\n      )\n) today_new\n"})
    public int countTodayPassed();

    @Select(value={"SELECT COUNT(*) FROM (\n    SELECT DISTINCT s.user_id, s.problem_id\n    FROM submission s\n    WHERE s.user_id = #{userId}\n      AND s.status = 'ACCEPTED'\n      AND DATE(s.submitted_at) = CURRENT_DATE\n      AND NOT EXISTS (\n          SELECT 1 FROM submission old\n          WHERE old.user_id = s.user_id\n            AND old.problem_id = s.problem_id\n            AND old.status = 'ACCEPTED'\n            AND DATE(old.submitted_at) < CURRENT_DATE\n      )\n) today_new\n"})
    public int countTodayPassedByUser(@Param(value="userId") Long var1);

    @Select(value={"SELECT COUNT(*) FROM (\n    SELECT DISTINCT s.user_id, s.problem_id\n    FROM submission s\n    LEFT JOIN user u ON u.id = s.user_id\n    LEFT JOIN class_group g ON g.id = u.group_id\n    WHERE g.name = #{groupName}\n      AND s.status = 'ACCEPTED'\n      AND DATE(s.submitted_at) = CURRENT_DATE\n      AND NOT EXISTS (\n          SELECT 1 FROM submission old\n          WHERE old.user_id = s.user_id\n            AND old.problem_id = s.problem_id\n            AND old.status = 'ACCEPTED'\n            AND DATE(old.submitted_at) < CURRENT_DATE\n      )\n) today_new\n"})
    public int countTodayPassedByGroupName(@Param(value="groupName") String var1);

    @Select(value={"SELECT COUNT(DISTINCT activity_date) FROM student_activity WHERE user_id = #{userId}"})
    public int countActiveDaysByUser(@Param(value="userId") Long var1);

    @Select(value={"SELECT COUNT(DISTINCT a.activity_date)\nFROM student_activity a\nLEFT JOIN user u ON u.id = a.user_id\nLEFT JOIN class_group g ON g.id = u.group_id\nWHERE g.name = #{groupName}\n"})
    public int countActiveDaysByGroupName(@Param(value="groupName") String var1);

    @Select(value={"SELECT activity_date AS date, SUM(submission_count) AS count FROM student_activity GROUP BY activity_date ORDER BY activity_date ASC"})
    public List<Map<String, Object>> selectActivityAggregate();

    @Select(value={"SELECT activity_date AS date, submission_count AS count FROM student_activity WHERE user_id = #{userId} ORDER BY activity_date ASC"})
    public List<Map<String, Object>> selectActivityByUser(@Param(value="userId") Long var1);

    @Select(value={"SELECT a.activity_date AS date, SUM(a.submission_count) AS count\nFROM student_activity a\nLEFT JOIN user u ON u.id = a.user_id\nLEFT JOIN class_group g ON g.id = u.group_id\nWHERE g.name = #{groupName}\nGROUP BY a.activity_date\nORDER BY a.activity_date ASC\n"})
    public List<Map<String, Object>> selectActivityByGroupName(@Param(value="groupName") String var1);

    @Select(value={"SELECT u.id AS userId,\n       u.student_no AS studentNo,\n       u.real_name AS realName,\n       g.name AS groupName,\n       COUNT(DISTINCT s.problem_id) AS todaySolved\nFROM user u\nLEFT JOIN class_group g ON g.id = u.group_id\nLEFT JOIN submission s\n  ON s.user_id = u.id\n AND s.status = 'ACCEPTED'\n AND DATE(s.submitted_at) = CURRENT_DATE\n AND NOT EXISTS (\n     SELECT 1\n     FROM submission old\n     WHERE old.user_id = s.user_id\n       AND old.problem_id = s.problem_id\n       AND old.status = 'ACCEPTED'\n       AND DATE(old.submitted_at) < CURRENT_DATE\n )\nWHERE u.role = 'STUDENT'\n  AND (#{groupName} IS NULL OR g.name = #{groupName})\n  AND (#{studentId} IS NULL OR u.id = #{studentId})\nGROUP BY u.id, u.student_no, u.real_name, g.name\nORDER BY g.id, u.student_no\n"})
    public List<Map<String, Object>> selectStudentTodaySolved(@Param(value="groupName") String var1, @Param(value="studentId") Long var2);

    @Select(value={"SELECT u.id AS userId,\n       u.student_no AS studentNo,\n       u.real_name AS realName,\n       g.name AS groupName,\n       COUNT(DISTINCT s.problem_id) AS completedSqlCount\nFROM user u\nLEFT JOIN class_group g ON g.id = u.group_id\nLEFT JOIN submission s\n  ON s.user_id = u.id\n AND s.status = 'ACCEPTED'\n AND s.submitted_at >= #{startDate}\n AND s.submitted_at < DATE_ADD(#{endDate}, INTERVAL 1 DAY)\nWHERE u.role = 'STUDENT'\n  AND (#{groupName} IS NULL OR g.name = #{groupName})\n  AND (#{studentId} IS NULL OR u.id = #{studentId})\nGROUP BY u.id, u.student_no, u.real_name, g.id, g.name\nORDER BY g.id, u.student_no, u.id\n"})
    public List<Map<String, Object>> selectStudentCompletion(@Param(value="startDate") LocalDate var1, @Param(value="endDate") LocalDate var2, @Param(value="groupName") String var3, @Param(value="studentId") Long var4);
}

