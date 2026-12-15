package com.studentoj.sandbox.service;

import com.studentoj.sandbox.dto.SandboxExecuteRequest;
import com.studentoj.sandbox.dto.SandboxExecuteResponse;
import java.math.BigDecimal;
import java.sql.Connection;
import java.sql.ResultSet;
import java.sql.ResultSetMetaData;
import java.sql.SQLException;
import java.sql.SQLTimeoutException;
import java.sql.Statement;
import java.util.LinkedHashSet;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Objects;
import java.util.UUID;
import java.util.concurrent.Semaphore;
import java.util.concurrent.TimeUnit;
import java.util.regex.Pattern;
import javax.sql.DataSource;
import jakarta.annotation.PostConstruct;
import net.sf.jsqlparser.parser.CCJSqlParserUtil;
import net.sf.jsqlparser.statement.select.Select;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Service;

@Service
public class SandboxService {

    private static final Logger log = LoggerFactory.getLogger(SandboxService.class);

    private static final Pattern DANGEROUS_SELECT = Pattern.compile(
            "\\b(load_file|sleep|benchmark)\\s*\\(|\\binto\\s+(out|dump)file\\b",
            Pattern.CASE_INSENSITIVE);

    private final DataSource dataSource;

    @Value("${studentoj.sandbox.query-timeout-seconds:3}")
    private int queryTimeoutSeconds;

    @Value("${studentoj.sandbox.max-rows:5000}")
    private int maxRows;

    @Value("${studentoj.sandbox.max-concurrent-executions:16}")
    private int maxConcurrentExecutions;

    @Value("${studentoj.sandbox.acquire-timeout-ms:1500}")
    private long acquireTimeoutMs;

    public SandboxService(@org.springframework.beans.factory.annotation.Qualifier("sandboxDataSource") DataSource dataSource) {
        this.dataSource = dataSource;
    }

    private Semaphore executionSlots;

    @PostConstruct
    void initConcurrencyLimiter() {
        executionSlots = new Semaphore(Math.max(1, maxConcurrentExecutions));
    }

    public SandboxExecuteResponse execute(SandboxExecuteRequest request) {
        boolean acquired = false;
        try {
            acquired = executionSlots.tryAcquire(Math.max(0, acquireTimeoutMs), TimeUnit.MILLISECONDS);
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
            return response("RUNTIME_ERROR", 0, "Sandbox execution interrupted.", false, null);
        }
        if (!acquired) {
            return response("SYSTEM_BUSY", 0, "Sandbox is busy. Please retry later.", false, null);
        }
        try {
            return executeInternal(request);
        } finally {
            executionSlots.release();
        }
    }

