#!/usr/bin/env python3
"""Execute the Docker seed in a disposable schema and compare all installed content."""
import json
import pathlib
import uuid

import pymysql
from pymysql.constants import CLIENT

from export_three_case_problems import local_connection


def main():
    base = local_connection('wesqltest_sql-mysql-1')
    credentials = dict(host=base.host, user=base.user, password=base.password)
    base.close()
    schema = 'three_case_seed_validate_' + uuid.uuid4().hex
    connection = pymysql.connect(**credentials, charset='utf8mb4', autocommit=True,
                                 client_flag=CLIENT.MULTI_STATEMENTS, read_timeout=60)
    report = {'status': 'failed', 'scope': 'Entire seed executed in a disposable MySQL schema'}
    try:
        with connection.cursor() as cursor:
            cursor.execute(f'CREATE DATABASE `{schema}` CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci')
            for table in ('problem', 'problem_testcase'):
                cursor.execute(f'CREATE TABLE `{schema}`.`{table}` LIKE student_oj.`{table}`')
            seed = pathlib.Path('deploy/mysql/02-problems.sql').read_text(encoding='utf8')
            if seed.count('\nUSE student_oj;\n') != 1:
                raise RuntimeError('Seed must have exactly one known database selection header')
            cursor.execute(seed.replace('\nUSE student_oj;\n', f'\nUSE `{schema}`;\n', 1))
            while cursor.nextset():
                pass
            cursor.execute('SELECT DATABASE()')
            if cursor.fetchone()[0] != schema:
                raise RuntimeError('Seed escaped the disposable database')
            fields = ('id,title,description,difficulty,tags,init_sql,answer_sql,sample_input,sample_output,'
                      'status,source,source_id,source_level')
            cursor.execute(f'SELECT {fields} FROM `{schema}`.problem ORDER BY id')
            seeded = cursor.fetchall()
            cursor.execute(f'SELECT {fields} FROM student_oj.problem WHERE status=1 ORDER BY id')
            live = cursor.fetchall()
            if seeded != live or len(seeded) != 512:
                raise RuntimeError('Seed problem fields differ from the reviewed installed bank')
            cursor.execute(f'SELECT problem_id,ordinal,init_sql FROM `{schema}`.problem_testcase ORDER BY problem_id,ordinal')
            seeded_cases = cursor.fetchall()
            cursor.execute('SELECT problem_id,ordinal,init_sql FROM student_oj.problem_testcase ORDER BY problem_id,ordinal')
            live_cases = cursor.fetchall()
            if seeded_cases != live_cases or len(seeded_cases) != 1536:
                raise RuntimeError('Seed cases differ from the reviewed installed bank')
            report.update(status='passed', problemCount=len(seeded), datasetCount=len(seeded_cases))
    finally:
        with connection.cursor() as cursor:
            cursor.execute(f'DROP DATABASE IF EXISTS `{schema}`')
        connection.close()
        pathlib.Path('outputs/testcases/seed-verification.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(report))


if __name__ == '__main__':
    main()
