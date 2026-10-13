package com.studentoj.common.web;

import org.jsoup.Jsoup;
import org.jsoup.safety.Safelist;

import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;
import java.util.regex.Pattern;

public final class HtmlSanitizer {
    private static final Pattern HTML_TAG = Pattern.compile("</?[A-Za-z][^>]*>");
    private static final Pattern TABLE_BORDER = Pattern.compile("\\+[-+=:| ]+\\+");
    private static final Safelist DESCRIPTION_HTML = Safelist.relaxed()
            .addTags("table", "thead", "tbody", "tfoot", "tr", "th", "td")
            .addAttributes("th", "colspan", "rowspan")
            .addAttributes("td", "colspan", "rowspan")
            .addProtocols("a", "href", "http", "https", "mailto")
            .addProtocols("img", "src", "http", "https");

    private HtmlSanitizer() {
    }

    public static String cleanDescription(String description) {
        if (description == null || description.isBlank()) {
            return "";
        }
        String normalized = normalizeLegacyTables(description);
        // Markdown is stored as text and rendered by the client. Only parse input as
        // HTML when it actually contains tags, so Jsoup does not collapse Markdown
        // line breaks and code blocks.
        return HTML_TAG.matcher(normalized).find()
                ? Jsoup.clean(normalized, DESCRIPTION_HTML)
                : normalized.trim();
    }

    /**
     * Converts the pipe-and-plus tables used by older LeetCode imports into
     * CommonMark tables. The method is deliberately idempotent: Markdown tables
     * have no leading +---- border and are left unchanged.
     */
    public static String normalizeLegacyTables(String description) {
        if (description == null || description.isBlank()) {
            return "";
        }
        String normalized = description.replace("\r\n", "\n").replace('\r', '\n');
        String[] lines = normalized.split("\\n", -1);
        List<String> result = new ArrayList<>();
        int i = 0;
        while (i < lines.length) {
            if (!isBorder(lines[i]) || i + 1 >= lines.length || !isPipeRow(lines[i + 1])) {
                result.add(lines[i]);
                i++;
                continue;
            }
            int start = i;
            List<String[]> rows = new ArrayList<>();
            int j = i;
            boolean ended = false;
            while (j < lines.length && (isBorder(lines[j]) || isPipeRow(lines[j]))) {
                if (isPipeRow(lines[j])) {
                    rows.add(parsePipeRow(lines[j]));
                }
                if (j > start && isBorder(lines[j])) {
                    ended = true;
                }
                j++;
            }
            if (!ended || rows.isEmpty()) {
                result.add(lines[i]);
                i++;
                continue;
            }
            int width = rows.stream().mapToInt(row -> row.length).max().orElse(0);
            if (width == 0) {
                result.add(lines[i]);
                i++;
                continue;
            }
            result.add(toMarkdownRow(rows.get(0), width));
            result.add(toMarkdownSeparator(width));
            for (int rowIndex = 1; rowIndex < rows.size(); rowIndex++) {
                result.add(toMarkdownRow(rows.get(rowIndex), width));
            }
            i = j;
        }
        return String.join("\n", result);
    }

    private static boolean isBorder(String line) {
        return TABLE_BORDER.matcher(line.trim()).matches();
    }

    private static boolean isPipeRow(String line) {
        String trimmed = line.trim();
        return trimmed.startsWith("|") && trimmed.endsWith("|") && trimmed.length() > 1;
    }

    private static String[] parsePipeRow(String line) {
        String trimmed = line.trim();
        String content = trimmed.substring(1, trimmed.length() - 1);
        return Arrays.stream(content.split("\\|", -1)).map(String::trim).toArray(String[]::new);
    }

    private static String toMarkdownRow(String[] row, int width) {
        StringBuilder out = new StringBuilder("|");
        for (int i = 0; i < width; i++) {
            String value = i < row.length ? row[i] : "";
            out.append(' ').append(value.replace("|", "\\|")).append(" |");
        }
        return out.toString();
    }

    private static String toMarkdownSeparator(int width) {
        StringBuilder out = new StringBuilder("|");
        for (int i = 0; i < width; i++) {
            out.append(" --- |");
        }
        return out.toString();
    }
}