    private SandboxExecuteResponse executeInternal(SandboxExecuteRequest request) {
        if (request == null || isBlank(request.studentSql())) {
            return response("RUNTIME_ERROR", 0, "Student SQL must not be empty.", false, null);
        }
        if (isBlank(request.answerSql())) {
            return response("RUNTIME_ERROR", 0, "Reference answer SQL is missing.", false, null);
        }

        String studentSql = trimTrailingSemicolon(stripComments(request.studentSql()));
        if (isBlank(studentSql)) {
            return response("RUNTIME_ERROR", 0, "Student SQL must not be empty.", false, null);
        }
        String validationError = validateStudentSql(studentSql);

        String databaseName = "oj_run_" + UUID.randomUUID().toString().replace("-", "");
        long started = System.currentTimeMillis();
        try (Connection admin = dataSource.getConnection()) {
            createDatabase(admin, databaseName);
            try (Connection runConnection = dataSource.getConnection()) {
                runConnection.setCatalog(databaseName);
                configureRunSession(runConnection);
                runConnection.setAutoCommit(false);
                try {
                    executeSqlScript(runConnection, request.initSql());
                    createTableCaseAliases(runConnection);
                } catch (SQLException e) {
                    // Dataset setup is trusted teacher configuration, not student SQL.
                    // Keep this distinct so every testcase can be evaluated and the
                    // submission is not misreported as a student runtime failure.
                    log.warn("Sandbox testcase initialization failed: {}", e.getMessage());
                    return response("TESTCASE_CONFIGURATION_ERROR", elapsed(started),
                            "测试集初始化失败，请联系教师。", false, null);
                }

                // Execute the trusted reference first so even syntax errors and
                // timeouts in a student's query can show the expected output.
                QueryResult expectedResult;
                try {
                    expectedResult = runQuery(runConnection, request.answerSql());
                } catch (SQLException e) {
                    log.warn("Sandbox reference query failed: {}", e.getMessage());
                    return response("TESTCASE_CONFIGURATION_ERROR", elapsed(started),
                            "测试集参考答案执行失败，请联系教师。", false, null);
                }
                if (expectedResult.truncated()) {
                    return response("TESTCASE_CONFIGURATION_ERROR", elapsed(started),
                            "测试集参考结果超过限制，请联系教师。", false, null, expectedResult);
                }
                if (validationError != null) {
                    return response("RUNTIME_ERROR", elapsed(started), validationError, false, null, expectedResult);
                }

                QueryResult studentResult;
                try {
                    studentResult = runQuery(runConnection, studentSql);
                } catch (SQLException e) {
                    String status = isTimeoutException(e) || e instanceof SQLTimeoutException
                            ? "TIME_LIMIT_EXCEEDED" : "RUNTIME_ERROR";
                    return response(status, elapsed(started),
                            "TIME_LIMIT_EXCEEDED".equals(status) ? "Query timed out."
                                    : "SQL execution failed: " + e.getMessage(), false, null, expectedResult);
                }
                int runtime = Math.toIntExact(Math.min(Integer.MAX_VALUE, System.currentTimeMillis() - started));

                if (studentResult.truncated() || expectedResult.truncated()) {
                    return response("RESULT_LIMIT_EXCEEDED", runtime,
                            "Result exceeds the maximum of " + maxRows + " rows.", false, studentResult, expectedResult);
                }

                boolean orderSensitive = hasOrderBy(request.answerSql());
                boolean match = compare(studentResult, expectedResult, orderSensitive);
                if (match) {
                    return response("ACCEPTED", runtime, "Accepted.", true, studentResult, expectedResult);
                }
                String message = describeMismatch(studentResult, expectedResult);
                return response("WRONG_ANSWER", runtime, message, false, studentResult, expectedResult);
            } finally {
                dropDatabaseQuietly(admin, databaseName);
            }
        } catch (SQLTimeoutException e) {
            log.warn("Sandbox query timeout: {}", e.getMessage());
            return response("TIME_LIMIT_EXCEEDED", queryTimeoutSeconds * 1000, "Query timed out.", false, null);
        } catch (SQLException e) {
            log.warn("Sandbox SQL error: {}", e.getMessage());
            if (isTimeoutException(e)) {
                return response("TIME_LIMIT_EXCEEDED", queryTimeoutSeconds * 1000, "Query timed out.", false, null);
            }
            return response("RUNTIME_ERROR", 0, "SQL execution failed: " + e.getMessage(), false, null);
        } catch (Exception e) {
            log.error("Sandbox unexpected error", e);
            return response("RUNTIME_ERROR", 0, "Sandbox execution failed: " + e.getMessage(), false, null);
        }
    }

    private String validateStudentSql(String sql) {
        try {
            var statements = CCJSqlParserUtil.parseStatements(collapseWhitespaceForParse(sql)).getStatements();
            if (statements.size() != 1) {
                return "Only one SQL statement is allowed.";
            }
            if (!(statements.get(0) instanceof Select)) {
                return "Only SELECT/WITH queries are allowed.";
            }
            return DANGEROUS_SELECT.matcher(stripSqlLiteralsAndComments(sql)).find()
                    ? "Dangerous SQL function or output clause detected."
                    : null;
        } catch (Exception e) {
            return "SQL parse failed: " + e.getMessage();
        }
    }

