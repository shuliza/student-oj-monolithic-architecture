package com.studentoj.sandbox.config;

import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.verify;

import org.junit.jupiter.api.Test;
import org.springframework.jdbc.core.JdbcTemplate;

class SandboxAccountInitializerTests {
    @Test
    void synchronizesPersistedAccountPasswordAndSandboxGrants() {
        JdbcTemplate jdbc = mock(JdbcTemplate.class);
        SandboxAccountInitializer initializer = new SandboxAccountInitializer(
                jdbc, "sandbox", "student_oj_sandbox", "p'ass\\word");

        initializer.initialize();

        verify(jdbc).execute("CREATE USER IF NOT EXISTS 'sandbox'@'%' IDENTIFIED BY 'p''ass\\\\word'");
        verify(jdbc).execute("ALTER USER 'sandbox'@'%' IDENTIFIED BY 'p''ass\\\\word'");
        verify(jdbc).execute("GRANT ALL PRIVILEGES ON `student_oj_sandbox`.* TO 'sandbox'@'%'");
        verify(jdbc).execute("GRANT ALL PRIVILEGES ON `oj\\_run\\_%`.* TO 'sandbox'@'%'");
    }

    @Test
    void rejectsIncompleteConfigurationBeforeRunningSql() {
        JdbcTemplate jdbc = mock(JdbcTemplate.class);
        SandboxAccountInitializer initializer = new SandboxAccountInitializer(
                jdbc, "sandbox", "student_oj_sandbox", "");

        assertThrows(IllegalStateException.class, initializer::initialize);
    }
}
