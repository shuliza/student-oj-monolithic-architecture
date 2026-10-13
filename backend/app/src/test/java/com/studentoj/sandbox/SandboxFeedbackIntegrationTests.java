package com.studentoj.sandbox;

import static org.junit.jupiter.api.Assertions.*;

import com.studentoj.sandbox.dto.SandboxExecuteRequest;
import com.studentoj.sandbox.service.SandboxService;
import java.lang.reflect.Field;
import java.lang.reflect.Method;
import java.util.List;
import java.util.Map;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.condition.EnabledIfEnvironmentVariable;
import org.springframework.jdbc.datasource.DriverManagerDataSource;

/** Sandbox creates only its own oj_run_UUID schemas and drops them afterwards. */
@EnabledIfEnvironmentVariable(named = "SANDBOX_TEST_JDBC_URL", matches = ".+")
class SandboxFeedbackIntegrationTests {
    private SandboxService service;
    private static final String INIT = "CREATE TABLE t(id INT PRIMARY KEY, value INT NULL);"
            + "INSERT INTO t VALUES(1,10),(2,NULL),(3,10);";
    private static final String ANSWER = "SELECT id,value FROM t ORDER BY id";

    @BeforeEach
    void setup() throws Exception {
        DriverManagerDataSource datasource = new DriverManagerDataSource(
                System.getenv("SANDBOX_TEST_JDBC_URL"), System.getenv("SANDBOX_TEST_DB_USER"),
                System.getenv("SANDBOX_TEST_DB_PASSWORD"));
        service = new SandboxService(datasource);
        field("queryTimeoutSeconds", 2);
        field("maxRows", 5000);
        field("maxConcurrentExecutions", 2);
        field("acquireTimeoutMs", 500L);
        Method initialize = SandboxService.class.getDeclaredMethod("initConcurrencyLimiter");
        initialize.setAccessible(true);
        initialize.invoke(service);
    }

    @Test
    void wrongAnswerReturnsActualAndExpectedIncludingNull() {
        var result = service.execute(new SandboxExecuteRequest(INIT, ANSWER,
                "SELECT id,COALESCE(value,0) AS value FROM t ORDER BY id"));
        assertEquals("WRONG_ANSWER", result.status());
        assertEquals(List.of("id", "value"), result.expectedColumns());
        assertEquals(3, result.expectedRows().size());
        assertNull(result.expectedRows().get(1).get("value"));
        assertEquals("0", result.rows().get(1).get("value"));
    }

    @Test
    void studentExecutionErrorStillHasExpectedOutput() {
        var result = service.execute(new SandboxExecuteRequest(INIT, ANSWER, "SELECT missing FROM t"));
        assertEquals("RUNTIME_ERROR", result.status());
        assertTrue(result.rows().isEmpty());
        assertEquals(3, result.expectedRows().size());
        assertTrue(result.message().contains("missing"));
    }

    @Test
    void invalidStudentStatementIsNeverExecutedButExpectedRemainsAvailable() {
        var result = service.execute(new SandboxExecuteRequest(INIT, ANSWER, "DELETE FROM t"));
        assertEquals("RUNTIME_ERROR", result.status());
        assertEquals(3, result.expectedRows().size());
        assertTrue(result.message().contains("Only SELECT"));
    }

    @Test
    void invalidReferenceIsConfigurationErrorRatherThanStudentWrongAnswer() {
        var result = service.execute(new SandboxExecuteRequest(INIT, "SELECT missing FROM t", ANSWER));
        assertEquals("TESTCASE_CONFIGURATION_ERROR", result.status());
        assertTrue(result.rows().isEmpty());
    }

    @Test
    void invalidInitializationIsConfigurationErrorRatherThanStudentRuntimeFailure() {
        var result = service.execute(new SandboxExecuteRequest(
                "CREATE TABLE missing_close (id INT", ANSWER, "SELECT id,value FROM t"));
        assertEquals("TESTCASE_CONFIGURATION_ERROR", result.status());
        assertTrue(result.rows().isEmpty());
        assertTrue(result.expectedRows().isEmpty());
    }

    @Test
    void emptyExpectedResultKeepsColumnsAndIsDistinctFromSqlError() {
        var result = service.execute(new SandboxExecuteRequest(INIT, ANSWER + " LIMIT 0", ANSWER + " LIMIT 0"));
        assertEquals("ACCEPTED", result.status());
        assertEquals(List.of("id", "value"), result.expectedColumns());
        assertTrue(result.expectedRows().isEmpty());
    }

    @Test
    void duplicateColumnLabelsHaveUniqueKeysForDisplayAndPersistedComparison() {
        var result = service.execute(new SandboxExecuteRequest(INIT, "SELECT 1 AS x,2 AS x",
                "SELECT 1 AS x,9 AS x"));
        assertEquals("WRONG_ANSWER", result.status());
        assertEquals(List.of("x", "x (2)"), result.columns());
        assertEquals(List.of(Map.of("x", "1", "x (2)", "2")), result.expectedRows());
    }

    private void field(String name, Object value) throws Exception {
        Field field = SandboxService.class.getDeclaredField(name);
        field.setAccessible(true);
        field.set(service, value);
    }
}
