#!/usr/bin/env python3
"""Execute every reference query and verify its published sample result."""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from collections import Counter
from datetime import date, datetime, time
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any

import pymysql
from pymysql.constants import CLIENT

from build_query_bank import read_existing


def _container_ip(container: str) -> str:
    completed = subprocess.run(
        [
            "docker",
            "inspect",
            "-f",
            "{{range .NetworkSettings.Networks}}{{.IPAddress}}{{end}}",
            container,
        ],
        check=True,
        capture_output=True,
        text=True,
    )
    address = completed.stdout.strip()
    if not address:
        raise RuntimeError(f"could not determine the IP address of {container}")
    return address


def _parse_sample_table(text: str) -> tuple[list[str], list[list[str]]]:
    rows: list[list[str]] = []
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not (line.startswith("|") and line.endswith("|")):
            continue
        cells = [cell.strip() for cell in line[1:-1].split("|")]
        if cells and all(re.fullmatch(r":?-{3,}:?", cell) for cell in cells):
            continue
        rows.append(cells)
    if not rows:
        raise ValueError("sample output does not contain a parseable table")
    return [_normalize_header(cell) for cell in rows[0]], rows[1:]


def _normalize_header(value: str) -> str:
    value = value.strip()
    if len(value) >= 2 and value.startswith("`") and value.endswith("`"):
        return value[1:-1]
    return value


def _display_cell(value: Any) -> str:
    if value is None:
        return "NULL"
    if isinstance(value, (datetime, date, time)):
        return value.isoformat(sep=" ") if isinstance(value, datetime) else value.isoformat()
    if isinstance(value, bytes):
        return value.decode("utf-8", errors="replace")
    return str(value)


def _comparison_cell(value: str) -> tuple[str, Any]:
    value = value.strip()
    if value.upper() == "NULL":
        return ("null", None)
    # LeetCode's published examples use ISO's ``T`` separator while the MySQL
    # client renders the same DATETIME value with a space.
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?", value):
        value = value.replace("T", " ", 1)
    try:
        return ("number", Decimal(value))
    except InvalidOperation:
        return ("text", value)


def _normalized_row(row: list[str]) -> tuple[tuple[str, Any], ...]:
    return tuple(_comparison_cell(cell) for cell in row)


def _sample_matches(sql: str, expected: list[list[str]], actual: list[list[str]]) -> bool:
    expected_rows = [_normalized_row(row) for row in expected]
    actual_rows = [_normalized_row(row) for row in actual]
    if re.search(r"\border\s+by\b", sql, re.IGNORECASE):
        return actual_rows[: len(expected_rows)] == expected_rows
    expected_counts = Counter(expected_rows)
    actual_counts = Counter(actual_rows)
    return all(actual_counts[row] >= count for row, count in expected_counts.items())


def verify(
    seed: Path,
    host: str,
    port: int,
    user: str,
    password: str,
    database: str,
) -> dict[str, Any]:
    problems, _ = read_existing(seed)
    connection = pymysql.connect(
        host=host,
        port=port,
        user=user,
        password=password,
        charset="utf8mb4",
        autocommit=True,
        client_flag=CLIENT.MULTI_STATEMENTS,
        read_timeout=60,
        write_timeout=60,
    )
    failures: list[dict[str, Any]] = []
    executed = 0
    try:
        with connection.cursor() as cursor:
            for item in problems:
                item_id = int(item["id"])
                try:
                    cursor.execute(f"DROP DATABASE IF EXISTS `{database}`")
                    cursor.execute(f"CREATE DATABASE `{database}` CHARACTER SET utf8mb4")
                    cursor.execute(f"USE `{database}`")
                    cursor.execute("SET SESSION sql_mode = ''")
                    cursor.execute(str(item["init_sql"]))
                    while cursor.nextset():
                        pass
                    cursor.execute(str(item["answer_sql"]))
                    rows = cursor.fetchall()
                    headers = [str(column[0]) for column in cursor.description or ()]
                    actual = [[_display_cell(value) for value in row] for row in rows]
                    expected_headers, expected_rows = _parse_sample_table(str(item["sample_output"]))
                    if headers != expected_headers:
                        failures.append(
                            {
                                "id": item_id,
                                "title": item["title"],
                                "stage": "header",
                                "expected": expected_headers,
                                "actual": headers,
                            }
                        )
                    elif not rows:
                        failures.append(
                            {"id": item_id, "title": item["title"], "stage": "empty_result"}
                        )
                    elif not _sample_matches(str(item["answer_sql"]), expected_rows, actual):
                        failures.append(
                            {
                                "id": item_id,
                                "title": item["title"],
                                "stage": "rows",
                                "expected": expected_rows[:5],
                                "actual": actual[:5],
                            }
                        )
                    executed += 1
                except Exception as exc:  # Keep auditing after a broken exercise.
                    failures.append(
                        {
                            "id": item_id,
                            "title": item.get("title", ""),
                            "stage": "execute",
                            "error": f"{type(exc).__name__}: {exc}",
                        }
                    )
    finally:
        connection.close()
    return {
        "records": len(problems),
        "executed": executed,
        "failures": failures,
        "status": "ok" if not failures and executed == len(problems) else "failed",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("seed", nargs="?", type=Path, default=Path("deploy/mysql/02-problems.sql"))
    parser.add_argument("--host")
    parser.add_argument("--port", type=int, default=3306)
    parser.add_argument("--user", default="root")
    parser.add_argument("--password", default="root")
    parser.add_argument("--database", default="query_quality_validate")
    parser.add_argument("--mysql-container", default="wesqltest_sql-mysql-1")
    args = parser.parse_args()
    host = args.host or _container_ip(args.mysql_container)
    report = verify(args.seed, host, args.port, args.user, args.password, args.database)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["status"] == "ok" else 1


if __name__ == "__main__":
    sys.exit(main())
