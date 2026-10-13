#!/usr/bin/env python3
"""Exercise real local HTTP Run/Submit/history with a disposable application DB.

The unchanged local/production app stays running. Uses a separate Java process,
an empty schema clone, a dedicated sandbox account and trusted gateway headers.
No passwords/tokens or production student records are emitted or modified.
"""
import argparse
import json
import os
import pathlib
import secrets
import socket
import subprocess
import tempfile
import time
import urllib.error
import urllib.request

import pymysql

from export_three_case_problems import local_connection


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--mysql-container', default='wesqltest_sql-mysql-1')
    parser.add_argument('--jar', type=pathlib.Path, default=pathlib.Path('backend/app/target/student-oj.jar'))
    parser.add_argument('--output', type=pathlib.Path, default=pathlib.Path('outputs/testcases/three-case-http-verification.json'))
    args = parser.parse_args()
    inventory = json.loads(pathlib.Path('staging/three-case-problems.json').read_text())['problems']
    problem = next(p for p in inventory if p['id'] == 3)
    designed = json.loads(pathlib.Path('outputs/testcases/designed-low.json').read_text())
    edges = next(p for p in designed if p['problemId'] == 3)['cases']
    connection = local_connection(args.mysql_container)
    suffix = secrets.token_hex(8)
    schema = 'three_case_http_test_' + suffix
    sandbox_user = 'three_case_' + suffix
    sandbox_password = secrets.token_urlsafe(24)
    secret = secrets.token_urlsafe(24)
    credentials = dict(host=connection.host, user=connection.user, password=connection.password)
    with socket.socket() as port_socket:
        port_socket.bind(('127.0.0.1', 0))
        port = port_socket.getsockname()[1]
    base_url = f'http://127.0.0.1:{port}'
    process = None
    checks = []
    report = {'scope': 'isolated real backend HTTP; trusted gateway headers', 'checks': checks, 'status': 'running'}

    def check(name, condition):
        checks.append({'name': name, 'passed': bool(condition)})
        if not condition:
            raise AssertionError(name)

    def api(method, path, payload=None, student=910001, role='STUDENT'):
        headers = {'Content-Type': 'application/json', 'X-Internal-Auth': secret,
                   'X-Auth-User-Id': str(student), 'X-Auth-Username': 'isolated-case-check', 'X-Auth-User-Role': role}
        request = urllib.request.Request(base_url + path, method=method, headers=headers,
                                         data=None if payload is None else json.dumps(payload).encode())
        try:
            with urllib.request.urlopen(request, timeout=30) as response:
                body = response.read()
                return response.status, json.loads(body) if body else None
        except urllib.error.HTTPError as error:
            return error.code, None

    try:
        with connection.cursor() as cursor:
            cursor.execute('SHOW TABLES')
            tables = [next(iter(row.values())) for row in cursor.fetchall()]
            cursor.execute(f'CREATE DATABASE `{schema}` CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci')
            # Metadata-only clone: no student accounts/problems/submissions copied.
            for table in tables:
                quoted_table = table.replace('`', '``')
                cursor.execute(f'CREATE TABLE `{schema}`.`{quoted_table}` LIKE student_oj.`{quoted_table}`')
        connection.select_db(schema)
        with connection.cursor() as cursor:
            cursor.execute('SELECT DATABASE() AS db')
            check('fixture mutations confined to disposable schema', cursor.fetchone()['db'] == schema)
            cursor.execute("INSERT INTO user(id,username,role) VALUES (910001,'case-a','STUDENT'),(910002,'case-b','STUDENT')")
            cursor.execute('INSERT INTO problem(id,title,description,init_sql,answer_sql,status) VALUES(%s,%s,%s,%s,%s,1)',
                           (3, problem['title'], problem['description'], problem['init_sql'], problem['answer_sql']))
            cursor.executemany('INSERT INTO problem_testcase(problem_id,ordinal,init_sql) VALUES(3,%s,%s)',
                               [(1, problem['init_sql'])] + [(case['ordinal'], case['initSql']) for case in edges])
        environment = os.environ.copy()
        environment.update({'SERVER_PORT': str(port), 'MYSQL_HOST': str(credentials['host']), 'MYSQL_DATABASE': schema,
                            'MYSQL_USERNAME': 'root', 'MYSQL_PASSWORD': credentials['password'],
                            'SANDBOX_MYSQL_USERNAME': sandbox_user, 'SANDBOX_MYSQL_PASSWORD': sandbox_password,
                            'SANDBOX_MYSQL_DATABASE': schema, 'STUDENTOJ_AUTH_INTERNAL_SECRET': secret,
                            'LEETCODE_CRAWLER_ENABLED': 'false', 'STUDENTOJ_AI_MODE': 'local',
                            'SPRING_DATASOURCE_HIKARI_MAXIMUM_POOL_SIZE': '3', 'SANDBOX_DB_POOL_SIZE': '4',
                            'RUN_MIN_INTERVAL_MS': '0', 'STUDENTOJ_TICKET_UPLOAD_DIR': tempfile.gettempdir()})
        with tempfile.TemporaryFile(mode='w+b') as log:
            process = subprocess.Popen(['java', '-Xmx384m', '-jar', str(args.jar.resolve())],
                                       env=environment, stdout=log, stderr=subprocess.STDOUT)
            deadline = time.monotonic() + 50
            ready = False
            while time.monotonic() < deadline:
                if process.poll() is not None:
                    log.seek(0)
                    raise RuntimeError('Isolated backend stopped: ' + log.read().decode(errors='replace')[-1800:])
                try:
                    ready = api('GET', '/api/problem/3')[0] == 200
                    if ready:
                        break
                except (urllib.error.URLError, ConnectionError):
                    pass
                time.sleep(0.25)
            if not ready:
                log.seek(0)
                tail = log.read().decode(errors='replace')[-2400:]
                for value in (sandbox_password, secret, credentials['password']):
                    if value:
                        tail = tail.replace(value, '<REDACTED>')
                raise RuntimeError('Isolated backend readiness timed out: ' + tail)
            check('isolated backend started', ready)
            wrong = 'SELECT Salary FROM Employee ORDER BY Salary DESC LIMIT 1 OFFSET 1'
            request = {'problemId': 3, 'sqlContent': wrong}
            status, trial = api('POST', '/api/submission/run', request)
            check('Run passes only basic case and has no boundary detail', status == 200 and trial['status'] == 'ACCEPTED'
                  and 'caseResults' not in trial and 'expectedRows' not in trial)
            status, failed = api('POST', '/api/submission/judge', request)
            check('Submit rejects SQL that passed basic Run', status == 200 and failed['status'] == 'WRONG_ANSWER')
            results = failed['caseResults']
            check('Submit returns outcomes for every case in order', [c['ordinal'] for c in results] == [1, 2, 3])
            check('case one passed while a boundary failed', results[0]['status'] == 'ACCEPTED'
                  and any(c['status'] == 'WRONG_ANSWER' for c in results[1:]))
            check('failed case exposes different expected/actual rows', any(c['rows'] != c['expectedRows'] for c in results))
            status, history = api('GET', f"/api/submission/{failed['id']}")
            check('failure detail persisted and survives HTTP history reload', status == 200 and history['caseResults'] == results)
            check('student B cannot view student A result detail', api('GET', f"/api/submission/{failed['id']}", student=910002)[0] == 403)
            status, listing = api('GET', '/api/submission/mine?problemId=3')
            check('history list does not load per-case outputs', status == 200 and all(not row['caseResults'] for row in listing))
            status, runtime = api('POST', '/api/submission/judge', {'problemId': 3, 'sqlContent': 'SELECT missing FROM Employee'})
            check('SQL errors include all three expected results', status == 200 and runtime['status'] == 'RUNTIME_ERROR'
                  and len(runtime['caseResults']) == 3 and all(c['expectedColumns'] for c in runtime['caseResults']))
            status, success = api('POST', '/api/submission/judge', {'problemId': 3, 'sqlContent': problem['answer_sql']})
            check('correct submission only shows success, no datasets', status == 200 and success['status'] == 'ACCEPTED'
                  and success['message'] == '提交正确' and success['caseResults'] == [])
            with connection.cursor() as cursor:
                cursor.execute('SELECT COUNT(*) AS n FROM submission_judge_detail WHERE submission_id=%s', (success['id'],))
                check('accepted submission does not retain case payload', cursor.fetchone()['n'] == 0)
                cursor.execute('UPDATE submission SET sql_content=%s WHERE id=%s', (problem['answer_sql'], failed['id']))
            status, rejudged = api('POST', f"/api/judge/rejudge/{failed['id']}", role='TEACHER')
            check('successful rejudge clears previous failure payload', status == 200 and rejudged['status'] == 'ACCEPTED'
                  and not api('GET', f"/api/submission/{failed['id']}")[1]['caseResults'])
            with connection.cursor() as cursor:
                cursor.execute('SELECT COUNT(*) AS n FROM submission_judge_detail WHERE submission_id=%s', (failed['id'],))
                check('stale failure JSON deleted after rejudge', cursor.fetchone()['n'] == 0)
                cursor.execute('DELETE FROM problem_testcase WHERE problem_id=3 AND ordinal=3')
            status, incomplete = api('POST', '/api/submission/judge', {'problemId': 3, 'sqlContent': problem['answer_sql']})
            check('missing boundary cannot become accepted', status == 200 and incomplete['status'] == 'TESTCASE_CONFIGURATION_ERROR')
            report['status'] = 'passed'
    except Exception as error:
        report['status'] = 'failed'
        report['error'] = str(error).replace(sandbox_password, '<REDACTED>').replace(secret, '<REDACTED>')
    finally:
        if process is not None and process.poll() is None:
            process.terminate()
            try:
                process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=5)
        # Targets are freshly generated identifiers, not environment-provided paths.
        connection.select_db('student_oj')
        with connection.cursor() as cursor:
            cursor.execute(f'DROP DATABASE IF EXISTS `{schema}`')
            cursor.execute('DROP USER IF EXISTS %s@%s', (sandbox_user, '%'))
        connection.close()
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
        print(json.dumps(report, ensure_ascii=False))
    return 0 if report['status'] == 'passed' else 1


if __name__ == '__main__':
    raise SystemExit(main())