    /**
     * JSqlParser 4.9 会把连续三个换行（"\n\n\n"）当成语句分隔符，导致 WITH 中间出现多个空行时
     * 解析失败、普通 SELECT 被误判成"只允许一条语句"。解析前把引号外的连续空白折叠成单个空格，
     * 语义不变，只用于解析校验；真正执行仍然使用学生原始 SQL。
     */
    private String collapseWhitespaceForParse(String sql) {
        if (isBlank(sql)) {
            return "";
        }
        StringBuilder out = new StringBuilder(sql.length());
        boolean single = false;
        boolean doubleQuoted = false;
        boolean backtick = false;
        boolean pendingSpace = false;
        for (int i = 0; i < sql.length(); i++) {
            char ch = sql.charAt(i);
            char next = i + 1 < sql.length() ? sql.charAt(i + 1) : '\0';
            if (single) {
                out.append(ch);
                if (ch == '\\' && next != '\0') {
                    out.append(next);
                    i++;
                } else if (ch == '\'') {
                    if (next == '\'') {
                        out.append(next);
                        i++;
                    } else {
                        single = false;
                    }
                }
                continue;
            }
            if (doubleQuoted || backtick) {
                char quote = doubleQuoted ? '"' : '`';
                out.append(ch);
                if (ch == quote) {
                    if (next == quote) {
                        out.append(next);
                        i++;
                    } else {
                        doubleQuoted = false;
                        backtick = false;
                    }
                }
                continue;
            }
            if (ch == '\'' || ch == '"' || ch == '`') {
                if (pendingSpace && out.length() > 0) {
                    out.append(' ');
                }
                pendingSpace = false;
                if (ch == '\'') {
                    single = true;
                } else if (ch == '"') {
                    doubleQuoted = true;
                } else {
                    backtick = true;
                }
                out.append(ch);
                continue;
            }
            if (Character.isWhitespace(ch)) {
                pendingSpace = true;
                continue;
            }
            if (pendingSpace && out.length() > 0) {
                out.append(' ');
            }
            pendingSpace = false;
            out.append(ch);
        }
        return out.toString();
    }

    private void configureRunSession(Connection conn) throws SQLException {
        try (Statement statement = conn.createStatement()) {
            statement.execute("SET SESSION sql_mode = "
                    + "REPLACE(REPLACE(REPLACE(@@SESSION.sql_mode, 'ONLY_FULL_GROUP_BY,', ''), "
                    + "',ONLY_FULL_GROUP_BY', ''), 'ONLY_FULL_GROUP_BY', '')");
        }
    }

    private void createDatabase(Connection conn, String databaseName) throws SQLException {
        try (Statement statement = conn.createStatement()) {
            statement.execute("CREATE DATABASE `" + databaseName + "` DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci");
        }
    }

    private void dropDatabaseQuietly(Connection conn, String databaseName) {
        try (Statement statement = conn.createStatement()) {
            statement.execute("DROP DATABASE IF EXISTS `" + databaseName + "`");
        } catch (Exception e) {
            log.warn("Failed to drop sandbox database {}: {}", databaseName, e.getMessage());
        }
    }

    private void executeSqlScript(Connection conn, String sqlScript) throws SQLException {
        if (isBlank(sqlScript)) {
            return;
        }
        try (Statement statement = conn.createStatement()) {
            statement.setQueryTimeout(queryTimeoutSeconds);
            for (String piece : splitStatements(sqlScript)) {
                String sql = piece.trim();
                if (!sql.isEmpty()) {
                    statement.execute(sql);
                }
            }
        }
    }

    private void createTableCaseAliases(Connection conn) throws SQLException {
        List<String> tableNames = new ArrayList<>();
        try (ResultSet rs = conn.getMetaData().getTables(conn.getCatalog(), null, "%", new String[]{"TABLE"})) {
            while (rs.next()) {
                tableNames.add(rs.getString("TABLE_NAME"));
            }
        }

        try (Statement statement = conn.createStatement()) {
            statement.setQueryTimeout(queryTimeoutSeconds);
            for (String tableName : tableNames) {
                for (String alias : caseAliases(tableName)) {
                    if (!alias.equals(tableName)) {
                        try {
                            statement.execute("CREATE VIEW " + quoteIdentifier(alias)
                                    + " AS SELECT * FROM " + quoteIdentifier(tableName));
                        } catch (SQLException e) {
                            // Ignore aliases that already exist or cannot be created; the original table remains usable.
                            log.debug("Skipped table alias {} for {}: {}", alias, tableName, e.getMessage());
                        }
                    }
                }
            }
        }
    }

