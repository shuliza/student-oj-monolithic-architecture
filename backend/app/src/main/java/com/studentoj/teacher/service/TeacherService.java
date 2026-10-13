package com.studentoj.teacher.service;

import com.studentoj.auth.service.TokenStore;
import com.studentoj.teacher.dto.ClassGroupResponse;
import com.studentoj.teacher.dto.ExportRequest;
import com.studentoj.teacher.dto.GroupRequest;
import com.studentoj.teacher.dto.StudentCreateRequest;
import com.studentoj.teacher.dto.StudentResponse;
import com.studentoj.teacher.dto.StudentUpdateRequest;
import com.studentoj.teacher.dto.TeacherAccountResponse;
import com.studentoj.teacher.dto.TeacherCreateRequest;
import com.studentoj.teacher.mapper.TeacherMapper;
import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.util.List;
import java.util.Map;
import java.util.Locale;
import org.apache.poi.ss.usermodel.DataValidation;
import org.apache.poi.ss.usermodel.DataValidationConstraint;
import org.apache.poi.ss.usermodel.DataValidationHelper;
import org.apache.poi.ss.usermodel.Name;
import org.apache.poi.ss.util.CellRangeAddressList;
import org.apache.poi.ss.usermodel.WorkbookFactory;
import org.apache.poi.ss.usermodel.Cell;
import org.apache.poi.ss.usermodel.Row;
import org.apache.poi.ss.usermodel.Sheet;
import org.apache.poi.ss.usermodel.Workbook;
import org.apache.poi.xssf.usermodel.XSSFWorkbook;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.http.HttpStatus;
import org.springframework.security.crypto.bcrypt.BCryptPasswordEncoder;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.multipart.MultipartFile;
import org.springframework.web.server.ResponseStatusException;

@Service
public class TeacherService {

    private static final Logger log = LoggerFactory.getLogger(TeacherService.class);

    private final TeacherMapper teacherMapper;
    private final TokenStore tokenStore;

    public TeacherService(TeacherMapper teacherMapper, TokenStore tokenStore) {
        this.teacherMapper = teacherMapper;
        this.tokenStore = tokenStore;
    }

    public List<StudentResponse> students() {
        try {
            return teacherMapper.selectStudents().stream().map(this::toStudent).toList();
        } catch (Exception e) {
            log.warn("Failed to load students from DB: {}", e.getMessage());
            return List.of();
        }
    }

    public List<ClassGroupResponse> groups() {
        try {
            return teacherMapper.selectGroups().stream().map(this::toGroup).toList();
        } catch (Exception e) {
            log.warn("Failed to load groups from DB: {}", e.getMessage());
            return List.of();
        }
    }

    public void createStudent(StudentCreateRequest request) {
        if (request == null || request.username() == null || request.username().isBlank()) {
            throw new ResponseStatusException(HttpStatus.BAD_REQUEST, "账号不能为空");
        }
        if (request.realName() == null || request.realName().isBlank()) {
            throw new ResponseStatusException(HttpStatus.BAD_REQUEST, "姓名不能为空");
        }
        String password = (request.password() == null || request.password().isBlank()) ? "123456" : request.password().trim();
        if (password.length() < 6) {
            throw new ResponseStatusException(HttpStatus.BAD_REQUEST, "密码长度至少 6 位");
        }
        Long groupId = null;
        if (request.groupName() != null && !request.groupName().isBlank()) {
            groupId = teacherMapper.selectGroupIdByName(request.groupName().trim());
            if (groupId == null) {
                throw new ResponseStatusException(HttpStatus.BAD_REQUEST, "分组不存在：" + request.groupName());
            }
        }
        try {
            teacherMapper.insertStudent(
                    request.username().trim(),
                    new BCryptPasswordEncoder().encode(password),
                    request.realName().trim(),
                    request.studentNo() == null ? "" : request.studentNo().trim(),
                    groupId
            );
        } catch (Exception e) {
            log.warn("Failed to create student {}: {}", request.username(), e.getMessage());
            throw new ResponseStatusException(HttpStatus.BAD_REQUEST, "学生账号或学号已存在");
        }
    }

