/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  org.jsoup.Jsoup
 *  org.jsoup.safety.Safelist
 */
package com.studentoj.common.web;

import java.util.ArrayList;
import java.util.Arrays;
import java.util.regex.Pattern;
import org.jsoup.Jsoup;
import org.jsoup.safety.Safelist;

public final class HtmlSanitizer {
    private static final Pattern HTML_TAG = Pattern.compile("</?[A-Za-z][^>]*>");
    private static final Pattern TABLE_BORDER = Pattern.compile("\\+[-+=:| ]+\\+");
    private static final Safelist DESCRIPTION_HTML = Safelist.relaxed().addTags(new String[]{"table", "thead", "tbody", "tfoot", "tr", "th", "td"}).addAttributes("th", new String[]{"colspan", "rowspan"}).addAttributes("td", new String[]{"colspan", "rowspan"}).addProtocols("a", "href", new String[]{"http", "https", "mailto"}).addProtocols("img", "src", new String[]{"http", "https"});

    private HtmlSanitizer() {
    }

    public static String cleanDescription(String description) {
        if (description == null || description.isBlank()) {
            return "";
        }
        String normalized = HtmlSanitizer.normalizeLegacyTables(description);
        return HTML_TAG.matcher(normalized).find() ? Jsoup.clean((String)normalized, (Safelist)DESCRIPTION_HTML) : normalized.trim();
    }

    public static String normalizeLegacyTables(String description) {
        if (description == null || description.isBlank()) {
            return "";
        }
        String normalized = description.replace("\r\n", "\n").replace('\r', '\n');
        String[] lines = normalized.split("\\n", -1);
        ArrayList<String> result = new ArrayList<String>();
        int i = 0;
        while (i < lines.length) {
            int j;
            if (!HtmlSanitizer.isBorder(lines[i]) || i + 1 >= lines.length || !HtmlSanitizer.isPipeRow(lines[i + 1])) {
                result.add(lines[i]);
                ++i;
                continue;
            }
            int start = i;
            ArrayList<String[]> rows = new ArrayList<String[]>();
            boolean ended = false;
            for (j = i; j < lines.length && (HtmlSanitizer.isBorder(lines[j]) || HtmlSanitizer.isPipeRow(lines[j])); ++j) {
                if (HtmlSanitizer.isPipeRow(lines[j])) {
                    rows.add(HtmlSanitizer.parsePipeRow(lines[j]));
                }
                if (j <= start || !HtmlSanitizer.isBorder(lines[j])) continue;
                ended = true;
            }
            if (!ended || rows.isEmpty()) {
                result.add(lines[i]);
                ++i;
                continue;
            }
            int width = rows.stream().mapToInt(row -> ((String[])row).length).max().orElse(0);
            if (width == 0) {
                result.add(lines[i]);
                ++i;
                continue;
            }
            result.add(HtmlSanitizer.toMarkdownRow((String[])rows.get(0), width));
            result.add(HtmlSanitizer.toMarkdownSeparator(width));
            for (int rowIndex = 1; rowIndex < rows.size(); ++rowIndex) {
                result.add(HtmlSanitizer.toMarkdownRow((String[])rows.get(rowIndex), width));
            }
            i = j;
        }
        return String.join((CharSequence)"\n", result);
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
        return (String[])Arrays.stream(content.split("\\|", -1)).map(String::trim).toArray(String[]::new);
    }

    private static String toMarkdownRow(String[] row, int width) {
        StringBuilder out = new StringBuilder("|");
        for (int i = 0; i < width; ++i) {
            String value = i < row.length ? row[i] : "";
            out.append(' ').append(value.replace("|", "\\|")).append(" |");
        }
        return out.toString();
    }

    private static String toMarkdownSeparator(int width) {
        StringBuilder out = new StringBuilder("|");
        for (int i = 0; i < width; ++i) {
            out.append(" --- |");
        }
        return out.toString();
    }
}