    private LinkedHashSet<String> caseAliases(String tableName) {
        LinkedHashSet<String> aliases = new LinkedHashSet<>();
        if (isBlank(tableName)) {
            return aliases;
        }
        aliases.add(tableName);
        aliases.add(tableName.toLowerCase());
        aliases.add(tableName.toUpperCase());
        aliases.add(Character.toUpperCase(tableName.charAt(0)) + tableName.substring(1));
        aliases.add(Character.toLowerCase(tableName.charAt(0)) + tableName.substring(1));
        return aliases;
    }

    private String quoteIdentifier(String identifier) {
        return "`" + identifier.replace("`", "``") + "`";
    }

    private QueryResult runQuery(Connection conn, String sql) throws SQLException {
        try (Statement statement = conn.createStatement()) {
            statement.setQueryTimeout(queryTimeoutSeconds);
            statement.setMaxRows(maxRows == Integer.MAX_VALUE ? maxRows : maxRows + 1);
            try (ResultSet rs = statement.executeQuery(trimTrailingSemicolon(sql))) {
                ResultSetMetaData meta = rs.getMetaData();
                int count = meta.getColumnCount();
                List<String> columns = new ArrayList<>(count);
                Map<String, Object> labels = new LinkedHashMap<>();
                for (int i = 1; i <= count; i++) {
                    String label = meta.getColumnLabel(i);
                    label = label == null || label.isBlank() ? meta.getColumnName(i) : label;
                    String key = uniqueColumnName(label, i, labels);
                    labels.put(key, null);
                    columns.add(key);
                }

                List<Map<String, Object>> rows = new ArrayList<>();
                List<List<Object>> valueRows = new ArrayList<>();
                while (rs.next()) {
                    Map<String, Object> row = new LinkedHashMap<>();
                    List<Object> values = new ArrayList<>(count);
                    for (int i = 1; i <= count; i++) {
                        Object value = normalizeValue(rs.getObject(i));
                        values.add(value);
                        row.put(uniqueColumnName(columns.get(i - 1), i, row), value);
                    }
                    rows.add(row);
                    valueRows.add(values);
                }
                boolean truncated = rows.size() > maxRows;
                if (truncated) {
                    rows = new ArrayList<>(rows.subList(0, maxRows));
                    valueRows = new ArrayList<>(valueRows.subList(0, maxRows));
                }
                return new QueryResult(columns, rows, valueRows, truncated);
            }
        }
    }

    private String uniqueColumnName(String label, int position, Map<String, Object> row) {
        if (!row.containsKey(label)) {
            return label;
        }
        String candidate = label + " (" + position + ")";
        while (row.containsKey(candidate)) {
            candidate += "_";
        }
        return candidate;
    }

    /**
     * 判题以「测试用例结果集是否一致」为准，不要求与参考答案的列别名完全相同：
     * 仅比较列数与单元格取值。当参考答案带 ORDER BY 时行序敏感（按序逐行比较），
     * 否则按多重集合（行内容计数）比较，允许学生 SQL 返回不同的行序。
     */
    private boolean compare(QueryResult actual, QueryResult expected, boolean orderSensitive) {
        if (actual.truncated() || expected.truncated()) {
            return false;
        }
        if (actual.columns().size() != expected.columns().size()) {
            return false;
        }
        if (actual.rows().size() != expected.rows().size()) {
            return false;
        }
        List<List<Object>> actualRows = actual.valueRows();
        List<List<Object>> expectedRows = expected.valueRows();
        if (orderSensitive) {
            return actualRows.equals(expectedRows);
        }
        return asMultiset(actualRows).equals(asMultiset(expectedRows));
    }

    private Map<List<Object>, Integer> asMultiset(List<List<Object>> rows) {
        Map<List<Object>, Integer> counts = new HashMap<>();
        for (List<Object> row : rows) {
            counts.merge(row, 1, Integer::sum);
        }
        return counts;
    }

