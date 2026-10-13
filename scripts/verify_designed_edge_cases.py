#!/usr/bin/env python3
"""Validate curated SQL datasets against independently specified expected rows.

Writes only disposable schemas whose names begin three_case_design_validate_.
Never modifies student_oj or any live problem/testcase records.
"""
import argparse
import collections
import datetime
import decimal
import json
import pathlib
import re

import pymysql
from pymysql.constants import CLIENT, FIELD_TYPE
import sqlglot

from export_three_case_problems import local_connection, serializable
from three_case_manifest_evidence import fingerprint, source_fingerprint, case_fingerprint


NUMERIC_TYPES = {FIELD_TYPE.DECIMAL, FIELD_TYPE.NEWDECIMAL, FIELD_TYPE.TINY, FIELD_TYPE.SHORT,
                 FIELD_TYPE.LONG, FIELD_TYPE.LONGLONG, FIELD_TYPE.INT24, FIELD_TYPE.FLOAT, FIELD_TYPE.DOUBLE}


def normalize(value):
    if value is None:
        return None
    if isinstance(value, (datetime.datetime, datetime.date, datetime.time)):
        value = value.isoformat()
    if isinstance(value, bytes):
        value = value.decode('utf8')
    if isinstance(value, (int, float, decimal.Decimal)):
        result = format(decimal.Decimal(str(value)), 'f')
        return result.rstrip('0').rstrip('.') if '.' in result else result
    return str(value)


def rows_equal(actual, expected, ordered, expected_types=None):
    # JSON expectations may express decimal numbers as strings to avoid binary
    # floating point loss. Coerce only columns reported numeric by MySQL; text
    # such as customer code '001' stays exact and never becomes numeric 1.
    if expected_types:
        expected = [[decimal.Decimal(str(v)) if v is not None and expected_types[i] in NUMERIC_TYPES else v
                     for i, v in enumerate(row)] for row in expected]
    actual = [tuple(normalize(v) for v in row) for row in actual]
    expected = [tuple(normalize(v) for v in row) for row in expected]
    return actual == expected if ordered else collections.Counter(actual) == collections.Counter(expected)


def ordered_query(sql):
    return bool(sqlglot.parse_one(sql, read='mysql').args.get('order'))