    public void updateStudent(Long id, StudentUpdateRequest request) {
        if (id == null || teacherMapper.selectStudentId(id) == null) {
            throw new ResponseStatusException(HttpStatus.NOT_FOUND, "学生不存在");
        }
        if (request == null || request.realName() == null || request.realName().isBlank()) {
            throw new ResponseStatusException(HttpStatus.BAD_REQUEST, "姓名不能为空");
        }
        String username = request.username() == null || request.username().isBlank()
                ? teacherMapper.selectStudentUsername(id)
                : request.username().trim();
        if (username == null || username.isBlank()) {
            throw new ResponseStatusException(HttpStatus.BAD_REQUEST, "账号不能为空");
        }
        Long groupId = null;
        if (request.groupName() != null && !request.groupName().isBlank()) {
            groupId = teacherMapper.selectGroupIdByName(request.groupName().trim());
            if (groupId == null) {
                throw new ResponseStatusException(HttpStatus.BAD_REQUEST, "分组不存在：" + request.groupName());
            }
        }
        try {
            teacherMapper.updateStudent(id, request.realName().trim(), username,
                    request.studentNo() == null ? "" : request.studentNo().trim(), groupId);
        } catch (Exception e) {
            log.warn("Failed to update student {}: {}", id, e.getMessage());
            throw new ResponseStatusException(HttpStatus.BAD_REQUEST, "账号已存在或学生信息不合法");
        }
    }

    @Transactional
    public void deleteStudent(Long id) {
        if (id == null || teacherMapper.selectStudentId(id) == null) {
            throw new ResponseStatusException(HttpStatus.NOT_FOUND, "学生不存在");
        }
        // Revoke first so a disabled or currently logged-in account cannot
        // continue using a token after its row and history are removed.
        tokenStore.revokeUser(id);
        List<Long> submissionIds = teacherMapper.selectSubmissionIdsByUser(id);
        if (submissionIds != null && !submissionIds.isEmpty()) {
            teacherMapper.deleteProcessedJudgeEvents(submissionIds);
        }
        teacherMapper.deleteAiSuggestions(id);
        teacherMapper.deleteStudentActivity(id);
        teacherMapper.deleteNotificationReads(id);
        teacherMapper.deleteLegacySqlSubmissions(id);
        teacherMapper.deleteSubmissions(id);
        if (teacherMapper.deleteStudent(id) == 0) {
            throw new ResponseStatusException(HttpStatus.CONFLICT, "学生删除失败，请重试");
        }
    }

    public void updateStudentStatus(Long id, String status) {
        if (id == null || teacherMapper.selectStudentId(id) == null) {
            throw new ResponseStatusException(HttpStatus.NOT_FOUND, "学生不存在");
        }
        String normalized = status == null ? "" : status.trim().toUpperCase();
        if (!"ACTIVE".equals(normalized) && !"DISABLED".equals(normalized)) {
            throw new ResponseStatusException(HttpStatus.BAD_REQUEST, "状态值非法");
        }
        teacherMapper.updateStudentStatus(id, normalized);
        if ("DISABLED".equals(normalized)) {
            tokenStore.revokeUser(id);
        }
    }

    public void resetStudentPassword(Long id, String newPassword) {
        if (id == null || teacherMapper.selectStudentId(id) == null) {
            throw new ResponseStatusException(HttpStatus.NOT_FOUND, "学生不存在");
        }
        String pwd = (newPassword == null || newPassword.isBlank()) ? "123456" : newPassword.trim();
        if (pwd.length() < 6) {
            throw new ResponseStatusException(HttpStatus.BAD_REQUEST, "密码长度至少 6 位");
        }
        teacherMapper.updateStudentPassword(id, new BCryptPasswordEncoder().encode(pwd));
        tokenStore.revokeUser(id);
    }