    private boolean hasOrderBy(String sql) {
        if (isBlank(sql)) {
            return false;
        }
        try {
            net.sf.jsqlparser.statement.Statement statement = CCJSqlParserUtil.parse(
                    collapseWhitespaceForParse(stripComments(trimTrailingSemicolon(sql))));
            return statement instanceof Select select
                    && select.getOrderByElements() != null
                    && !select.getOrderByElements().isEmpty();
        } catch (Exception e) {
            return false;
        }
    }

    /**
     * 去掉学生 SQL 中的注释后再交给解析与执行。
     * MySQL 只把 "--" 后紧跟空白的内容当作注释，学生写 "--注释"、"---注释" 时会直接语法报错，
     * JSqlParser 也不认识 "#" 注释；这些写法语义上都是注释，判题不应因此失败。
     */
    private String stripComments(String sql) {
        if (isBlank(sql)) {
            return "";
        }
        StringBuilder out = new StringBuilder(sql.length());
        boolean single = false;
        boolean doubleQuoted = false;
        boolean backtick = false;
        for (int i = 0; i < sql.length(); i++) {
            char ch = sql.charAt(i);
            char next = i + 1 < sql.length() ? sql.charAt(i + 1) : '\0';
            if (single) {
                out.append(ch);
                if (ch == '\\' && next != '\0') {
                    out.append(next);
                    i++;
                } else if (ch == '\'') {
                    if (next == '\'') {
                        out.append(next);
                        i++;
                    } else {
                        single = false;
                    }
                }
                continue;
            }
            if (doubleQuoted || backtick) {
                char quote = doubleQuoted ? '"' : '`';
                out.append(ch);
                if (ch == quote) {
                    if (next == quote) {
                        out.append(next);
                        i++;
                    } else {
                        doubleQuoted = false;
                        backtick = false;
                    }
                }
                continue;
            }
            if (ch == '\'') {
                single = true;
                out.append(ch);
                continue;
            }
            if (ch == '"') {
                doubleQuoted = true;
                out.append(ch);
                continue;
            }
            if (ch == '`') {
                backtick = true;
                out.append(ch);
                continue;
            }
            if ((ch == '-' && next == '-' && isLineCommentStart(sql, i)) || ch == '#') {
                while (i < sql.length() && sql.charAt(i) != '\n' && sql.charAt(i) != '\r') {
                    i++;
                }
                out.append(' ');
                continue;
            }
            if (ch == '/' && next == '*') {
                int close = sql.indexOf("*/", i + 2);
                i = close == -1 ? sql.length() : close + 1;
                out.append(' ');
                continue;
            }
            out.append(ch);
        }
        return out.toString();
    }

    /**
     * "--" 是否开启行注释：MySQL 要求其后紧跟空白，这里对前面是空白或行首的情况放宽，
     * 保证 "--注释"、"AS( --注释" 这类写法被当作注释，同时不破坏 a--b 这类算术表达式。
     */
    private boolean isLineCommentStart(String sql, int index) {
        char after = index + 2 < sql.length() ? sql.charAt(index + 2) : '\0';
        if (after == '\0' || Character.isWhitespace(after)) {
            return true;
        }
        return index == 0 || Character.isWhitespace(sql.charAt(index - 1));
    }

