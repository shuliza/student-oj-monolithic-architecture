"""Regression checks for locked installer edit protection; no database writes."""
import unittest
from unittest.mock import MagicMock, patch

from install_three_case_testcases import install, reviewed_sample


class InstallerEditProtectionTests(unittest.TestCase):
    def setUp(self):
        self.source = {'id': 1, 'title': '题目', 'description': '旧说明', 'init_sql': 'basic',
                       'answer_sql': 'SELECT 1', 'status': 1, 'sample_output': '旧样例'}
        self.design = {'proposedAnswerSql': 'SELECT 2',
                       'reviewedBasicExpected': {'columns': ['result'], 'rows': [[2]]},
                       'cases': [{'initSql': 'edge1'}, {'initSql': 'edge2'}]}

    def connection(self, live):
        connection = MagicMock()
        cursor = connection.cursor.return_value.__enter__.return_value
        cursor.fetchall.side_effect = [[live], []]
        cursor.rowcount = 3
        return connection, cursor

    def run_install(self, live, metadata=None):
        connection, cursor = self.connection(live)
        with patch('install_three_case_testcases.snapshot') as snapshot:
            install(connection, {1: self.design}, {'problems': [self.source]}, None, metadata)
            snapshot.assert_called_once()
        connection.commit.assert_called_once()
        return cursor

    def test_teacher_sample_edit_rejects_before_backup_or_any_update(self):
        connection, cursor = self.connection(dict(self.source, sample_output='教师刚刚修改'))
        with patch('install_three_case_testcases.snapshot') as snapshot:
            with self.assertRaisesRegex(RuntimeError, 'sample_output was independently edited'):
                install(connection, {1: self.design}, {'problems': [self.source]}, None)
            snapshot.assert_not_called()
        connection.rollback.assert_called_once()
        connection.commit.assert_not_called()
        self.assertFalse(any(call.args[0].startswith('UPDATE') for call in cursor.execute.call_args_list))

    def test_exact_reviewed_reference_and_sample_allow_repeat_install(self):
        self.run_install(dict(self.source, answer_sql='SELECT 2', sample_output=reviewed_sample(self.design)))

    def test_unrelated_teacher_reference_edit_rejects(self):
        connection, _ = self.connection(dict(self.source, answer_sql='SELECT 9'))
        with patch('install_three_case_testcases.snapshot') as snapshot:
            with self.assertRaisesRegex(RuntimeError, 'Live problem content changed'):
                install(connection, {1: self.design}, {'problems': [self.source]}, None)
            snapshot.assert_not_called()
        connection.rollback.assert_called_once()

    def test_explicit_metadata_review_accepts_before_then_after(self):
        old = dict(self.source)
        self.source['description'] = '已审核说明'
        review = {'1': {'description': {'before': '旧说明', 'after': '已审核说明'}}}
        self.run_install(old, review)
        self.run_install(dict(self.source, answer_sql='SELECT 2'), review)


if __name__ == '__main__':
    unittest.main()
