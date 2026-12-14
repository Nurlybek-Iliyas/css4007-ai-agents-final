import importlib.util
import json
import sys
import io
import unittest
from types import SimpleNamespace
from unittest.mock import Mock
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('study_radar_web', ROOT / 'study_radar_web.py')
web = importlib.util.module_from_spec(spec)
spec.loader.exec_module(web)


class WebTests(unittest.TestCase):
    def test_live_data_requires_explicit_consent_before_loading_config(self):
        data = {'question': 'This week?', 'demo': False, 'consent': False,
                'all_courses': True, 'view': 'attention', 'mode': 'agent'}
        with patch.object(web, 'load_config') as load:
            with self.assertRaisesRegex(web.AppError, 'Confirm private-data'):
                web.build_result(data)
            load.assert_not_called()

    def test_mail_window_and_zero_groups(self):
        data = {'question': 'Какие письма за последние 2 дня?', 'demo': False,
                'consent': True, 'all_courses': False, 'view': 'attention', 'mode': 'mail'}
        messages = [{'id': 'gmail:1', 'subject': 'Deadline', 'snippet': 'Task due soon'}]
        mail = {'messages': messages, 'truncated': False, 'failed_messages': 0}
        triage = {'groups': {'critical': [], 'important': [dict(source_id='gmail:1',
                    subject='Deadline', summary='Submit work')], 'informational': [],
                    'uncertain': [], 'excluded': []}}
        with patch.object(web, 'load_config', return_value={'OPENAI_API_KEY': 'test'}), \
             patch.object(web.Sources, 'google') as google, \
             patch.object(web, 'triage_mail', return_value=triage):
            google.return_value.recent_mail.return_value = mail
            result = web.build_result(data)
            self.assertEqual(result['mail_days'], 2)
            self.assertEqual(result['mail_counts']['critical'], 0)
            self.assertEqual(result['mail_counts']['important'], 1)
            self.assertEqual(result['mail_counts']['informational'], 0)
            self.assertTrue(result['mail_complete'])
            google.return_value.recent_mail.assert_called_once()
            self.assertEqual(google.return_value.recent_mail.call_args.kwargs['limit'], 50)

    def test_six_days_are_used(self):
        data = {'question': 'Проверь 6 дней', 'demo': True, 'consent': False,
                'all_courses': False, 'view': 'attention', 'mode': 'mail'}
        with patch.object(web, 'load_config', return_value={'OPENAI_API_KEY': 'test'}), \
             patch.object(web, 'mail_report', return_value={'mail_days': 6}) as report:
            self.assertEqual(web.build_result(data)['mail_days'], 6)
            self.assertEqual(report.call_args.args[2], 6)

    def test_deadline_question_uses_three_days_for_all_sources(self):
        data = {'question': 'Какие дедлайны в ближайшие 3 дня?', 'demo': True,
                'consent': False, 'all_courses': True, 'view': 'attention', 'mode': 'agent'}
        with patch.object(web, 'load_config', return_value={'OPENAI_API_KEY': 'test'}), \
             patch.object(web, 'Sources') as sources, \
             patch.object(web, 'run_agent', return_value={'observed_records': [], 'items': []}):
            web.build_result(data)
            self.assertEqual(sources.call_args.kwargs['days'], 3)
            self.assertEqual(sources.call_args.kwargs['mail_days'], 3)

    def test_local_page_and_agent_post(self):
        handler = object.__new__(web.Handler)
        handler.server = SimpleNamespace(server_port=8765)
        handler.wfile = io.BytesIO()
        handler.send_response = Mock()
        handler.send_header = Mock()
        handler.end_headers = Mock()
        handler.path = '/'
        handler.do_GET()
        handler.send_response.assert_called_with(200)
        self.assertIn(b'StudyRadar', handler.wfile.getvalue())

        data = json.dumps({'question': 'This week?', 'demo': True, 'consent': False,
                           'all_courses': True, 'view': 'attention', 'mode': 'agent'}).encode()
        handler.path = '/api/agent'
        handler.headers = {'Content-Type': 'application/json',
                           'Content-Length': str(len(data)),
                           'Origin': 'http://127.0.0.1:8765'}
        handler.rfile = io.BytesIO(data)
        handler.wfile = io.BytesIO()
        with patch.object(web, 'build_result', return_value={'finished': True, 'items': []}):
            handler.do_POST()
        handler.send_response.assert_called_with(200)
        self.assertTrue(json.loads(handler.wfile.getvalue())['finished'])

        handler.headers['Origin'] = 'https://untrusted.example'
        handler.send_response.reset_mock()
        handler.do_POST()
        handler.send_response.assert_called_with(403)


if __name__ == '__main__':
    unittest.main()