    private String stripSqlLiteralsAndComments(String sql) {
        StringBuilder normalized = new StringBuilder(sql.length());
        boolean single = false;
        boolean doubleQuoted = false;
        boolean backtick = false;
        boolean lineComment = false;
        boolean blockComment = false;
        for (int i = 0; i < sql.length(); i++) {
            char ch = sql.charAt(i);
            char next = i + 1 < sql.length() ? sql.charAt(i + 1) : '\0';
            if (lineComment) {
                if (ch == '\n' || ch == '\r') {
                    lineComment = false;
                    normalized.append(' ');
                }
                continue;
            }
            if (blockComment) {
                if (ch == '*' && next == '/') {
                    blockComment = false;
                    i++;
                }
                continue;
            }
            if (!single && !doubleQuoted && !backtick && ch == '-' && next == '-') {
                lineComment = true;
                i++;
                continue;
            }
            if (!single && !doubleQuoted && !backtick && ch == '#') {
                lineComment = true;
                continue;
            }
            if (!single && !doubleQuoted && !backtick && ch == '/' && next == '*') {
                blockComment = true;
                i++;
                continue;
            }
            if (!doubleQuoted && !backtick && ch == '\'') {
                if (single && next == '\'') {
                    i++;
                } else {
                    single = !single;
                }
                normalized.append(' ');
                continue;
            }
            if (!single && !backtick && ch == '"') {
                doubleQuoted = !doubleQuoted;
                normalized.append(' ');
                continue;
            }
            if (!single && !doubleQuoted && ch == '`') {
                backtick = !backtick;
                normalized.append(' ');
                continue;
            }
            normalized.append(single || doubleQuoted || backtick ? ' ' : ch);
        }
        return normalized.toString();
    }

    private String describeMismatch(QueryResult actual, QueryResult expected) {
        if (actual.columns().size() != expected.columns().size()) {
            return "Wrong answer. Your result has " + actual.columns().size()
                    + " column(s), expected " + expected.columns().size() + " column(s).";
        }
        return "Wrong answer. Your result has " + actual.rows().size()
                + " row(s), expected " + expected.rows().size() + " row(s).";
    }

    private Object normalizeValue(Object value) {
        if (value instanceof BigDecimal decimal) {
            return decimal.stripTrailingZeros().toPlainString();
        }
        if (value instanceof Number number) {
            return new BigDecimal(number.toString()).stripTrailingZeros().toPlainString();
        }
        return value;
    }

    private List<String> splitStatements(String sqlScript) {
        List<String> statements = new ArrayList<>();
        StringBuilder current = new StringBuilder();
        boolean singleQuoted = false;
        boolean doubleQuoted = false;
        for (int i = 0; i < sqlScript.length(); i++) {
            char ch = sqlScript.charAt(i);
            if (ch == '\'' && !doubleQuoted) {
                singleQuoted = !singleQuoted;
            } else if (ch == '"' && !singleQuoted) {
                doubleQuoted = !doubleQuoted;
            }
            if (ch == ';' && !singleQuoted && !doubleQuoted) {
                statements.add(current.toString());
                current.setLength(0);
            } else {
                current.append(ch);
            }
        }
        if (!current.isEmpty()) {
            statements.add(current.toString());
        }
        return statements;
    }

    private SandboxExecuteResponse response(String status, int runtimeMs, String message, boolean match, QueryResult result) {
        return response(status, runtimeMs, message, match, result, null);
    }

    private SandboxExecuteResponse response(String status, int runtimeMs, String message, boolean match,
                                            QueryResult result, QueryResult expected) {
        List<String> columns = result == null ? List.of() : result.columns();
        List<Map<String, Object>> rows = result == null ? List.of() : result.rows();
        return new SandboxExecuteResponse(status, runtimeMs, message, match, columns, rows,
                expected == null ? List.of() : expected.columns(), expected == null ? List.of() : expected.rows());
    }

    private int elapsed(long started) {
        return (int) Math.min(Integer.MAX_VALUE, System.currentTimeMillis() - started);
    }

    private String trimTrailingSemicolon(String sql) {
        String trimmed = Objects.toString(sql, "").trim();
        while (trimmed.endsWith(";")) {
            trimmed = trimmed.substring(0, trimmed.length() - 1).trim();
        }
        return trimmed;
    }

    private boolean isBlank(String value) {
        return value == null || value.trim().isEmpty();
    }

    private boolean isTimeoutException(SQLException exception) {
        String message = exception.getMessage();
        String state = exception.getSQLState();
        return (message != null && message.toLowerCase(java.util.Locale.ROOT).contains("timeout"))
                || "57014".equals(state)
                || "HYT00".equalsIgnoreCase(state)
                || "HYT01".equalsIgnoreCase(state);
    }

    private record QueryResult(List<String> columns, List<Map<String, Object>> rows,
                               List<List<Object>> valueRows, boolean truncated) {
    }
}
