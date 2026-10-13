"""Test report provenance guards and real MySQL transactional installation.

Integration tests touch only a uniquely named disposable schema. Enable them
with THREE_CASE_INSTALL_MYSQL_TEST=1; no live problem rows are changed.
"""
import copy
import json
import os
import pathlib
import sys
import tempfile
import unittest
import uuid

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from export_three_case_problems import local_connection
from install_three_case_testcases import verify_manifests, verify_basic_report, install
from three_case_manifest_evidence import fingerprint, case_fingerprint, source_fingerprint
from verify_three_case_basics import check_sample
from pymysql.constants import FIELD_TYPE


def fixtures():
    problem = dict(id=1, title='Fixture', description='Fixture constraints', status=1,
                   init_sql='  CREATE TABLE x(id INT); INSERT INTO x VALUES(1);\n', answer_sql='SELECT id FROM x')
    cases = [dict(ordinal=n, initSql=f'CREATE TABLE x(id INT); INSERT INTO x VALUES({n});',
                  expectedColumns=['id'], expectedRows=[[n]], expectedDerivation=f'The one row is {n}.',
                  wrongSql='SELECT id+1 FROM x', whyWrong='Adds one to the required value.') for n in (2, 3)]
    design = dict(problemId=1, constraintsReview='Unique integers', cases=cases)
    proof = dict(status='passed', problemCount=1, caseCount=2, manifestFingerprint=fingerprint([design]),
                 failures=[], cases=[dict(problemId=1, ordinal=c['ordinal'], passed=True,
                                         wrongQueryRejected=True, constraintsChecked=True,
                                         caseFingerprint=case_fingerprint(design, c, problem)) for c in cases])
    return problem, design, proof


class EvidenceTests(unittest.TestCase):
    def validate(self, mutation=None):
        problem, design, proof = fixtures()
        if mutation:
            mutation(problem, design, proof)
        with tempfile.TemporaryDirectory() as directory:
            path = pathlib.Path(directory) / 'designed-fixture.json'
            path.with_name(path.stem + '-verification.json').write_text(json.dumps(proof), encoding='utf8')
            return verify_manifests([(path, [design])], {'problems': [problem]})

    def test_current_executed_evidence_passes(self):
        designs, errors = self.validate()
        self.assertEqual([], errors)
        self.assertEqual([1], list(designs))

    def test_modified_manifest_is_rejected(self):
        _, errors = self.validate(lambda p, d, r: d['cases'][0].update(initSql='Changed later'))
        self.assertTrue(any('fingerprint' in e for e in errors))

    def test_changed_source_is_rejected(self):
        _, errors = self.validate(lambda p, d, r: p.update(description='Teacher changed constraints'))
        self.assertTrue(any('current executed' in e for e in errors))

    def test_wrong_query_exception_is_not_discriminating_evidence(self):
        _, errors = self.validate(lambda p, d, r: r['cases'][0].update(wrongQueryError='Syntax error'))
        self.assertTrue(any('current executed' in e for e in errors))

    def test_missing_record_is_rejected_despite_green_status(self):
        _, errors = self.validate(lambda p, d, r: r['cases'].pop())
        self.assertTrue(any('incomplete' in e for e in errors))

    def test_duplicate_record_is_rejected(self):
        _, errors = self.validate(lambda p, d, r: r['cases'].append(dict(r['cases'][0])))
        self.assertTrue(any('duplicate' in e for e in errors))


class BasicEvidenceTests(unittest.TestCase):
    def report(self):
        p, d, _ = fixtures()
        p['sample_output'] = '| id |\n| --- |\n| 1 |'
        proof = dict(status='passed', problemCount=1, failures=[], cases=[dict(problemId=1, passed=True,
                     sourceFingerprint=source_fingerprint(p), answerFingerprint=fingerprint(p['answer_sql']),
                     basicFingerprint=fingerprint(p['init_sql']), sampleFingerprint=fingerprint(p['sample_output']),
                     reviewedBasicExpectedFingerprint=fingerprint(None))])
        return p, d, proof

    def test_current_basic_proof(self):
        p, d, proof = self.report()
        self.assertEqual([], verify_basic_report(proof, {1:d}, {'problems':[p]}))

    def test_changed_proposed_answer_invalidates_basic_proof(self):
        p, d, proof = self.report()
        d['proposedAnswerSql'] = 'SELECT id+1 FROM x'
        self.assertTrue(verify_basic_report(proof, {1:d}, {'problems':[p]}))

    def test_changed_sample_invalidates_basic_proof(self):
        p, d, proof = self.report()
        p['sample_output'] = 'Different published output'
        self.assertTrue(verify_basic_report(proof, {1:d}, {'problems':[p]}))

    def test_missing_basic_proof_rejected(self):
        p, d, proof = self.report()
        proof['cases'] = []
        self.assertTrue(verify_basic_report(proof, {1:d}, {'problems':[p]}))

    def test_exact_sample_rejects_extra_result_rows(self):
        result = check_sample('SELECT id FROM x', ['id'], [[1],[2]], [FIELD_TYPE.LONG], '| id |\n| --- |\n| 1 |')
        self.assertFalse(result['passed'])

    def test_partial_sample_is_explicit_and_allows_extra_rows(self):
        result = check_sample('SELECT id FROM x', ['id'], [[2],[1]], [FIELD_TYPE.LONG], '最多 5 行\n| id |\n| --- |\n| 1 |')
        self.assertTrue(result['passed'])
        self.assertEqual('sample-subset', result['comparison'])

    def test_sample_textual_numeric_identifier_stays_exact(self):
        result = check_sample('SELECT code FROM x', ['code'], [['1']], [FIELD_TYPE.VAR_STRING], '| code |\n| --- |\n| 001 |')
        self.assertFalse(result['passed'])


