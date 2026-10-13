#!/usr/bin/env python3
"""Check every unchanged basic dataset against its published sample output.

Uses disposable MySQL schemas only. Published SpiderMan samples explicitly
contain at most five rows, so those checks are recorded as prefix/subset
checks rather than claiming full independently specified basic expectations.
"""
import argparse
import datetime
import json
import pathlib
import re

import pymysql
from pymysql.constants import CLIENT, FIELD_TYPE

from export_three_case_problems import local_connection, serializable
from install_three_case_testcases import load_manifests
from three_case_manifest_evidence import fingerprint, source_fingerprint
from verify_designed_edge_cases import ordered_query, rows_equal
from verify_query_bank_runtime import _parse_sample_table


def check_sample(sql, columns, rows, types, sample, reviewed=None):
    headers, expected = _parse_sample_table(sample)
    expected = [[None if cell.upper() == 'NULL' else cell for cell in row] for row in expected]
    if reviewed:
        headers, expected = reviewed['columns'], reviewed['rows']
    for row in expected:
        for i, value in enumerate(row):
            if value is not None and types[i] in (FIELD_TYPE.DATETIME, FIELD_TYPE.TIMESTAMP):
                row[i] = datetime.datetime.fromisoformat(value).isoformat()
    partial = '最多' in sample
    ordered = ordered_query(sql)
    if not partial:
        matches = rows_equal(rows, expected, ordered, types)
    elif ordered:
        matches = rows_equal(rows[:len(expected)], expected, True, types)
    else:
        # Use typed equality per row so textual '001' stays a text identifier.
        remaining = list(rows)
        matches = True
        for wanted in expected:
            found = next((i for i, row in enumerate(remaining)
                          if rows_equal([row], [wanted], False, types)), None)
            if found is None:
                matches = False
                break
            remaining.pop(found)
    return {'passed': columns == headers and matches,
            'comparison': ('sample-prefix' if ordered else 'sample-subset') if partial
                          else ('full-ordered' if ordered else 'full-multiset'),
            'expectedColumns': headers, 'expectedRows': expected}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--inventory', type=pathlib.Path, default=pathlib.Path('staging/three-case-problems.json'))
    parser.add_argument('--manifest-dir', type=pathlib.Path, default=pathlib.Path('outputs/testcases'))
    parser.add_argument('--output', type=pathlib.Path, default=pathlib.Path('outputs/testcases/basic-reference-verification.json'))
    parser.add_argument('--database', default='three_case_basic_validate_all')
    parser.add_argument('--mysql-container', default='wesqltest_sql-mysql-1')
    args = parser.parse_args()
    if not re.fullmatch(r'three_case_basic_validate_[a-z0-9_]+', args.database):
        parser.error('Only explicitly disposable basic-validation schemas are allowed')
    inventory = json.loads(args.inventory.read_text(encoding='utf8'))
    designs = {}
    for path, entries in load_manifests(args.manifest_dir):
        for entry in entries:
            if entry['problemId'] in designs:
                raise ValueError(f"Duplicate design: {entry['problemId']} in {path}")
            designs[entry['problemId']] = entry
    admin = local_connection(args.mysql_container)
    credentials = dict(host=admin.host, user=admin.user, password=admin.password)
    admin.close()
    connection = pymysql.connect(**credentials, charset='utf8mb4', autocommit=True,
                                 client_flag=CLIENT.MULTI_STATEMENTS, read_timeout=60)
    report = {'problemCount': len(inventory['problems']), 'cases': [], 'failures': []}
    try:
        with connection.cursor() as cursor:
            for problem in inventory['problems']:
                design = designs.get(problem['id'], {})
                answer = design.get('proposedAnswerSql') or problem['answer_sql']
                record = {'problemId': problem['id'], 'sourceFingerprint': source_fingerprint(problem),
                          'answerFingerprint': fingerprint(answer), 'basicFingerprint': fingerprint(problem['init_sql']),
                          'usedProposedAnswerSql': answer != problem['answer_sql']}
                try:
                    cursor.execute(f'DROP DATABASE IF EXISTS `{args.database}`')
                    cursor.execute(f'CREATE DATABASE `{args.database}` CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci')
                    cursor.execute(f'USE `{args.database}`')
                    cursor.execute('SELECT DATABASE()')
                    if cursor.fetchone()[0] != args.database:
                        raise RuntimeError('Disposable schema assertion failed')
                    cursor.execute("SET SESSION sql_mode = REPLACE(REPLACE(REPLACE(@@SESSION.sql_mode, 'ONLY_FULL_GROUP_BY,', ''), ',ONLY_FULL_GROUP_BY', ''), 'ONLY_FULL_GROUP_BY', '')")
                    cursor.execute(problem['init_sql'])
                    while cursor.nextset():
                        pass
                    cursor.execute(answer)
                    rows = [list(row) for row in cursor.fetchall()]
                    columns = [col[0] for col in cursor.description or []]
                    types = [col[1] for col in cursor.description or []]
                    record.update(actualColumns=columns, actualRows=rows)
                    record.update(check_sample(answer, columns, rows, types, problem['sample_output'],
                                               design.get('reviewedBasicExpected')))
                    record['sampleFingerprint'] = fingerprint(problem['sample_output'])
                    record['reviewedBasicExpectedFingerprint'] = fingerprint(design.get('reviewedBasicExpected'))
                    if not record['passed']:
                        record['error'] = 'Basic reference differs from the published sample'
                except Exception as exc:
                    record.update(passed=False, error=f'{type(exc).__name__}: {exc}')
                report['cases'].append(record)
                if not record['passed']:
                    report['failures'].append(record)
    finally:
        try:
            with connection.cursor() as cursor:
                cursor.execute(f'DROP DATABASE IF EXISTS `{args.database}`')
        finally:
            connection.close()
    report['status'] = 'passed' if not report['failures'] else 'failed'
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2, default=serializable) + '\n', encoding='utf8')
    print(json.dumps({k: report[k] for k in ('problemCount', 'status', 'failures')}, ensure_ascii=False, default=serializable))
    return 0 if report['status'] == 'passed' else 1


if __name__ == '__main__':
    raise SystemExit(main())
