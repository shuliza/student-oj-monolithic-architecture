/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  org.jsoup.Jsoup
 *  org.jsoup.nodes.Document
 *  org.jsoup.nodes.Element
 *  org.jsoup.select.Elements
 *  org.springframework.stereotype.Component
 *  org.springframework.util.StringUtils
 */
package com.studentoj.leetcodecrawler.parser;

import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.regex.Matcher;
import java.util.regex.Pattern;
import org.jsoup.Jsoup;
import org.jsoup.nodes.Document;
import org.jsoup.nodes.Element;
import org.jsoup.select.Elements;
import org.springframework.stereotype.Component;
import org.springframework.util.StringUtils;

@Component
public class SchemaParser {
    private static final Pattern TABLE_NAME_PATTERN = Pattern.compile("(?i)(?:Table:\\s*)[`']?([A-Za-z][A-Za-z0-9_]*)[`']?");
    private static final Pattern INPUT_TABLE_PATTERN = Pattern.compile("(?m)^([A-Za-z][A-Za-z0-9_]*)\\s*=\\s*$");

    public SchemaParseResult parse(String html, String mysqlSchemas, String example) {
        if (StringUtils.hasText((String)mysqlSchemas)) {
            return new SchemaParseResult(mysqlSchemas.trim(), this.extractInsertSql(mysqlSchemas), mysqlSchemas.trim());
        }
        Document document = Jsoup.parse((String)(html == null ? "" : html));
        Map<String, List<ColumnDef>> schemas = this.readSchemaTables(document);
        String createSql = this.buildCreateSql(schemas);
        String insertSql = this.buildInsertSql(example);
        return new SchemaParseResult(createSql, insertSql, createSql);
    }

    private Map<String, List<ColumnDef>> readSchemaTables(Document document) {
        LinkedHashMap<String, List<ColumnDef>> result = new LinkedHashMap<String, List<ColumnDef>>();
        for (Element table : document.select("table")) {
            List<ColumnDef> columns;
            String tableName = this.findTableName(table);
            if (!StringUtils.hasText((String)tableName) || (columns = this.readColumns(table)).isEmpty()) continue;
            result.put(tableName, columns);
        }
        return result;
    }

    private String findTableName(Element table) {
        Element cursor = table;
        for (int i = 0; i < 4 && cursor != null; ++i) {
            Matcher matcher;
            Element previous = cursor.previousElementSibling();
            if (previous != null && (matcher = TABLE_NAME_PATTERN.matcher(previous.text())).find()) {
                return matcher.group(1);
            }
            cursor = previous;
        }
        Matcher parentMatcher = TABLE_NAME_PATTERN.matcher(table.parent() == null ? "" : table.parent().text());
        return parentMatcher.find() ? parentMatcher.group(1) : "";
    }

    private List<ColumnDef> readColumns(Element table) {
        ArrayList<ColumnDef> columns = new ArrayList<ColumnDef>();
        Elements rows = table.select("tr");
        for (int i = 1; i < rows.size(); ++i) {
            Elements cells = ((Element)rows.get(i)).select("td,th");
            if (cells.size() < 2) continue;
            String column = ((Element)cells.get(0)).text().replace("`", "").trim();
            String type = ((Element)cells.get(1)).text().trim();
            if (!StringUtils.hasText((String)column) || !StringUtils.hasText((String)type)) continue;
            columns.add(new ColumnDef(column, this.toMysqlType(type)));
        }
        return columns;
    }

    private String buildCreateSql(Map<String, List<ColumnDef>> schemas) {
        List<String> statements = new ArrayList<>();
        for (Map.Entry<String, List<ColumnDef>> entry : schemas.entrySet()) {
            List<String> lines = new ArrayList<>();
            lines.add("CREATE TABLE " + entry.getKey() + " (");
            List<ColumnDef> columns = entry.getValue();
            for (int i = 0; i < columns.size(); i++) {
                ColumnDef column = columns.get(i);
                String suffix = i == columns.size() - 1 ? "" : ",";
                lines.add("    " + column.name() + " " + column.type() + suffix);
            }
            lines.add(");");
            statements.add(String.join(System.lineSeparator(), lines));
        }
        return String.join(System.lineSeparator() + System.lineSeparator(), statements);
    }

    private String buildInsertSql(String example) {
        if (!StringUtils.hasText(example)) {
            return "";
        }
        List<String> statements = new ArrayList<>();
        String[] blocks = example.split("(?m)(?=^[A-Za-z][A-Za-z0-9_]*\\s*=\\s*$)");
        for (String block : blocks) {
            Matcher nameMatcher = INPUT_TABLE_PATTERN.matcher(block);
            if (!nameMatcher.find()) {
                continue;
            }
            String tableName = nameMatcher.group(1);
            List<List<String>> rows = readAsciiRows(block);
            if (rows.size() < 2) {
                continue;
            }
            List<String> columns = rows.get(0);
            for (int i = 1; i < rows.size(); i++) {
                List<String> values = rows.get(i);
                if (values.size() != columns.size()) {
                    continue;
                }
                statements.add("INSERT INTO " + tableName + " (" + String.join(", ", columns) + ") VALUES (" +
                        values.stream().map(this::sqlLiteral).reduce((a, b) -> a + ", " + b).orElse("") + ");");
            }
        }
        return String.join(System.lineSeparator(), statements);
    }

    private List<List<String>> readAsciiRows(String text) {
        ArrayList<List<String>> rows = new ArrayList<List<String>>();
        for (String line : text.split("\\R")) {
            String trimmed = line.trim();
            if (!trimmed.startsWith("|") || !trimmed.endsWith("|")) continue;
            String[] cells = trimmed.substring(1, trimmed.length() - 1).split("\\|");
            ArrayList<String> row = new ArrayList<String>();
            for (String cell : cells) {
                row.add(cell.trim());
            }
            rows.add(row);
        }
        return rows;
    }

    private String extractInsertSql(String mysqlSchemas) {
        List<String> inserts = new ArrayList<>();
        for (String statement : mysqlSchemas.split(";")) {
            String trimmed = statement.trim();
            if (trimmed.toLowerCase(Locale.ROOT).startsWith("insert ")) {
                inserts.add(trimmed + ";");
            }
        }
        return String.join(System.lineSeparator(), inserts);
    }

    private String toMysqlType(String sourceType) {
        String type = sourceType.toLowerCase(Locale.ROOT);
        if (type.contains("int")) {
            return "INT";
        }
        if (type.contains("date")) {
            return "DATE";
        }
        if (type.contains("decimal") || type.contains("float") || type.contains("double")) {
            return "DECIMAL(10,2)";
        }
        if (type.contains("bool")) {
            return "BOOLEAN";
        }
        return "VARCHAR(255)";
    }

    private String sqlLiteral(String value) {
        if (!StringUtils.hasText((String)value) || "null".equalsIgnoreCase(value)) {
            return "NULL";
        }
        if (value.matches("-?\\d+(\\.\\d+)?")) {
            return value;
        }
        return "'" + value.replace("'", "''") + "'";
    }

    public record SchemaParseResult(String schemaInfo, String sampleData, String executableSql) {
    }

    private record ColumnDef(String name, String type) {
    }
}