    // ===== 教师账号管理 =====

    public List<TeacherAccountResponse> teachers() {
        try {
            return teacherMapper.selectTeachers().stream().map(this::toTeacher).toList();
        } catch (Exception e) {
            log.warn("Failed to load teachers from DB: {}", e.getMessage());
            return List.of();
        }
    }

    public void createTeacher(TeacherCreateRequest request) {
        if (request == null || request.username() == null || request.username().isBlank()) {
            throw new ResponseStatusException(HttpStatus.BAD_REQUEST, "账号不能为空");
        }
        if (request.realName() == null || request.realName().isBlank()) {
            throw new ResponseStatusException(HttpStatus.BAD_REQUEST, "姓名不能为空");
        }
        String username = request.username().trim();
        if (teacherMapper.countByUsername(username) > 0) {
            throw new ResponseStatusException(HttpStatus.BAD_REQUEST, "账号已存在：" + username);
        }
        String password = (request.password() == null || request.password().isBlank()) ? "123456" : request.password().trim();
        if (password.length() < 6) {
            throw new ResponseStatusException(HttpStatus.BAD_REQUEST, "密码长度至少 6 位");
        }
        String email = request.email() == null ? "" : request.email().trim();
        try {
            teacherMapper.insertTeacher(
                    username,
                    new BCryptPasswordEncoder().encode(password),
                    request.realName().trim(),
                    email
            );
        } catch (Exception e) {
            log.warn("Failed to create teacher {}: {}", username, e.getMessage());
            throw new ResponseStatusException(HttpStatus.BAD_REQUEST, "教师账号创建失败，账号可能已存在");
        }
    }

    public void updateTeacherStatus(Long id, String status) {
        if (id == null || teacherMapper.selectTeacherId(id) == null) {
            throw new ResponseStatusException(HttpStatus.NOT_FOUND, "教师不存在");
        }
        String normalized = status == null ? "" : status.trim().toUpperCase();
        if (!"ACTIVE".equals(normalized) && !"DISABLED".equals(normalized)) {
            throw new ResponseStatusException(HttpStatus.BAD_REQUEST, "状态值非法");
        }
        teacherMapper.updateTeacherStatus(id, normalized);
        if ("DISABLED".equals(normalized)) {
            tokenStore.revokeUser(id);
        }
    }

    public void resetTeacherPassword(Long id, String newPassword) {
        if (id == null || teacherMapper.selectTeacherId(id) == null) {
            throw new ResponseStatusException(HttpStatus.NOT_FOUND, "教师不存在");
        }
        String pwd = (newPassword == null || newPassword.isBlank()) ? "123456" : newPassword.trim();
        if (pwd.length() < 6) {
            throw new ResponseStatusException(HttpStatus.BAD_REQUEST, "密码长度至少 6 位");
        }
        teacherMapper.updateTeacherPassword(id, new BCryptPasswordEncoder().encode(pwd));
        tokenStore.revokeUser(id);
    }

    private TeacherAccountResponse toTeacher(Map<String, Object> row) {
        return new TeacherAccountResponse(
                ((Number) row.get("id")).longValue(),
                (String) row.get("username"),
                (String) row.get("realName"),
                (String) row.get("email"),
                (String) row.get("status")
        );
    }


    public byte[] exportGrades(ExportRequest request) {
        Long groupId = (request != null && request.groupId() != null && request.groupId() > 0) ? request.groupId() : null;
        String startDate = normalizeDate(request == null ? null : request.startDate());
        String endDate = normalizeDate(request == null ? null : request.endDate());
        List<Map<String, Object>> data = teacherMapper.selectGradeData(groupId, null, startDate, endDate);
        return isCsv(request == null ? null : request.format()) ? generateGradeCsv(data) : generateGradeExcel(data);
    }

    private static String normalizeDate(String value) {
        return (value == null || value.isBlank()) ? null : value.trim();
    }

