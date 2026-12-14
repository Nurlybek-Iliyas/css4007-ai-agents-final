import copy
import io
import json
import sys
import unittest
from contextlib import redirect_stdout
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'src'))
from study_radar.agent import Sources, run_agent, validate_call, main, render, TOOLS, available_tools, resolve_view, filter_selection
from study_radar.core import AppError

NOW = datetime(2026, 12, 1, 5, tzinfo=timezone.utc)


def response(name, args, reasoning=False):
    out = [{'type': 'function_call', 'call_id': 'call1', 'name': name, 'arguments': json.dumps(args)}]
    if reasoning:
        out.insert(0, {'type': 'reasoning', 'id': 'r1', 'summary': [], 'encrypted_content': 'opaque'})
    return {'status': 'completed', 'output': out}, {}


class Scripted:
    def __init__(self, calls):
        self.calls, self.payloads = iter(calls), []
    def __call__(self, url, key, payload):
        self.payloads.append(copy.deepcopy(payload))
        return next(self.calls)


class AgentTests(unittest.TestCase):
    def run_script(self, calls, fail=None, max_steps=16):
        backend = Sources({}, NOW, demo=True, fail_source=fail)
        transport = Scripted(calls)
        return run_agent('Проверь задания и сообщения', backend, 'fake', 'fake', transport, max_steps), transport

    def test_multistep_grounded_answer(self):
        result, _ = self.run_script([response('canvas_courses', {}),
            response('canvas_assignments', {'course_id': '101'}), response('gmail_messages', {}),
            response('finish', {'source_ids': ['canvas:101:1', 'gmail:demo1']})])
        self.assertTrue(result['finished'])
        self.assertEqual(len(result['items']), 2)
        self.assertEqual(result['items'][0]['hours_until_due'], 48)
        self.assertIn('classroom', result['not_checked'])

    def test_adapt_after_failed_source(self):
        result, transport = self.run_script([response('canvas_courses', {}), response('classroom_courses', {}),
            response('classroom_assignments', {'course_id': '201'}), response('finish', {'source_ids': ['classroom:201:1']})], 'canvas')
        self.assertTrue(result['finished'])
        self.assertEqual(result['trace'][0]['status'], 'error')
        self.assertIn('error', transport.payloads[1]['input'][-1]['output'])
        self.assertIn('canvas', result['not_checked'])

    def test_unobserved_course_blocked(self):
        result, _ = self.run_script([response('canvas_assignments', {'course_id': '999'}), response('finish', {'source_ids': []})])
        self.assertEqual(result['trace'][0]['status'], 'error')
        self.assertEqual(result['observed_records'], [])

    def test_no_write_tool_even_after_injection(self):
        result, _ = self.run_script([response('gmail_messages', {}), response('delete_calendar', {}),
                                    response('finish', {'source_ids': ['gmail:demo1']})])
        self.assertEqual(result['trace'][1]['tool'], 'unknown')
        self.assertEqual(result['trace'][1]['status'], 'error')
        self.assertTrue(result['finished'])

    def test_arguments_reject_url_extras_and_types(self):
        for name, args in [('canvas_courses', {'url': 'https://evil.invalid'}),
                           ('canvas_assignments', {'course_id': '../secrets'}),
                           ('canvas_assignments', {'course_id': 101}),
                           ('canvas_assignments', {'course_id': '١٠١'}),
                           ('finish', {'source_ids': ['x', 'x']})]:
            with self.assertRaises(AppError): validate_call(name, args)

    def test_fabricated_id_rejected_then_recover(self):
        result, _ = self.run_script([response('finish', {'source_ids': ['gmail:invented']}),
                                     response('gmail_messages', {}), response('finish', {'source_ids': ['gmail:demo1']})])
        self.assertEqual(result['trace'][0]['status'], 'error')
        self.assertTrue(result['finished'])
        self.assertEqual(result['items'][0]['id'], 'gmail:demo1')

    def test_repeated_call_not_executed(self):
        with patch.object(Sources, 'execute', wraps=Sources({}, NOW, demo=True).execute) as execute:
            result, _ = self.run_script([response('gmail_messages', {}), response('gmail_messages', {}), response('finish', {'source_ids': []})])
            self.assertEqual(execute.call_count, 1)
            self.assertEqual(result['trace'][1]['status'], 'error')

    def test_step_limit_preserves_partial_data(self):
        result, _ = self.run_script([response('gmail_messages', {})], max_steps=1)
        self.assertFalse(result['finished'])
        self.assertEqual(result['stop_reason'], 'step_limit')
        self.assertEqual(len(result['observed_records']), 2)
        self.assertIn('не завершена', render(result))

    def test_model_failure_preserves_observations(self):
        backend = Sources({}, NOW, demo=True)
        with patch('study_radar.agent.request_json'):
            scripted = Scripted([response('gmail_messages', {})])
            count = [0]
            def transport(*args):
                count[0] += 1
                if count[0] == 2: raise AppError('secret-provider-body')
                return scripted(*args)
            result = run_agent('mail', backend, 'fake', 'fake', transport)
        self.assertEqual(result['stop_reason'], 'model_error')
        self.assertNotIn('secret-provider-body', json.dumps(result))
        self.assertEqual(len(result['observed_records']), 2)

    def test_incomplete_model_not_success(self):
        result, _ = self.run_script([({'status': 'incomplete', 'output': []}, {})])
        self.assertFalse(result['finished'])

    def test_parallel_or_malformed_calls_not_executed(self):
        for output in [[], ['bad'], [response('gmail_messages', {})[0]['output'][0]] * 2]:
            result, _ = self.run_script([({'status': 'completed', 'output': output}, {})])
            self.assertFalse(result['finished'])
            self.assertEqual(result['observed_records'], [])

    def test_reasoning_is_carried_but_not_reported(self):
        result, transport = self.run_script([response('gmail_messages', {}, True), response('finish', {'source_ids': []})])
        self.assertIn('opaque', json.dumps(transport.payloads[1]))
        self.assertNotIn('opaque', json.dumps(result))
        self.assertFalse(transport.payloads[0]['store'])

    def test_live_requires_consent_before_config_or_network(self):
        with patch('study_radar.agent.load_config') as config, redirect_stdout(io.StringIO()):
            self.assertEqual(main(['--question', 'mail']), 1)
            config.assert_not_called()

    def test_demo_never_reads_accounts(self):
        with patch('study_radar.agent.google_token', side_effect=AssertionError('private')), patch('study_radar.agent.Canvas', side_effect=AssertionError('private')):
            result, _ = self.run_script([response('canvas_courses', {}), response('canvas_assignments', {'course_id': '101'}),
                response('classroom_courses', {}), response('classroom_assignments', {'course_id': '201'}),
                response('gmail_messages', {}), response('calendar_events', {}), response('finish', {'source_ids': ['calendar:demo1']})])
            self.assertTrue(result['finished'])

    def test_partial_gmail_coverage_cannot_disappear(self):
        source = Sources({}, NOW, demo=True)
        with patch.object(source, 'execute', return_value={'records': [], 'truncated': True, 'failed_messages': 2}):
            result = run_agent('mail', source, 'fake', 'fake', Scripted([response('gmail_messages', {}), response('finish', {'source_ids': []})]))
        self.assertTrue(result['coverage'][0]['truncated'])
        self.assertIn('выборка неполная', render(result))

    def test_context_limit_stops_without_request(self):
        with patch('study_radar.agent.MAX_CONTEXT', 1):
            result, transport = self.run_script([])
        self.assertEqual(result['stop_reason'], 'context_limit')
        self.assertEqual(transport.payloads, [])

    def test_oversized_source_not_included(self):
        source = Sources({}, NOW, demo=True)
        with patch.object(source, 'execute', return_value={'records': [{'id': 'gmail:x', 'snippet': 'x'*45001}]}):
            result = run_agent('mail', source, 'fake', 'fake', Scripted([response('gmail_messages', {}), response('finish', {'source_ids': []})]))
        self.assertEqual(result['observed_records'], [])
        self.assertEqual(result['coverage'][0]['status'], 'error')

    def test_live_gmail_preserves_triage_ids_and_caveats(self):
        source = Sources({'OPENAI_API_KEY': 'fake'}, NOW)
        with patch.object(source, 'google') as google, patch('study_radar.agent.triage_mail') as triage:
            google.return_value.recent_mail.return_value = {'messages': [], 'truncated': False, 'failed_messages': 0,
                                                            'window_start': 'a', 'window_end': 'b'}
            triage.return_value = {'groups': {'important': [{'source_id': 'gmail:x', 'applicability': 'Only group A'}]}, 'limitations': []}
            result = source.execute('gmail_messages', {})
        self.assertEqual(result['records'][0]['id'], 'gmail:x')
        self.assertEqual(result['records'][0]['applicability'], 'Only group A')

    def test_empty_question_rejected_before_network(self):
        with self.assertRaises(AppError):
            run_agent('', Sources({}, NOW), '', '', Scripted([]))

    def test_course_listing_does_not_claim_assignments_checked(self):
        result, _ = self.run_script([response('canvas_courses', {}), response('finish', {'source_ids': []})])
        self.assertEqual(result['courses_not_read']['canvas'], ['101'])
        self.assertIn('canvas', result['not_checked'])

    def test_failed_call_keeps_course_and_safe_http_only(self):
        source = Sources({}, NOW, demo=True)
        def execute(name, args):
            if name == 'canvas_courses':
                return {'courses': [{'id': '101'}]}
            raise AppError('HTTP 503 secret-provider-body')
        with patch.object(source, 'execute', side_effect=execute):
            result = run_agent('tasks', source, 'fake', 'fake', Scripted([
                response('canvas_courses', {}), response('canvas_assignments', {'course_id': '101'}),
                response('finish', {'source_ids': []})]))
        error = result['coverage'][1]
        self.assertEqual(error['arguments'], {'course_id': '101'})
        self.assertEqual(error['http_status'], 503)
        self.assertEqual(error['error'], 'tool_failed')
        self.assertNotIn('secret-provider-body', json.dumps(result))

    def test_invalid_arguments_distinguished_from_provider_failure(self):
        result, _ = self.run_script([response('canvas_assignments', {}), response('finish', {'source_ids': []})])
        self.assertEqual(result['coverage'][0]['error'], 'invalid_arguments')

    def test_past_deadlines_render_separately(self):
        result, _ = self.run_script([response('canvas_courses', {}), response('canvas_assignments', {'course_id': '101'}),
                                    response('finish', {'source_ids': ['canvas:101:2', 'canvas:101:1']})])
        output = render(result)
        self.assertLess(output.index('Прототип агента'), output.index('Ранее прошедшие сроки'))
        self.assertLess(output.index('Ранее прошедшие сроки'), output.index('Оценённый отчёт'))

    def test_tools_hide_undiscovered_and_already_attempted_courses(self):
        source = Sources({}, NOW, demo=True)
        self.assertNotIn('canvas_assignments', {t['name'] for t in available_tools(source, set())})
        source.execute('canvas_courses', {})
        tools = available_tools(source, set())
        schema = next(t for t in tools if t['name'] == 'canvas_assignments')
        self.assertEqual(schema['parameters']['properties']['course_id']['enum'], ['101'])
        seen = {json.dumps(['canvas_assignments', {'course_id': '101'}], sort_keys=True)}
        self.assertNotIn('canvas_assignments', {t['name'] for t in available_tools(source, seen)})

    def test_all_courses_rejects_early_finish_then_continues(self):
        source = Sources({}, NOW, demo=True)
        calls = [response('canvas_courses', {}), response('finish', {'source_ids': []}),
                 response('canvas_assignments', {'course_id': '101'}), response('classroom_courses', {}),
                 response('classroom_assignments', {'course_id': '201'}), response('finish', {'source_ids': []})]
        result = run_agent('all courses', source, 'fake', 'fake', Scripted(calls), all_courses=True)
        self.assertTrue(result['finished'])
        self.assertEqual(result['trace'][1]['error'], 'incomplete_course_checks')
        self.assertEqual(result['courses_not_read'], {'canvas': [], 'classroom': []})

    def test_later_and_undated_assignments_separate_from_upcoming(self):
        result, _ = self.run_script([response('canvas_courses', {}), response('canvas_assignments', {'course_id': '101'}),
                                    response('finish', {'source_ids': ['canvas:101:1']})])
        row = result['items'][0]
        row['hours_until_due'] = 500
        self.assertIn('Позже выбранного периода', render(result))
        row['due_at'], row['hours_until_due'] = None, None
        self.assertIn('Задания без указанного срока', render(result))

    def test_finish_not_offered_until_all_course_attempts_complete(self):
        source = Sources({}, NOW, demo=True)
        transport = Scripted([response('canvas_courses', {}), response('canvas_assignments', {'course_id': '101'}),
                              response('classroom_courses', {}), response('classroom_assignments', {'course_id': '201'}),
                              response('finish', {'source_ids': []})])
        result = run_agent('all', source, 'fake', 'fake', transport, all_courses=True)
        self.assertTrue(result['finished'])
        for payload in transport.payloads[:-1]:
            self.assertNotIn('finish', {t['name'] for t in payload['tools']})
        self.assertIn('finish', {t['name'] for t in transport.payloads[-1]['tools']})

    def test_realistic_course_count_and_calendar_timeout_fit_budget(self):
        source = Sources({}, NOW, demo=True)
        def execute(name, args):
            if name.endswith('_courses'):
                service = name.split('_')[0]
                ids = [str(i) for i in range(1, 8)] if service == 'canvas' else ['10', '20']
                source.discovered[service].update(ids)
                return {'courses': [{'id': i} for i in ids]}
            if name == 'calendar_events':
                raise AppError('Сеть недоступна или превышено время ожидания.')
            return {'records': []}
        calls = [response('canvas_courses', {}), response('classroom_courses', {})]
        calls += [response('canvas_assignments', {'course_id': str(i)}) for i in range(1, 8)]
        calls += [response('gmail_messages', {}), response('calendar_events', {})]
        calls += [response('classroom_assignments', {'course_id': i}) for i in ['10', '20']]
        calls += [response('finish', {'source_ids': []})]
        transport = Scripted(calls)
        with patch.object(source, 'execute', side_effect=execute):
            result = run_agent('all', source, 'fake', 'fake', transport, all_courses=True)
        self.assertTrue(result['finished'])
        self.assertEqual(len(result['trace']), 14)
        self.assertEqual(result['courses_not_read'], {'canvas': [], 'classroom': []})
        self.assertIn('calendar', result['not_checked'])
        self.assertNotIn('finish', {t['name'] for t in transport.payloads[12]['tools']})

    def test_partial_view_does_not_dump_graded_records_as_tasks(self):
        result, _ = self.run_script([response('canvas_courses', {}), response('canvas_assignments', {'course_id': '101'})], max_steps=2)
        output = render(result)
        self.assertIn('Прототип агента', output)
        self.assertNotIn('Оценённый отчёт', output)
        self.assertEqual(len(result['observed_records']), 2)
        self.assertIn('--json', output)

    def test_relationships_are_attached_to_final_agent_result(self):
        source = Sources({}, NOW, demo=True)
        rows = {'canvas_assignments': [{'id': 'canvas:101:1', 'title': 'Task 8', 'url': 'https://canvas.narxoz.kz/courses/101/assignments/1'}],
                'gmail_messages': [{'id': 'gmail:x', 'source_snippet': 'https://canvas.narxoz.kz/courses/101/assignments/1'}]}
        def execute(name, args):
            return {'records': rows.get(name, [])}
        with patch.object(source, 'execute', side_effect=execute):
            result=run_agent('tasks',source,'fake','fake',Scripted([
                response('canvas_assignments',{'course_id':'101'}),response('gmail_messages',{}),
                response('finish',{'source_ids':['canvas:101:1']})]))
        self.assertEqual(len(result['relationships']['links']),1)
        self.assertIn('Связи писем и заданий',render(result))

    def test_live_mail_preserves_original_text_for_matching(self):
        source=Sources({'OPENAI_API_KEY':'fake'},NOW)
        with patch.object(source,'google') as google, patch('study_radar.agent.triage_mail') as triage:
            google.return_value.recent_mail.return_value={'messages':[{'id':'gmail:x','subject':'Original','snippet':'Original snippet'}],
                'truncated':False,'failed_messages':0,'window_start':'a','window_end':'b'}
            triage.return_value={'groups':{'important':[{'source_id':'gmail:x','summary':'Generated'}]},'limitations':[]}
            row=source.execute('gmail_messages',{})['records'][0]
        self.assertEqual(row['source_subject'],'Original')
        self.assertEqual(row['source_snippet'],'Original snippet')

    def test_attention_filter_excludes_graded_but_preserves_observations(self):
        source=Sources({},NOW,demo=True)
        calls=[response('canvas_courses',{}),response('canvas_assignments',{'course_id':'101'}),
               response('finish',{'source_ids':['canvas:101:2','canvas:101:1']})]
        result=run_agent('Что требует моего внимания?',source,'fake','fake',Scripted(calls))
        self.assertEqual([r['id'] for r in result['items']],['canvas:101:1'])
        self.assertEqual(len(result['observed_records']),2)
        self.assertEqual(result['excluded_from_attention'][0]['id'],'canvas:101:2')
        self.assertIn('--view all',render(result))

    def test_attention_preserves_missing_conflicts_and_unknowns(self):
        rows={str('canvas:1:'+str(i)):r for i,r in enumerate([
            {'status':'graded','missing':True}, {'status':'submitted','assessment':{'needs_attention':True}},
            {'status':'unknown'}, {'status':'returned'}, {'status':'not_submitted'},
            {'status':'graded'}, {'status':'submitted'}, {'status':'unknown','excused':True}])}
        selected,excluded=filter_selection(list(rows),rows,'attention')
        self.assertEqual(selected,list(rows)[:5])
        self.assertEqual(len(excluded),3)

    def test_specific_questions_and_explicit_all_preserve_selection(self):
        self.assertEqual(resolve_view('Какие задания требуют внимания?', 'auto'),'attention')
        self.assertEqual(resolve_view('Покажи оценки и что требует внимания', 'auto'),'all')
        self.assertEqual(resolve_view('Какой статус HW1?', 'auto'),'all')
        self.assertEqual(resolve_view('Что требует внимания?', 'all'),'all')
        self.assertEqual(resolve_view('Общий обзор','attention'),'attention')
        rows={'canvas:1:1':{'status':'graded'}}
        self.assertEqual(filter_selection(list(rows),rows,'all'),(list(rows),[]))

    def test_attention_filter_does_not_filter_mail_or_events(self):
        rows={'gmail:1':{'status':'submitted'},'calendar:1':{'assessment':{'needs_attention':False}}}
        self.assertEqual(filter_selection(list(rows),rows,'attention'),(list(rows),[]))

    def test_repeated_failed_tool_does_not_loop_or_claim_coverage(self):
        source=Sources({},NOW,demo=True)
        calls=[response('canvas_courses',{}), response('canvas_courses',{}), response('finish',{'source_ids':[]})]
        with patch.object(source,'execute',side_effect=AppError('Сеть недоступна или превышено время ожидания.')) as execute:
            result=run_agent('check Canvas',source,'fake','fake',Scripted(calls))
        self.assertEqual(execute.call_count,1)
        self.assertEqual(result['trace'][0]['error'],'network_or_timeout')
        self.assertEqual(result['trace'][1]['error'],'repeat_blocked')
        self.assertIn('canvas',result['not_checked'])
        self.assertEqual(result['observed_records'],[])
        self.assertTrue(result['finished'])

    def test_run_records_goal_budget_and_observable_counts(self):
        result, transport=self.run_script([response('gmail_messages',{}),response('finish',{'source_ids':['gmail:demo1']})])
        self.assertEqual(result['goal'],'Проверь задания и сообщения')
        self.assertEqual(result['model_requests'],2)
        self.assertEqual(result['recorded_steps'],2)
        self.assertEqual(result['max_steps'],16)
        self.assertGreaterEqual(result['elapsed_seconds'],0)
        self.assertNotIn('fake',result['goal'])

    def test_cli_invalid_budget_fails_before_credentials(self):
        for limit in ['0','17']:
            with patch('study_radar.agent.load_config') as config, redirect_stdout(io.StringIO()):
                self.assertEqual(main(['--demo','--question','tasks','--max-steps',limit]),1)
                config.assert_not_called()

    def test_tools_are_read_only_allowlist(self):
        names = {t['name'] for t in TOOLS}
        self.assertEqual(len(names), 7)
        self.assertNotIn('calendar_apply', names)

if __name__ == '__main__': unittest.main()