@unittest.skipUnless(os.environ.get('THREE_CASE_INSTALL_MYSQL_TEST') == '1', 'Requires explicit disposable MySQL integration test')
class TransactionTests(unittest.TestCase):
    def setUp(self):
        self.connection = local_connection('wesqltest_sql-mysql-1')
        self.database = 'three_case_install_test_' + uuid.uuid4().hex
        self.directory = tempfile.TemporaryDirectory()
        self.backup = pathlib.Path(self.directory.name) / 'backup.json'
        self.problem, self.design, _ = fixtures()
        with self.connection.cursor() as cursor:
            cursor.execute(f'CREATE DATABASE `{self.database}` CHARACTER SET utf8mb4')
            cursor.execute(f'USE `{self.database}`')
            cursor.execute('CREATE TABLE problem(id BIGINT PRIMARY KEY,title TEXT,description LONGTEXT,init_sql LONGTEXT,answer_sql LONGTEXT,status INT,updated_at DATETIME) ENGINE=InnoDB')
            cursor.execute('CREATE TABLE problem_testcase(id BIGINT AUTO_INCREMENT PRIMARY KEY,problem_id BIGINT,ordinal INT,init_sql LONGTEXT,created_at DATETIME) ENGINE=InnoDB')
            cursor.execute('INSERT INTO problem(id,title,description,init_sql,answer_sql,status) VALUES(%s,%s,%s,%s,%s,%s)',
                           tuple(self.problem[k] for k in ('id','title','description','init_sql','answer_sql','status')))
            cursor.execute('INSERT INTO problem_testcase(problem_id,ordinal,init_sql) VALUES(1,1,%s)', (self.problem['init_sql'],))

    def tearDown(self):
        self.connection.rollback()
        with self.connection.cursor() as cursor:
            cursor.execute('SELECT DATABASE() AS current_db')
            self.assertEqual(self.database, cursor.fetchone()['current_db'])
            cursor.execute(f'DROP DATABASE `{self.database}`')
        self.connection.close()
        self.directory.cleanup()

    def rows(self):
        with self.connection.cursor() as cursor:
            cursor.execute('SELECT ordinal,init_sql FROM problem_testcase ORDER BY ordinal')
            return cursor.fetchall()

    def test_installs_exactly_three_and_preserves_basic_bytes(self):
        install(self.connection, {1:self.design}, {'problems':[self.problem]}, self.backup)
        rows = self.rows()
        self.assertEqual([1,2,3], [r['ordinal'] for r in rows])
        self.assertEqual(self.problem['init_sql'], rows[0]['init_sql'])
        snapshot = json.loads(self.backup.read_text())
        self.assertEqual(1, len(snapshot['testcases']))
        with self.connection.cursor() as cursor:
            cursor.execute('SELECT init_sql FROM problem WHERE id=1')
            self.assertEqual(self.problem['init_sql'], cursor.fetchone()['init_sql'])

    def test_teacher_edit_aborts_before_backup_and_writes(self):
        with self.connection.cursor() as cursor:
            cursor.execute("UPDATE problem SET description='New constraints' WHERE id=1")
        with self.assertRaisesRegex(RuntimeError, 'content changed'):
            install(self.connection, {1:self.design}, {'problems':[self.problem]}, self.backup)
        self.assertFalse(self.backup.exists())
        self.assertEqual(1, len(self.rows()))

    def test_mid_install_failure_rolls_back_testcases_and_reference(self):
        bad = copy.deepcopy(self.design)
        bad['proposedAnswerSql'] = 'SELECT id+2 FROM x'
        bad['cases'][1]['initSql'] = None
        with self.assertRaises(AttributeError):
            install(self.connection, {1:bad}, {'problems':[self.problem]}, self.backup)
        self.assertEqual(1, len(self.rows()))
        with self.connection.cursor() as cursor:
            cursor.execute('SELECT answer_sql FROM problem WHERE id=1')
            self.assertEqual(self.problem['answer_sql'], cursor.fetchone()['answer_sql'])
        self.assertTrue(self.backup.exists())

    def test_refuses_to_overwrite_existing_backup(self):
        self.backup.write_text('Existing backup')
        with self.assertRaises(FileExistsError):
            install(self.connection, {1:self.design}, {'problems':[self.problem]}, self.backup)
        self.assertEqual('Existing backup', self.backup.read_text())
        self.assertEqual(1, len(self.rows()))


if __name__ == '__main__':
    unittest.main()