    public static boolean isCsv(String format) {
        return format != null && "csv".equalsIgnoreCase(format.trim());
    }

    private static final String[] GRADE_COLS = {"学号", "姓名", "分组", "题目", "提交次数", "最高分", "通过状态"};

    private byte[] generateGradeCsv(List<Map<String, Object>> data) {
        StringBuilder sb = new StringBuilder();
        sb.append('﻿'); // UTF-8 BOM，确保 Excel 正确识别中文
        sb.append(String.join(",", GRADE_COLS)).append("\r\n");
        for (Map<String, Object> row : data) {
            int passed = row.get("passed") == null ? 0 : ((Number) row.get("passed")).intValue();
            int submitCount = row.get("submitCount") == null ? 0 : ((Number) row.get("submitCount")).intValue();
            int bestScore = row.get("bestScore") == null ? 0 : ((Number) row.get("bestScore")).intValue();
            sb.append(csvCell((String) row.getOrDefault("studentNo", ""))).append(',')
              .append(csvCell((String) row.getOrDefault("realName", ""))).append(',')
              .append(csvCell((String) row.getOrDefault("groupName", ""))).append(',')
              .append(csvCell((String) row.getOrDefault("problemTitle", ""))).append(',')
              .append(submitCount).append(',')
              .append(bestScore).append(',')
              .append(csvCell(passed == 1 ? "通过" : "未通过")).append("\r\n");
        }
        return sb.toString().getBytes(java.nio.charset.StandardCharsets.UTF_8);
    }

    private String csvCell(String value) {
        if (value == null) {
            return "";
        }
        if (value.contains(",") || value.contains("\"") || value.contains("\n") || value.contains("\r")) {
            return "\"" + value.replace("\"", "\"\"") + "\"";
        }
        return value;
    }

    public byte[] exportStudentGrades(Long studentId) {
        if (studentId == null || studentId <= 0) {
            throw new ResponseStatusException(HttpStatus.BAD_REQUEST, "学生ID不能为空");
        }
        List<Map<String, Object>> data = teacherMapper.selectGradeData(null, studentId, null, null);
        return generateGradeExcel(data);
    }

    private byte[] generateGradeExcel(List<Map<String, Object>> data) {
        try (Workbook wb = new XSSFWorkbook(); ByteArrayOutputStream out = new ByteArrayOutputStream()) {
            Sheet sheet = wb.createSheet("成绩导出");
            Row header = sheet.createRow(0);
            String[] cols = {"学号", "姓名", "分组", "题目", "提交次数", "最高分", "通过状态"};
            for (int i = 0; i < cols.length; i++) {
                header.createCell(i).setCellValue(cols[i]);
            }
            int rowIdx = 1;
            for (Map<String, Object> row : data) {
                Row r = sheet.createRow(rowIdx++);
                r.createCell(0).setCellValue((String) row.getOrDefault("studentNo", ""));
                r.createCell(1).setCellValue((String) row.getOrDefault("realName", ""));
                r.createCell(2).setCellValue((String) row.getOrDefault("groupName", ""));
                r.createCell(3).setCellValue((String) row.getOrDefault("problemTitle", ""));
                r.createCell(4).setCellValue(row.get("submitCount") == null ? 0 : ((Number) row.get("submitCount")).intValue());
                r.createCell(5).setCellValue(row.get("bestScore") == null ? 0 : ((Number) row.get("bestScore")).intValue());
                int passed = row.get("passed") == null ? 0 : ((Number) row.get("passed")).intValue();
                r.createCell(6).setCellValue(passed == 1 ? "通过" : "未通过");
            }
            setColumnWidths(sheet, 18, 18, 24, 36, 12, 12, 14);
            sheet.createFreezePane(0, 1);
            wb.write(out);
            return out.toByteArray();
        } catch (IOException e) {
            throw new ResponseStatusException(HttpStatus.INTERNAL_SERVER_ERROR, "导出失败");
        }
    }

