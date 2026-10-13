package com.studentoj.sandbox.config;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.beans.factory.annotation.Qualifier;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Component;

/** Keeps the persisted sandbox account aligned with the credentials used by the application. */
@Component
public class SandboxAccountInitializer {
    private static final Logger log = LoggerFactory.getLogger(SandboxAccountInitializer.class);
    private static final String ACCOUNT_HOST = "%";
    private static final String RUN_DATABASE_PATTERN = "oj\\_run\\_%";

    private final JdbcTemplate jdbc;
    private final String username;
    private final String database;
    private final String password;

    public SandboxAccountInitializer(
            @Qualifier("jdbcTemplate") JdbcTemplate jdbc,
            @Value("${studentoj.sandbox.datasource.username:sandbox}") String username,
            @Value("${SANDBOX_MYSQL_DATABASE:student_oj_sandbox}") String database,
            @Value("${SANDBOX_MYSQL_PASSWORD:sandbox123}") String password) {
        this.jdbc = jdbc;
        this.username = username;
        this.database = database;
        this.password = password;
    }

    @jakarta.annotation.PostConstruct
    public void initialize() {
        if (username == null || username.isBlank() || database == null || database.isBlank()
                || password == null || password.isEmpty()) {
            throw new IllegalStateException("Sandbox MySQL account configuration is incomplete.");
        }

        String account = quoteAccount(username, ACCOUNT_HOST);
        try {
            jdbc.execute("CREATE USER IF NOT EXISTS " + account + " IDENTIFIED BY " + quoteString(password));
            // MySQL init scripts run only for a new data volume; reset the account on each app start
            // so a persisted account cannot drift from the application's current environment.
            jdbc.execute("ALTER USER " + account + " IDENTIFIED BY " + quoteString(password));
            jdbc.execute("GRANT ALL PRIVILEGES ON " + quoteIdentifier(database) + ".* TO " + account);
            jdbc.execute("GRANT ALL PRIVILEGES ON `" + RUN_DATABASE_PATTERN + "`.* TO " + account);
        } catch (RuntimeException exception) {
            log.error("Failed to synchronize the sandbox MySQL account; verify the main database account has user-management privileges.");
            throw new IllegalStateException("Could not initialize the sandbox database account.");
        }
    }

    private static String quoteAccount(String user, String host) {
        return quoteString(user) + "@" + quoteString(host);
    }

    private static String quoteIdentifier(String identifier) {
        return "`" + identifier.replace("`", "``") + "`";
    }

    private static String quoteString(String value) {
        return "'" + value.replace("\\", "\\\\").replace("'", "''") + "'";
    }
}
