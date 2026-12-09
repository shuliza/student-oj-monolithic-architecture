/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  org.apache.poi.ss.usermodel.Cell
 *  org.apache.poi.ss.usermodel.DataFormatter
 *  org.apache.poi.ss.usermodel.DataValidation
 *  org.apache.poi.ss.usermodel.DataValidationConstraint
 *  org.apache.poi.ss.usermodel.DataValidationHelper
 *  org.apache.poi.ss.usermodel.Name
 *  org.apache.poi.ss.usermodel.Row
 *  org.apache.poi.ss.usermodel.Sheet
 *  org.apache.poi.ss.usermodel.SheetVisibility
 *  org.apache.poi.ss.usermodel.Workbook
 *  org.apache.poi.ss.usermodel.WorkbookFactory
 *  org.apache.poi.ss.util.CellRangeAddressList
 *  org.apache.poi.xssf.usermodel.XSSFWorkbook
 *  org.slf4j.Logger
 *  org.slf4j.LoggerFactory
 *  org.springframework.http.HttpStatus
 *  org.springframework.http.HttpStatusCode
 *  org.springframework.security.crypto.bcrypt.BCryptPasswordEncoder
 *  org.springframework.stereotype.Service
 *  org.springframework.transaction.annotation.Transactional
 *  org.springframework.web.multipart.MultipartFile
 *  org.springframework.web.server.ResponseStatusException
 */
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
import java.io.OutputStream;
import java.nio.charset.StandardCharsets;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import org.apache.poi.ss.usermodel.Cell;
import org.apache.poi.ss.usermodel.DataFormatter;
import org.apache.poi.ss.usermodel.DataValidation;
import org.apache.poi.ss.usermodel.DataValidationConstraint;
import org.apache.poi.ss.usermodel.DataValidationHelper;
import org.apache.poi.ss.usermodel.Name;
import org.apache.poi.ss.usermodel.Row;
import org.apache.poi.ss.usermodel.Sheet;
import org.apache.poi.ss.usermodel.SheetVisibility;
import org.apache.poi.ss.usermodel.Workbook;
import org.apache.poi.ss.usermodel.WorkbookFactory;
import org.apache.poi.ss.util.CellRangeAddressList;
import org.apache.poi.xssf.usermodel.XSSFWorkbook;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.http.HttpStatus;
import org.springframework.http.HttpStatusCode;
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
    private static final String[] GRADE_COLS = new String[]{"\u5b66\u53f7", "\u59d3\u540d", "\u5206\u7ec4", "\u9898\u76ee", "\u63d0\u4ea4\u6b21\u6570", "\u6700\u9ad8\u5206", "\u901a\u8fc7\u72b6\u6001"};

    public TeacherService(TeacherMapper teacherMapper, TokenStore tokenStore) {
        this.teacherMapper = teacherMapper;
        this.tokenStore = tokenStore;
    }

    public List<StudentResponse> students() {
        try {
            return this.teacherMapper.selectStudents().stream().map(this::toStudent).toList();
        }
        catch (Exception e) {
            log.warn("Failed to load students from DB: {}", (Object)e.getMessage());
            return List.of();
        }
    }

    public List<ClassGroupResponse> groups() {
        try {
            return this.teacherMapper.selectGroups().stream().map(this::toGroup).toList();
        }
        catch (Exception e) {
            log.warn("Failed to load groups from DB: {}", (Object)e.getMessage());
            return List.of();
        }
    }

    public void createStudent(StudentCreateRequest request) {
        String password;
        if (request == null || request.username() == null || request.username().isBlank()) {
            throw new ResponseStatusException((HttpStatusCode)HttpStatus.BAD_REQUEST, "\u8d26\u53f7\u4e0d\u80fd\u4e3a\u7a7a");
        }
        if (request.realName() == null || request.realName().isBlank()) {
            throw new ResponseStatusException((HttpStatusCode)HttpStatus.BAD_REQUEST, "\u59d3\u540d\u4e0d\u80fd\u4e3a\u7a7a");
        }
        String string = password = request.password() == null || request.password().isBlank() ? "123456" : request.password().trim();
        if (password.length() < 6) {
            throw new ResponseStatusException((HttpStatusCode)HttpStatus.BAD_REQUEST, "\u5bc6\u7801\u957f\u5ea6\u81f3\u5c11 6 \u4f4d");
        }
        Long groupId = null;
        if (request.groupName() != null && !request.groupName().isBlank() && (groupId = this.teacherMapper.selectGroupIdByName(request.groupName().trim())) == null) {
            throw new ResponseStatusException((HttpStatusCode)HttpStatus.BAD_REQUEST, "\u5206\u7ec4\u4e0d\u5b58\u5728\uff1a" + request.groupName());
        }
        try {
            this.teacherMapper.insertStudent(request.username().trim(), new BCryptPasswordEncoder().encode((CharSequence)password), request.realName().trim(), request.studentNo() == null ? "" : request.studentNo().trim(), groupId);
        }
        catch (Exception e) {
            log.warn("Failed to create student {}: {}", (Object)request.username(), (Object)e.getMessage());
            throw new ResponseStatusException((HttpStatusCode)HttpStatus.BAD_REQUEST, "\u5b66\u751f\u8d26\u53f7\u6216\u5b66\u53f7\u5df2\u5b58\u5728");
        }
    }

    public void updateStudent(Long id, StudentUpdateRequest request) {
        String username;
        if (id == null || this.teacherMapper.selectStudentId(id) == null) {
            throw new ResponseStatusException((HttpStatusCode)HttpStatus.NOT_FOUND, "\u5b66\u751f\u4e0d\u5b58\u5728");
        }
        if (request == null || request.realName() == null || request.realName().isBlank()) {
            throw new ResponseStatusException((HttpStatusCode)HttpStatus.BAD_REQUEST, "\u59d3\u540d\u4e0d\u80fd\u4e3a\u7a7a");
        }
        String string = username = request.username() == null || request.username().isBlank() ? this.teacherMapper.selectStudentUsername(id) : request.username().trim();
        if (username == null || username.isBlank()) {
            throw new ResponseStatusException((HttpStatusCode)HttpStatus.BAD_REQUEST, "\u8d26\u53f7\u4e0d\u80fd\u4e3a\u7a7a");
        }
        Long groupId = null;
        if (request.groupName() != null && !request.groupName().isBlank() && (groupId = this.teacherMapper.selectGroupIdByName(request.groupName().trim())) == null) {
            throw new ResponseStatusException((HttpStatusCode)HttpStatus.BAD_REQUEST, "\u5206\u7ec4\u4e0d\u5b58\u5728\uff1a" + request.groupName());
        }
        try {
            this.teacherMapper.updateStudent(id, request.realName().trim(), username, request.studentNo() == null ? "" : request.studentNo().trim(), groupId);
        }
        catch (Exception e) {
            log.warn("Failed to update student {}: {}", (Object)id, (Object)e.getMessage());
            throw new ResponseStatusException((HttpStatusCode)HttpStatus.BAD_REQUEST, "\u8d26\u53f7\u5df2\u5b58\u5728\u6216\u5b66\u751f\u4fe1\u606f\u4e0d\u5408\u6cd5");
        }
    }

    @Transactional
    public void deleteStudent(Long id) {
        if (id == null || this.teacherMapper.selectStudentId(id) == null) {
            throw new ResponseStatusException((HttpStatusCode)HttpStatus.NOT_FOUND, "\u5b66\u751f\u4e0d\u5b58\u5728");
        }
        this.tokenStore.revokeUser(id);
        List<Long> submissionIds = this.teacherMapper.selectSubmissionIdsByUser(id);
        if (submissionIds != null && !submissionIds.isEmpty()) {
            this.teacherMapper.deleteProcessedJudgeEvents(submissionIds);
        }
        this.teacherMapper.deleteAiSuggestions(id);
        this.teacherMapper.deleteStudentActivity(id);
        this.teacherMapper.deleteNotificationReads(id);
        this.teacherMapper.deleteLegacySqlSubmissions(id);
        this.teacherMapper.deleteSubmissions(id);
        if (this.teacherMapper.deleteStudent(id) == 0) {
            throw new ResponseStatusException((HttpStatusCode)HttpStatus.CONFLICT, "\u5b66\u751f\u5220\u9664\u5931\u8d25\uff0c\u8bf7\u91cd\u8bd5");
        }
    }

    public void updateStudentStatus(Long id, String status) {
        String normalized;
        if (id == null || this.teacherMapper.selectStudentId(id) == null) {
            throw new ResponseStatusException((HttpStatusCode)HttpStatus.NOT_FOUND, "\u5b66\u751f\u4e0d\u5b58\u5728");
        }
        String string = normalized = status == null ? "" : status.trim().toUpperCase();
        if (!"ACTIVE".equals(normalized) && !"DISABLED".equals(normalized)) {
            throw new ResponseStatusException((HttpStatusCode)HttpStatus.BAD_REQUEST, "\u72b6\u6001\u503c\u975e\u6cd5");
        }
        this.teacherMapper.updateStudentStatus(id, normalized);
        if ("DISABLED".equals(normalized)) {
            this.tokenStore.revokeUser(id);
        }
    }

    public void resetStudentPassword(Long id, String newPassword) {
        String pwd;
        if (id == null || this.teacherMapper.selectStudentId(id) == null) {
            throw new ResponseStatusException((HttpStatusCode)HttpStatus.NOT_FOUND, "\u5b66\u751f\u4e0d\u5b58\u5728");
        }
        String string = pwd = newPassword == null || newPassword.isBlank() ? "123456" : newPassword.trim();
        if (pwd.length() < 6) {
            throw new ResponseStatusException((HttpStatusCode)HttpStatus.BAD_REQUEST, "\u5bc6\u7801\u957f\u5ea6\u81f3\u5c11 6 \u4f4d");
        }
        this.teacherMapper.updateStudentPassword(id, new BCryptPasswordEncoder().encode((CharSequence)pwd));
        this.tokenStore.revokeUser(id);
    }

    public List<TeacherAccountResponse> teachers() {
        try {
            return this.teacherMapper.selectTeachers().stream().map(this::toTeacher).toList();
        }
        catch (Exception e) {
            log.warn("Failed to load teachers from DB: {}", (Object)e.getMessage());
            return List.of();
        }
    }

    public void createTeacher(TeacherCreateRequest request) {
        String password;
        if (request == null || request.username() == null || request.username().isBlank()) {
            throw new ResponseStatusException((HttpStatusCode)HttpStatus.BAD_REQUEST, "\u8d26\u53f7\u4e0d\u80fd\u4e3a\u7a7a");
        }
        if (request.realName() == null || request.realName().isBlank()) {
            throw new ResponseStatusException((HttpStatusCode)HttpStatus.BAD_REQUEST, "\u59d3\u540d\u4e0d\u80fd\u4e3a\u7a7a");
        }
        String username = request.username().trim();
        if (this.teacherMapper.countByUsername(username) > 0) {
            throw new ResponseStatusException((HttpStatusCode)HttpStatus.BAD_REQUEST, "\u8d26\u53f7\u5df2\u5b58\u5728\uff1a" + username);
        }
        String string = password = request.password() == null || request.password().isBlank() ? "123456" : request.password().trim();
        if (password.length() < 6) {
            throw new ResponseStatusException((HttpStatusCode)HttpStatus.BAD_REQUEST, "\u5bc6\u7801\u957f\u5ea6\u81f3\u5c11 6 \u4f4d");
        }
        String email = request.email() == null ? "" : request.email().trim();
        try {
            this.teacherMapper.insertTeacher(username, new BCryptPasswordEncoder().encode((CharSequence)password), request.realName().trim(), email);
        }
        catch (Exception e) {
            log.warn("Failed to create teacher {}: {}", (Object)username, (Object)e.getMessage());
            throw new ResponseStatusException((HttpStatusCode)HttpStatus.BAD_REQUEST, "\u6559\u5e08\u8d26\u53f7\u521b\u5efa\u5931\u8d25\uff0c\u8d26\u53f7\u53ef\u80fd\u5df2\u5b58\u5728");
        }
    }

    public void updateTeacherStatus(Long id, String status) {
        String normalized;
        if (id == null || this.teacherMapper.selectTeacherId(id) == null) {
            throw new ResponseStatusException((HttpStatusCode)HttpStatus.NOT_FOUND, "\u6559\u5e08\u4e0d\u5b58\u5728");
        }
        String string = normalized = status == null ? "" : status.trim().toUpperCase();
        if (!"ACTIVE".equals(normalized) && !"DISABLED".equals(normalized)) {
            throw new ResponseStatusException((HttpStatusCode)HttpStatus.BAD_REQUEST, "\u72b6\u6001\u503c\u975e\u6cd5");
        }
        this.teacherMapper.updateTeacherStatus(id, normalized);
        if ("DISABLED".equals(normalized)) {
            this.tokenStore.revokeUser(id);
        }
    }

    public void resetTeacherPassword(Long id, String newPassword) {
        String pwd;
        if (id == null || this.teacherMapper.selectTeacherId(id) == null) {
            throw new ResponseStatusException((HttpStatusCode)HttpStatus.NOT_FOUND, "\u6559\u5e08\u4e0d\u5b58\u5728");
        }
        String string = pwd = newPassword == null || newPassword.isBlank() ? "123456" : newPassword.trim();
        if (pwd.length() < 6) {
            throw new ResponseStatusException((HttpStatusCode)HttpStatus.BAD_REQUEST, "\u5bc6\u7801\u957f\u5ea6\u81f3\u5c11 6 \u4f4d");
        }
        this.teacherMapper.updateTeacherPassword(id, new BCryptPasswordEncoder().encode((CharSequence)pwd));
        this.tokenStore.revokeUser(id);
    }

    private TeacherAccountResponse toTeacher(Map<String, Object> row) {
        return new TeacherAccountResponse(((Number)row.get("id")).longValue(), (String)row.get("username"), (String)row.get("realName"), (String)row.get("email"), (String)row.get("status"));
    }

    public byte[] exportGrades(ExportRequest request) {
        Long groupId = request != null && request.groupId() != null && request.groupId() > 0L ? request.groupId() : null;
        String startDate = TeacherService.normalizeDate(request == null ? null : request.startDate());
        String endDate = TeacherService.normalizeDate(request == null ? null : request.endDate());
        List<Map<String, Object>> data = this.teacherMapper.selectGradeData(groupId, null, startDate, endDate);
        return TeacherService.isCsv(request == null ? null : request.format()) ? this.generateGradeCsv(data) : this.generateGradeExcel(data);
    }

    private static String normalizeDate(String value) {
        return value == null || value.isBlank() ? null : value.trim();
    }

    public static boolean isCsv(String format) {
        return format != null && "csv".equalsIgnoreCase(format.trim());
    }

    private byte[] generateGradeCsv(List<Map<String, Object>> data) {
        StringBuilder sb = new StringBuilder();
        sb.append('\ufeff');
        sb.append(String.join((CharSequence)",", GRADE_COLS)).append("\r\n");
        for (Map<String, Object> row : data) {
            int passed = row.get("passed") == null ? 0 : ((Number)row.get("passed")).intValue();
            int submitCount = row.get("submitCount") == null ? 0 : ((Number)row.get("submitCount")).intValue();
            int bestScore = row.get("bestScore") == null ? 0 : ((Number)row.get("bestScore")).intValue();
            sb.append(this.csvCell((String)row.getOrDefault("studentNo", ""))).append(',').append(this.csvCell((String)row.getOrDefault("realName", ""))).append(',').append(this.csvCell((String)row.getOrDefault("groupName", ""))).append(',').append(this.csvCell((String)row.getOrDefault("problemTitle", ""))).append(',').append(submitCount).append(',').append(bestScore).append(',').append(this.csvCell(passed == 1 ? "\u901a\u8fc7" : "\u672a\u901a\u8fc7")).append("\r\n");
        }
        return sb.toString().getBytes(StandardCharsets.UTF_8);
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
        if (studentId == null || studentId <= 0L) {
            throw new ResponseStatusException((HttpStatusCode)HttpStatus.BAD_REQUEST, "\u5b66\u751fID\u4e0d\u80fd\u4e3a\u7a7a");
        }
        List<Map<String, Object>> data = this.teacherMapper.selectGradeData(null, studentId, null, null);
        return this.generateGradeExcel(data);
    }

    /*
     * Enabled aggressive exception aggregation
     */
    private byte[] generateGradeExcel(List<Map<String, Object>> data) {
        try (XSSFWorkbook wb = new XSSFWorkbook();){
            byte[] object;
            try (ByteArrayOutputStream out = new ByteArrayOutputStream();){
                Sheet sheet = wb.createSheet("\u6210\u7ee9\u5bfc\u51fa");
                Row header = sheet.createRow(0);
                String[] cols = new String[]{"\u5b66\u53f7", "\u59d3\u540d", "\u5206\u7ec4", "\u9898\u76ee", "\u63d0\u4ea4\u6b21\u6570", "\u6700\u9ad8\u5206", "\u901a\u8fc7\u72b6\u6001"};
                for (int i = 0; i < cols.length; ++i) {
                    header.createCell(i).setCellValue(cols[i]);
                }
                int rowIdx = 1;
                for (Map<String, Object> row : data) {
                    Row r = sheet.createRow(rowIdx++);
                    r.createCell(0).setCellValue((String)row.getOrDefault("studentNo", ""));
                    r.createCell(1).setCellValue((String)row.getOrDefault("realName", ""));
                    r.createCell(2).setCellValue((String)row.getOrDefault("groupName", ""));
                    r.createCell(3).setCellValue((String)row.getOrDefault("problemTitle", ""));
                    r.createCell(4).setCellValue(row.get("submitCount") == null ? 0.0 : (double)((Number)row.get("submitCount")).intValue());
                    r.createCell(5).setCellValue(row.get("bestScore") == null ? 0.0 : (double)((Number)row.get("bestScore")).intValue());
                    int passed = row.get("passed") == null ? 0 : ((Number)row.get("passed")).intValue();
                    r.createCell(6).setCellValue(passed == 1 ? "\u901a\u8fc7" : "\u672a\u901a\u8fc7");
                }
                this.setColumnWidths(sheet, 18, 18, 24, 36, 12, 12, 14);
                sheet.createFreezePane(0, 1);
                wb.write((OutputStream)out);
                object = out.toByteArray();
            }
            return object;
        }
        catch (IOException e) {
            throw new ResponseStatusException((HttpStatusCode)HttpStatus.INTERNAL_SERVER_ERROR, "\u5bfc\u51fa\u5931\u8d25");
        }
    }

    public void createGroup(GroupRequest request) {
        if (request == null || request.name() == null || request.name().isBlank()) {
            throw new ResponseStatusException((HttpStatusCode)HttpStatus.BAD_REQUEST, "\u5206\u7ec4\u540d\u79f0\u4e0d\u80fd\u4e3a\u7a7a");
        }
        this.teacherMapper.insertGroup(request.name().trim(), request.teacherName() == null ? "" : request.teacherName().trim(), request.description() == null ? "" : request.description().trim());
    }

    public void updateGroup(Long id, GroupRequest request) {
        if (id == null || this.teacherMapper.selectGroupById(id) == null) {
            throw new ResponseStatusException((HttpStatusCode)HttpStatus.NOT_FOUND, "\u5206\u7ec4\u4e0d\u5b58\u5728");
        }
        if (request == null || request.name() == null || request.name().isBlank()) {
            throw new ResponseStatusException((HttpStatusCode)HttpStatus.BAD_REQUEST, "\u5206\u7ec4\u540d\u79f0\u4e0d\u80fd\u4e3a\u7a7a");
        }
        this.teacherMapper.updateGroup(id, request.name().trim(), request.teacherName() == null ? "" : request.teacherName().trim(), request.description() == null ? "" : request.description().trim());
    }

    @Transactional
    public void deleteGroup(Long id) {
        if (id == null || this.teacherMapper.selectGroupById(id) == null) {
            throw new ResponseStatusException((HttpStatusCode)HttpStatus.NOT_FOUND, "\u5206\u7ec4\u4e0d\u5b58\u5728");
        }
        List<Map<String, Object>> members = this.teacherMapper.selectGroupMembers(id);
        for (Map<String, Object> m : members) {
            this.teacherMapper.removeUserFromGroup(((Number)m.get("id")).longValue());
        }
        this.teacherMapper.deleteGroup(id);
    }

    public List<StudentResponse> getGroupMembers(Long groupId) {
        if (groupId == null || this.teacherMapper.selectGroupById(groupId) == null) {
            throw new ResponseStatusException((HttpStatusCode)HttpStatus.NOT_FOUND, "\u5206\u7ec4\u4e0d\u5b58\u5728");
        }
        return this.teacherMapper.selectGroupMembers(groupId).stream().map(this::toStudent).toList();
    }

    public void addGroupMembers(Long groupId, List<Long> studentIds) {
        if (groupId == null || this.teacherMapper.selectGroupById(groupId) == null) {
            throw new ResponseStatusException((HttpStatusCode)HttpStatus.NOT_FOUND, "\u5206\u7ec4\u4e0d\u5b58\u5728");
        }
        if (studentIds == null) {
            return;
        }
        for (Long studentId : studentIds) {
            this.teacherMapper.assignUserToGroup(studentId, groupId);
        }
    }

    public void removeGroupMembers(Long groupId, List<Long> studentIds) {
        if (groupId == null || this.teacherMapper.selectGroupById(groupId) == null) {
            throw new ResponseStatusException((HttpStatusCode)HttpStatus.NOT_FOUND, "\u5206\u7ec4\u4e0d\u5b58\u5728");
        }
        if (studentIds == null) {
            return;
        }
        for (Long studentId : studentIds) {
            this.teacherMapper.removeUserFromGroup(studentId);
        }
    }

    /*
     * Enabled aggressive exception aggregation
     */
    public byte[] exportStudentTemplate() {
        try (XSSFWorkbook wb = new XSSFWorkbook();){
            byte[] byArray;
            try (ByteArrayOutputStream out = new ByteArrayOutputStream();){
                Sheet sheet = wb.createSheet("\u5b66\u751f\u5bfc\u5165\u6a21\u677f");
                Row header = sheet.createRow(0);
                String[] cols = new String[]{"\u5b66\u53f7", "\u59d3\u540d", "\u8d26\u53f7", "\u5bc6\u7801", "\u5206\u7ec4"};
                for (int i = 0; i < cols.length; ++i) {
                    header.createCell(i).setCellValue(cols[i]);
                }
                List<Map<String, Object>> groups = this.teacherMapper.selectGroups();
                Sheet groupSheet = wb.createSheet("\u53ef\u9009\u5206\u7ec4");
                Row groupHeader = groupSheet.createRow(0);
                groupHeader.createCell(0).setCellValue("\u5206\u7ec4\u540d\u79f0");
                int groupRow = 1;
                for (Map<String, Object> group : groups) {
                    String name = String.valueOf(group.getOrDefault("name", "")).trim();
                    if (name.isEmpty()) continue;
                    groupSheet.createRow(groupRow++).createCell(0).setCellValue(name);
                }
                wb.setSheetVisibility(wb.getSheetIndex(groupSheet), SheetVisibility.VERY_HIDDEN);
                Row example = sheet.createRow(1);
                example.createCell(0).setCellValue("20260001");
                example.createCell(1).setCellValue("\u5f20\u4e09");
                example.createCell(2).setCellValue("zhangsan");
                example.createCell(3).setCellValue("123456");
                if (groupRow > 1) {
                    example.createCell(4).setCellValue(groupSheet.getRow(1).getCell(0).getStringCellValue());
                }
                if (groupRow > 1) {
                    DataValidationHelper helper = sheet.getDataValidationHelper();
                    Name groupOptions = wb.createName();
                    groupOptions.setNameName("StudentGroupOptions");
                    groupOptions.setRefersToFormula("'\u53ef\u9009\u5206\u7ec4'!$A$2:$A$" + groupRow);
                    DataValidationConstraint constraint = helper.createFormulaListConstraint("StudentGroupOptions");
                    DataValidation validation = helper.createValidation(constraint, new CellRangeAddressList(1, 1000, 4, 4));
                    validation.setSuppressDropDownArrow(false);
                    validation.setShowErrorBox(true);
                    sheet.addValidationData(validation);
                }
                this.setColumnWidths(sheet, 18, 18, 20, 16, 24);
                sheet.createFreezePane(0, 1);
                wb.write((OutputStream)out);
                byArray = out.toByteArray();
            }
            return byArray;
        }
        catch (IOException e) {
            throw new ResponseStatusException((HttpStatusCode)HttpStatus.INTERNAL_SERVER_ERROR, "\u751f\u6210\u6a21\u677f\u5931\u8d25");
        }
    }

    public int importStudents(MultipartFile file) {
        if (file == null || file.isEmpty()) {
            throw new ResponseStatusException((HttpStatusCode)HttpStatus.BAD_REQUEST, "\u8bf7\u4e0a\u4f20\u6587\u4ef6");
        }
        BCryptPasswordEncoder encoder = new BCryptPasswordEncoder();
        int count = 0;
        try (InputStream is = file.getInputStream();
             Workbook wb = WorkbookFactory.create((InputStream)is);){
            Sheet sheet = wb.getSheetAt(0);
            for (int i = 1; i <= sheet.getLastRowNum(); ++i) {
                Long groupId;
                Row row = sheet.getRow(i);
                if (row == null) continue;
                String studentNo = this.getCellStr(row.getCell(0));
                String realName = this.getCellStr(row.getCell(1));
                String username = this.getCellStr(row.getCell(2));
                String password = this.getCellStr(row.getCell(3));
                String groupName = this.getCellStr(row.getCell(4));
                if (username.isEmpty()) continue;
                Long l = groupId = groupName.isEmpty() ? null : this.findGroupId(groupName);
                if (!groupName.isEmpty() && groupId == null) {
                    log.warn("Skip group assignment for {}: group not found [{}]", (Object)username, (Object)groupName);
                }
                String passwordHash = password.isEmpty() ? "" : encoder.encode((CharSequence)password);
                try {
                    this.teacherMapper.insertStudent(username, passwordHash, realName, studentNo, groupId);
                    ++count;
                    continue;
                }
                catch (Exception e) {
                    log.warn("Skip student {}: {}", (Object)username, (Object)e.getMessage());
                }
            }
        }
        catch (IOException e) {
            throw new ResponseStatusException((HttpStatusCode)HttpStatus.BAD_REQUEST, "\u6587\u4ef6\u89e3\u6790\u5931\u8d25");
        }
        return count;
    }

    /*
     * Enabled aggressive exception aggregation
     */
    public byte[] exportGroupMembers(Long groupId) {
        if (groupId == null || this.teacherMapper.selectGroupById(groupId) == null) {
            throw new ResponseStatusException((HttpStatusCode)HttpStatus.NOT_FOUND, "\u5206\u7ec4\u4e0d\u5b58\u5728");
        }
        List<Map<String, Object>> members = this.teacherMapper.selectGroupMembers(groupId);
        try (XSSFWorkbook wb = new XSSFWorkbook();){
            byte[] object;
            try (ByteArrayOutputStream out = new ByteArrayOutputStream();){
                Sheet sheet = wb.createSheet("\u5206\u7ec4\u6210\u5458");
                Row header = sheet.createRow(0);
                String[] cols = new String[]{"\u5b66\u53f7", "\u59d3\u540d", "\u8d26\u53f7", "\u72b6\u6001"};
                for (int i = 0; i < cols.length; ++i) {
                    header.createCell(i).setCellValue(cols[i]);
                }
                int rowIdx = 1;
                for (Map<String, Object> m : members) {
                    Row row = sheet.createRow(rowIdx++);
                    row.createCell(0).setCellValue((String)m.getOrDefault("studentNo", ""));
                    row.createCell(1).setCellValue((String)m.getOrDefault("realName", ""));
                    row.createCell(2).setCellValue((String)m.getOrDefault("username", ""));
                    row.createCell(3).setCellValue((String)m.getOrDefault("status", ""));
                }
                this.setColumnWidths(sheet, 18, 18, 20, 14);
                sheet.createFreezePane(0, 1);
                wb.write((OutputStream)out);
                object = out.toByteArray();
            }
            return object;
        }
        catch (IOException e) {
            throw new ResponseStatusException((HttpStatusCode)HttpStatus.INTERNAL_SERVER_ERROR, "\u5bfc\u51fa\u5931\u8d25");
        }
    }

    public int importGroupMembers(Long groupId, MultipartFile file) {
        if (groupId == null || this.teacherMapper.selectGroupById(groupId) == null) {
            throw new ResponseStatusException((HttpStatusCode)HttpStatus.NOT_FOUND, "\u5206\u7ec4\u4e0d\u5b58\u5728");
        }
        if (file == null || file.isEmpty()) {
            throw new ResponseStatusException((HttpStatusCode)HttpStatus.BAD_REQUEST, "\u8bf7\u4e0a\u4f20\u6587\u4ef6");
        }
        int count = 0;
        try (InputStream is = file.getInputStream();
             XSSFWorkbook wb = new XSSFWorkbook(is);){
            Sheet sheet = wb.getSheetAt(0);
            block12: for (int i = 1; i <= sheet.getLastRowNum(); ++i) {
                String studentNo;
                Row row = sheet.getRow(i);
                if (row == null || (studentNo = this.getCellStr(row.getCell(0))).isEmpty()) continue;
                List<Map<String, Object>> allStudents = this.teacherMapper.selectStudents();
                for (Map<String, Object> s : allStudents) {
                    if (!studentNo.equals(s.get("studentNo"))) continue;
                    Long userId = ((Number)s.get("id")).longValue();
                    this.teacherMapper.assignUserToGroup(userId, groupId);
                    ++count;
                    continue block12;
                }
            }
        }
        catch (IOException e) {
            throw new ResponseStatusException((HttpStatusCode)HttpStatus.BAD_REQUEST, "\u6587\u4ef6\u89e3\u6790\u5931\u8d25");
        }
        return count;
    }

    private Long findGroupId(String value) {
        String normalized = this.normalizeGroupName(value);
        if (normalized.isEmpty()) {
            return null;
        }
        for (Map<String, Object> group : this.teacherMapper.selectGroups()) {
            String name = String.valueOf(group.getOrDefault("name", ""));
            if (!normalized.equals(this.normalizeGroupName(name))) continue;
            Object id = group.get("id");
            return id instanceof Number ? Long.valueOf(((Number)id).longValue()) : null;
        }
        return null;
    }

    private String normalizeGroupName(String value) {
        return value == null ? "" : value.replaceAll("[\\s\\u00a0\\u3000]+", "").trim().toLowerCase(Locale.ROOT);
    }

    private void setColumnWidths(Sheet sheet, int ... widths) {
        for (int i = 0; i < widths.length; ++i) {
            sheet.setColumnWidth(i, Math.min(widths[i], 255) * 256);
        }
    }

    private String getCellStr(Cell cell) {
        if (cell == null) {
            return "";
        }
        return new DataFormatter().formatCellValue(cell).trim();
    }

    private StudentResponse toStudent(Map<String, Object> row) {
        return new StudentResponse(((Number)row.get("id")).longValue(), (String)row.get("username"), (String)row.get("studentNo"), (String)row.get("realName"), row.get("groupName") == null || String.valueOf(row.get("groupName")).isBlank() ? "defaults" : String.valueOf(row.get("groupName")), (String)row.get("status"));
    }

    private ClassGroupResponse toGroup(Map<String, Object> row) {
        Object count = row.get("studentCount");
        return new ClassGroupResponse(((Number)row.get("id")).longValue(), (String)row.get("name"), (String)row.get("teacherName"), count == null ? 0 : ((Number)count).intValue(), (String)row.get("description"));
    }
}