    public void createGroup(GroupRequest request) {
        if (request == null || request.name() == null || request.name().isBlank()) {
            throw new ResponseStatusException(HttpStatus.BAD_REQUEST, "分组名称不能为空");
        }
        teacherMapper.insertGroup(request.name().trim(),
                request.teacherName() == null ? "" : request.teacherName().trim(),
                request.description() == null ? "" : request.description().trim());
    }

    public void updateGroup(Long id, GroupRequest request) {
        if (id == null || teacherMapper.selectGroupById(id) == null) {
            throw new ResponseStatusException(HttpStatus.NOT_FOUND, "分组不存在");
        }
        if (request == null || request.name() == null || request.name().isBlank()) {
            throw new ResponseStatusException(HttpStatus.BAD_REQUEST, "分组名称不能为空");
        }
        teacherMapper.updateGroup(id, request.name().trim(),
                request.teacherName() == null ? "" : request.teacherName().trim(),
                request.description() == null ? "" : request.description().trim());
    }

    @Transactional
    public void deleteGroup(Long id) {
        if (id == null || teacherMapper.selectGroupById(id) == null) {
            throw new ResponseStatusException(HttpStatus.NOT_FOUND, "分组不存在");
        }
        // Clear group_id for all students in this group
        List<Map<String, Object>> members = teacherMapper.selectGroupMembers(id);
        for (Map<String, Object> m : members) {
            teacherMapper.removeUserFromGroup(((Number) m.get("id")).longValue());
        }
        teacherMapper.deleteGroup(id);
    }

    public List<StudentResponse> getGroupMembers(Long groupId) {
        if (groupId == null || teacherMapper.selectGroupById(groupId) == null) {
            throw new ResponseStatusException(HttpStatus.NOT_FOUND, "分组不存在");
        }
        return teacherMapper.selectGroupMembers(groupId).stream().map(this::toStudent).toList();
    }

    public void addGroupMembers(Long groupId, List<Long> studentIds) {
        if (groupId == null || teacherMapper.selectGroupById(groupId) == null) {
            throw new ResponseStatusException(HttpStatus.NOT_FOUND, "分组不存在");
        }
        if (studentIds == null) return;
        for (Long studentId : studentIds) {
            teacherMapper.assignUserToGroup(studentId, groupId);
        }
    }

    public void removeGroupMembers(Long groupId, List<Long> studentIds) {
        if (groupId == null || teacherMapper.selectGroupById(groupId) == null) {
            throw new ResponseStatusException(HttpStatus.NOT_FOUND, "分组不存在");
        }
        if (studentIds == null) return;
        for (Long studentId : studentIds) {
            teacherMapper.removeUserFromGroup(studentId);
        }
    }

