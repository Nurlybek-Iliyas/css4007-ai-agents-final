import unittest
from unittest.mock import patch
from datetime import datetime, timezone
from test_agent import Scripted, response
from study_radar.agent import Sources, run_agent, filter_deadline_window, is_help_question

class FinalReadinessTests(unittest.TestCase):
    def test_capability_question_uses_model_without_account_reads(self):
        source=Sources({},datetime(2026,12,20,tzinfo=timezone.utc),demo=True)
        reply=({'status':'completed','output':[{'type':'message','content':[{'type':'output_text','text':'I can check assignments and important mail.'}]}]}, {})
        transport=Scripted([reply])
        with patch.object(source,'execute',side_effect=AssertionError('Account access')):
            result=run_agent('What can you do?',source,'fake','fake',transport,all_courses=True)
        self.assertEqual(result['stop_reason'],'answered_without_sources')
        self.assertTrue(result['answer'])
        self.assertEqual(result['coverage'],[])
        self.assertEqual(transport.payloads[0]['tools'],[])

    def test_mixed_request_cannot_bypass_source_checks(self):
        self.assertFalse(is_help_question('Что ты умеешь? Проверь мои дедлайны'))
        self.assertFalse(is_help_question('What deadlines are due?'))

    def test_help_rejects_unexpected_tool_call(self):
        source=Sources({},datetime(2026,12,20,tzinfo=timezone.utc),demo=True)
        with patch.object(source,'execute',side_effect=AssertionError('Account access')):
            result=run_agent('Что ты умеешь?',source,'fake','fake',Scripted([response('gmail_messages',{})]))
        self.assertFalse(result['finished'])

    def test_deadlines_include_boundary_exclude_past_unknown_and_later(self):
        now=datetime(2026,12,20,tzinfo=timezone.utc)
        rows={f'canvas:1:{i}':{'due_at':date} for i,date in enumerate(['2026-12-23T00:00:00+00:00','2026-12-19T23:00:00+00:00',None,'2026-12-24T00:00:00+00:00'])}
        kept,excluded=filter_deadline_window(list(rows),rows,now,3)
        self.assertEqual(kept,['canvas:1:0'])
        self.assertEqual(len(excluded),3)

    def test_model_cannot_include_later_deadline_in_three_day_answer(self):
        source=Sources({},datetime(2026,12,1,5,tzinfo=timezone.utc),demo=True)
        transport=Scripted([response('canvas_courses',{}),response('canvas_assignments',{'course_id':'101'}),response('finish',{'source_ids':['canvas:101:1','canvas:101:2']})])
        result=run_agent('Какие дедлайны в ближайшие 3 дня?',source,'fake','fake',transport)
        self.assertEqual([r['id'] for r in result['items']],['canvas:101:1'])
        self.assertEqual(len(result['date_excluded']),1)