def validate_foreign_keys(cursor, database):
    """MySQL does not revalidate rows when FOREIGN_KEY_CHECKS becomes 1."""
    cursor.execute('SELECT TABLE_NAME,CONSTRAINT_NAME,COLUMN_NAME,REFERENCED_TABLE_NAME,REFERENCED_COLUMN_NAME '
                   'FROM information_schema.KEY_COLUMN_USAGE WHERE TABLE_SCHEMA=%s '
                   'AND REFERENCED_TABLE_NAME IS NOT NULL ORDER BY TABLE_NAME,CONSTRAINT_NAME,ORDINAL_POSITION',
                   (database,))
    constraints = collections.defaultdict(list)
    for table, name, column, parent, parent_column in cursor.fetchall():
        constraints[(table, name, parent)].append((column, parent_column))
    quote = lambda value: '`' + value.replace('`', '``') + '`'
    for (table, name, parent), columns in constraints.items():
        present = ' AND '.join(f'c.{quote(column)} IS NOT NULL' for column, _ in columns)
        match = ' AND '.join(f'c.{quote(column)}=p.{quote(parent_column)}' for column, parent_column in columns)
        cursor.execute(f'SELECT COUNT(*) FROM {quote(table)} c WHERE {present} '
                       f'AND NOT EXISTS(SELECT 1 FROM {quote(parent)} p WHERE {match})')
        if cursor.fetchone()[0]:
            raise ValueError(f'Fixture violates foreign key {table}.{name}')
    return len(constraints)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('manifest', type=pathlib.Path)
    parser.add_argument('--inventory', type=pathlib.Path, default=pathlib.Path('staging/three-case-problems.json'))
    parser.add_argument('--database', default='three_case_design_validate_low')
    parser.add_argument('--mysql-container', default='wesqltest_sql-mysql-1')
    parser.add_argument('--output', type=pathlib.Path)
    args = parser.parse_args()
    if not re.fullmatch(r'three_case_design_validate_[a-z0-9_]+', args.database):
        parser.error('Disposable schema must start three_case_design_validate_ and contain lowercase identifier characters only')
    inventory = {p['id']: p for p in json.loads(args.inventory.read_text(encoding='utf8'))['problems']}
    designs = json.loads(args.manifest.read_text(encoding='utf8'))
    connection = local_connection(args.mysql_container)
    # CLIENT_MULTI_STATEMENTS must be negotiated at connect time; reconnect explicitly.
    credentials = dict(host=connection.host, user=connection.user.decode() if isinstance(connection.user, bytes) else connection.user,
                       password=connection.password.decode() if isinstance(connection.password, bytes) else connection.password)
    connection.close()
    connection = pymysql.connect(**credentials, charset='utf8mb4', autocommit=True,
                                 client_flag=CLIENT.MULTI_STATEMENTS, read_timeout=30)
    report = {'manifest': str(args.manifest), 'manifestFingerprint': fingerprint(designs),
              'sourceFingerprints': {str(d['problemId']): source_fingerprint(inventory[d['problemId']]) for d in designs},
              'problemCount': len(designs), 'caseCount': 0, 'cases': [], 'failures': []}
    try:
        with connection.cursor() as cursor:
            cursor.execute("SET SESSION sql_mode = REPLACE(REPLACE(REPLACE(@@SESSION.sql_mode, 'ONLY_FULL_GROUP_BY,', ''), ',ONLY_FULL_GROUP_BY', ''), 'ONLY_FULL_GROUP_BY', '')")
            for design in designs:
                problem = inventory[design['problemId']]
                answer_sql = design.get('proposedAnswerSql', problem['answer_sql'])
                if [case['ordinal'] for case in design['cases']] != [2, 3]:
                    raise ValueError(f"Expected exactly edge ordinals [2,3] for {problem['id']}")
                for case in design['cases']:
                    record = {'problemId': problem['id'], 'ordinal': case['ordinal'], 'label': case['label'],
                              'caseFingerprint': case_fingerprint(design, case, problem)}
                    try:
                        cursor.execute(f'DROP DATABASE IF EXISTS `{args.database}`')
                        cursor.execute(f'CREATE DATABASE `{args.database}` CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci')
                        cursor.execute(f'USE `{args.database}`')
                        cursor.execute('SELECT DATABASE()')
                        if cursor.fetchone()[0] != args.database:
                            raise RuntimeError('Disposable schema assertion failed')
                        cursor.execute('SET FOREIGN_KEY_CHECKS=1')
                        cursor.execute(case['initSql'])
                        while cursor.nextset():
                            pass
                        record['foreignKeysChecked'] = validate_foreign_keys(cursor, args.database)
                        record['constraintsChecked'] = True
                        cursor.execute(answer_sql)
                        actual = [list(row) for row in cursor.fetchall()]
                        columns = [column[0] for column in cursor.description or []]
                        types = [column[1] for column in cursor.description or []]
                        record['actualColumns'] = columns
                        record['actualRows'] = actual
                        record['expectedRows'] = case['expectedRows']
                        ordered = ordered_query(answer_sql)
                        record['comparison'] = 'ordered' if ordered else 'multiset'
                        record['passed'] = columns == case['expectedColumns'] and rows_equal(actual, case['expectedRows'], ordered, types)
                        if not record['passed']:
                            record['error'] = 'Reference does not match independent hand-computed expectations'
                        if 'proposedAnswerSql' in design:
                            record['usedProposedAnswerSql'] = True
                            try:
                                cursor.execute(problem['answer_sql'])
                                original = [list(row) for row in cursor.fetchall()]
                                record['originalReferenceRows'] = original
                                record['originalReferenceMatches'] = rows_equal(original, case['expectedRows'], ordered_query(problem['answer_sql']), types)
                            except Exception as exc:
                                record['originalReferenceError'] = f'{type(exc).__name__}: {exc}'
                        if case.get('wrongSql'):
                            try:
                                cursor.execute(case['wrongSql'])
                                wrong_rows = [list(row) for row in cursor.fetchall()]
                                record['wrongQueryRows'] = wrong_rows
                                record['wrongQueryRejected'] = len(cursor.description or []) != len(columns) or not rows_equal(wrong_rows, actual, ordered)
                            except pymysql.MySQLError as exc:
                                record['wrongQueryRejected'] = True
                                record['wrongQueryError'] = str(exc)
                                # A typo or missing column proves nothing about
                                # whether these rows expose a logic mistake.
                                record['passed'] = False
                                record['error'] = 'Wrong-query probe must execute successfully and produce a different result'
                            if not record['wrongQueryRejected']:
                                record['passed'] = False
                                record['error'] = 'Intended wrong-query probe was not distinguished by this dataset'
                    except Exception as exc:
                        record['passed'] = False
                        record['error'] = f'{type(exc).__name__}: {exc}'
                    report['caseCount'] += 1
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
    destination = args.output or args.manifest.with_name(args.manifest.stem+'-verification.json')
    destination.write_text(json.dumps(report, ensure_ascii=False, indent=2, default=serializable)+'\n', encoding='utf8')
    print(json.dumps({key: report[key] for key in ('problemCount', 'caseCount', 'status', 'failures')}, ensure_ascii=False, default=serializable))
    return 0 if report['status'] == 'passed' else 1


if __name__ == '__main__':
    raise SystemExit(main())