    public byte[] exportStudentTemplate() {
        try (Workbook wb = new XSSFWorkbook(); ByteArrayOutputStream out = new ByteArrayOutputStream()) {
            Sheet sheet = wb.createSheet("学生导入模板");
            Row header = sheet.createRow(0);
            String[] cols = {"学号", "姓名", "账号", "密码", "分组"};
            for (int i = 0; i < cols.length; i++) {
                header.createCell(i).setCellValue(cols[i]);
            }
            // Use a real group name from the database instead of a hard-coded sample
            // value, and expose the same names in a hidden sheet for Excel validation.
            List<Map<String, Object>> groups = teacherMapper.selectGroups();
            Sheet groupSheet = wb.createSheet("可选分组");
            Row groupHeader = groupSheet.createRow(0);
            groupHeader.createCell(0).setCellValue("分组名称");
            int groupRow = 1;
            for (Map<String, Object> group : groups) {
                String name = String.valueOf(group.getOrDefault("name", "")).trim();
                if (!name.isEmpty()) groupSheet.createRow(groupRow++).createCell(0).setCellValue(name);
            }
            wb.setSheetVisibility(wb.getSheetIndex(groupSheet), org.apache.poi.ss.usermodel.SheetVisibility.VERY_HIDDEN);

            Row example = sheet.createRow(1);
            example.createCell(0).setCellValue("20260001");
            example.createCell(1).setCellValue("张三");
            example.createCell(2).setCellValue("zhangsan");
            example.createCell(3).setCellValue("123456");
            if (groupRow > 1) example.createCell(4).setCellValue(groupSheet.getRow(1).getCell(0).getStringCellValue());

            if (groupRow > 1) {
                DataValidationHelper helper = sheet.getDataValidationHelper();
                Name groupOptions = wb.createName();
                groupOptions.setNameName("StudentGroupOptions");
                groupOptions.setRefersToFormula("'可选分组'!$A$2:$A$" + groupRow);
                DataValidationConstraint constraint = helper.createFormulaListConstraint("StudentGroupOptions");
                DataValidation validation = helper.createValidation(constraint, new CellRangeAddressList(1, 1000, 4, 4));
                validation.setSuppressDropDownArrow(false);
                validation.setShowErrorBox(true);
                sheet.addValidationData(validation);
            }
            setColumnWidths(sheet, 18, 18, 20, 16, 24);
            sheet.createFreezePane(0, 1);
            wb.write(out);
            return out.toByteArray();
        } catch (IOException e) {
            throw new ResponseStatusException(HttpStatus.INTERNAL_SERVER_ERROR, "生成模板失败");
        }
    }

    public int importStudents(MultipartFile file) {
        if (file == null || file.isEmpty()) {
            throw new ResponseStatusException(HttpStatus.BAD_REQUEST, "请上传文件");
        }
        BCryptPasswordEncoder encoder = new BCryptPasswordEncoder();
        int count = 0;
        try (InputStream is = file.getInputStream(); Workbook wb = WorkbookFactory.create(is)) {
            Sheet sheet = wb.getSheetAt(0);
            // Skip header row
            for (int i = 1; i <= sheet.getLastRowNum(); i++) {
                Row row = sheet.getRow(i);
                if (row == null) continue;
                String studentNo = getCellStr(row.getCell(0));
                String realName = getCellStr(row.getCell(1));
                String username = getCellStr(row.getCell(2));
                String password = getCellStr(row.getCell(3));
                String groupName = getCellStr(row.getCell(4));
                if (username.isEmpty()) continue;
                Long groupId = groupName.isEmpty() ? null : findGroupId(groupName);
                if (!groupName.isEmpty() && groupId == null) {
                    log.warn("Skip group assignment for {}: group not found [{}]", username, groupName);
                }
                String passwordHash = password.isEmpty() ? "" : encoder.encode(password);
                try {
                    teacherMapper.insertStudent(username, passwordHash, realName, studentNo, groupId);
                    count++;
                } catch (Exception e) {
                    log.warn("Skip student {}: {}", username, e.getMessage());
                }
            }
        } catch (IOException e) {
            throw new ResponseStatusException(HttpStatus.BAD_REQUEST, "文件解析失败");
        }
        return count;
    }

    public byte[] exportGroupMembers(Long groupId) {
        if (groupId == null || teacherMapper.selectGroupById(groupId) == null) {
            throw new ResponseStatusException(HttpStatus.NOT_FOUND, "分组不存在");
        }
        List<Map<String, Object>> members = teacherMapper.selectGroupMembers(groupId);
        try (Workbook wb = new XSSFWorkbook(); ByteArrayOutputStream out = new ByteArrayOutputStream()) {
            Sheet sheet = wb.createSheet("分组成员");
            Row header = sheet.createRow(0);
            String[] cols = {"学号", "姓名", "账号", "状态"};
            for (int i = 0; i < cols.length; i++) {
                header.createCell(i).setCellValue(cols[i]);
            }
            int rowIdx = 1;
            for (Map<String, Object> m : members) {
                Row row = sheet.createRow(rowIdx++);
                row.createCell(0).setCellValue((String) m.getOrDefault("studentNo", ""));
                row.createCell(1).setCellValue((String) m.getOrDefault("realName", ""));
                row.createCell(2).setCellValue((String) m.getOrDefault("username", ""));
                row.createCell(3).setCellValue((String) m.getOrDefault("status", ""));
            }
            setColumnWidths(sheet, 18, 18, 20, 14);
            sheet.createFreezePane(0, 1);
            wb.write(out);
            return out.toByteArray();
        } catch (IOException e) {
            throw new ResponseStatusException(HttpStatus.INTERNAL_SERVER_ERROR, "导出失败");
        }
    }

