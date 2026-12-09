/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  jakarta.annotation.PostConstruct
 *  org.slf4j.Logger
 *  org.slf4j.LoggerFactory
 *  org.springframework.beans.factory.annotation.Qualifier
 *  org.springframework.beans.factory.annotation.Value
 *  org.springframework.jdbc.core.JdbcTemplate
 *  org.springframework.stereotype.Component
 */
package com.studentoj.sandbox.config;

import jakarta.annotation.PostConstruct;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.beans.factory.annotation.Qualifier;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Component;

@Component
public class SandboxAccountInitializer {
    private static final Logger log = LoggerFactory.getLogger(SandboxAccountInitializer.class);
    private static final String ACCOUNT_HOST = "%";
    private static final String RUN_DATABASE_PATTERN = "oj\\_run\\_%";
    private final JdbcTemplate jdbc;
    private final String username;
    private final String database;
    private final String password;

    public SandboxAccountInitializer(@Qualifier(value="jdbcTemplate") JdbcTemplate jdbc, @Value(value="${studentoj.sandbox.datasource.username:sandbox}") String username, @Value(value="${SANDBOX_MYSQL_DATABASE:student_oj_sandbox}") String database, @Value(value="${SANDBOX_MYSQL_PASSWORD:sandbox123}") String password) {
        this.jdbc = jdbc;
        this.username = username;
        this.database = database;
        this.password = password;
    }

    @PostConstruct
    public void initialize() {
        if (this.username == null || this.username.isBlank() || this.database == null || this.database.isBlank() || this.password == null || this.password.isEmpty()) {
            throw new IllegalStateException("Sandbox MySQL account configuration is incomplete.");
        }
        String account = SandboxAccountInitializer.quoteAccount(this.username, ACCOUNT_HOST);
        try {
            this.jdbc.execute("CREATE USER IF NOT EXISTS " + account + " IDENTIFIED BY " + SandboxAccountInitializer.quoteString(this.password));
            this.jdbc.execute("ALTER USER " + account + " IDENTIFIED BY " + SandboxAccountInitializer.quoteString(this.password));
            this.jdbc.execute("GRANT ALL PRIVILEGES ON " + SandboxAccountInitializer.quoteIdentifier(this.database) + ".* TO " + account);
            this.jdbc.execute("GRANT ALL PRIVILEGES ON `oj\\_run\\_%`.* TO " + account);
        }
        catch (RuntimeException exception) {
            log.error("Failed to synchronize the sandbox MySQL account; verify the main database account has user-management privileges.");
            throw new IllegalStateException("Could not initialize the sandbox database account.");
        }
    }

    private static String quoteAccount(String user, String host) {
        return SandboxAccountInitializer.quoteString(user) + "@" + SandboxAccountInitializer.quoteString(host);
    }

    private static String quoteIdentifier(String identifier) {
        return "`" + identifier.replace("`", "``") + "`";
    }

    private static String quoteString(String value) {
        return "'" + value.replace("\\", "\\\\").replace("'", "''") + "'";
    }
}