    public int importGroupMembers(Long groupId, MultipartFile file) {
        if (groupId == null || teacherMapper.selectGroupById(groupId) == null) {
            throw new ResponseStatusException(HttpStatus.NOT_FOUND, "分组不存在");
        }
        if (file == null || file.isEmpty()) {
            throw new ResponseStatusException(HttpStatus.BAD_REQUEST, "请上传文件");
        }
        int count = 0;
        try (InputStream is = file.getInputStream(); Workbook wb = new XSSFWorkbook(is)) {
            Sheet sheet = wb.getSheetAt(0);
            for (int i = 1; i <= sheet.getLastRowNum(); i++) {
                Row row = sheet.getRow(i);
                if (row == null) continue;
                String studentNo = getCellStr(row.getCell(0));
                // Try to find student by student_no
                if (studentNo.isEmpty()) continue;
                // Find user ID from student_no - query all students and match
                List<Map<String, Object>> allStudents = teacherMapper.selectStudents();
                for (Map<String, Object> s : allStudents) {
                    if (studentNo.equals(s.get("studentNo"))) {
                        Long userId = ((Number) s.get("id")).longValue();
                        teacherMapper.assignUserToGroup(userId, groupId);
                        count++;
                        break;
                    }
                }
            }
        } catch (IOException e) {
            throw new ResponseStatusException(HttpStatus.BAD_REQUEST, "文件解析失败");
        }
        return count;
    }

    private Long findGroupId(String value) {
        String normalized = normalizeGroupName(value);
        if (normalized.isEmpty()) return null;
        for (Map<String, Object> group : teacherMapper.selectGroups()) {
            String name = String.valueOf(group.getOrDefault("name", ""));
            if (normalized.equals(normalizeGroupName(name))) {
                Object id = group.get("id");
                return id instanceof Number ? ((Number) id).longValue() : null;
            }
        }
        return null;
    }

    private String normalizeGroupName(String value) {
        return value == null ? "" : value.replaceAll("[\\s\\u00a0\\u3000]+", "").trim().toLowerCase(Locale.ROOT);
    }

    private void setColumnWidths(Sheet sheet, int... widths) {
        for (int i = 0; i < widths.length; i++) {
            sheet.setColumnWidth(i, Math.min(widths[i], 255) * 256);
        }
    }

    private String getCellStr(Cell cell) {
        if (cell == null) return "";
        return new org.apache.poi.ss.usermodel.DataFormatter().formatCellValue(cell).trim();
    }

    private StudentResponse toStudent(Map<String, Object> row) {
        return new StudentResponse(
                ((Number) row.get("id")).longValue(),
                (String) row.get("username"),
                (String) row.get("studentNo"),
                (String) row.get("realName"),
                row.get("groupName") == null || String.valueOf(row.get("groupName")).isBlank()
                        ? "defaults" : String.valueOf(row.get("groupName")),
                (String) row.get("status")
        );
    }

    private ClassGroupResponse toGroup(Map<String, Object> row) {
        Object count = row.get("studentCount");
        return new ClassGroupResponse(
                ((Number) row.get("id")).longValue(),
                (String) row.get("name"),
                (String) row.get("teacherName"),
                count == null ? 0 : ((Number) count).intValue(),
                (String) row.get("description")
        );
    }
}
