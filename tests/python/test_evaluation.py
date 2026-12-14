import sys
import copy
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'src'))
from study_radar.evaluation import score_mail, score_agent
from study_radar.core import AppError

class EvaluationTests(unittest.TestCase):
    def test_missed_important_and_promoted_ad_are_visible(self):
        expected={'a':{'priority':'critical'},'b':{'priority':'important'},'c':{'priority':'excluded'}}
        actual={'groups':{'any':[{'source_id':'a','priority':'important'}, {'source_id':'b','priority':'informational'}, {'source_id':'c','priority':'important'}]}}
        score=score_mail(expected,actual)
        self.assertEqual(score['priority_matches'],0)
        self.assertEqual(score['important_or_critical_recall'],0.5)
        self.assertEqual(score['important_or_critical_precision'],0.5)
        self.assertEqual(score['ads_promoted_to_important_or_critical'],1)
        self.assertEqual(len(score['mismatches']),3)

    def test_missing_duplicate_or_unknown_ids_fail_evaluation(self):
        for rows in [[],[{'source_id':'b','priority':'important'}],[{'source_id':'a','priority':'important'}]*2]:
            with self.assertRaises(AppError):score_mail({'a':{'priority':'important'}},{'groups':{'x':rows}})

    def test_audience_errors_are_not_hidden_by_priority_match(self):
        score=score_mail({'a':{'priority':'important','audience':'conditional'}},
                         {'groups':{'x':[{'source_id':'a','priority':'important','audience':'general'}]}})
        self.assertEqual(score['priority_matches'],1)
        self.assertEqual(len(score['mismatches']),1)

    def test_agent_scoring_catches_false_completion_and_missing_selection(self):
        case={'question':'mail','required_tools':['gmail_messages'],'required_ids':['gmail:1'],
              'forbidden_ids':['gmail:ad'],'expected_unchecked':['canvas'],'allowed_errors':[]}
        result={'goal':'mail','finished':True,'stop_reason':'finished','model_requests':2,'max_steps':16,
                'trace':[{'tool':'gmail_messages','status':'ok'}],'items':[{'id':'gmail:1'}],
                'not_checked':['canvas'],'courses_not_read':{}}
        self.assertTrue(score_agent(case,result)['passed'])
        broken=copy.deepcopy(result);broken['items']=[];broken['finished']=False
        score=score_agent(case,broken)
        self.assertFalse(score['checks']['finished'])
        self.assertFalse(score['checks']['required_records_selected'])

    def test_agent_scoring_detects_scope_and_budget_violations(self):
        case={'question':'mail','required_tools':['gmail_messages'],'allowed_tools':['gmail_messages','finish'],
              'required_ids':[],'forbidden_ids':[],'expected_unchecked':[],'allowed_errors':[]}
        result={'goal':'mail','finished':True,'stop_reason':'finished','model_requests':17,'max_steps':16,
                'trace':[{'tool':'gmail_messages','status':'ok'},{'tool':'calendar_events','status':'ok'}],
                'items':[],'not_checked':[],'courses_not_read':{}}
        score=score_agent(case,result)
        self.assertFalse(score['checks']['within_budget'])
        self.assertFalse(score['checks']['respects_source_scope'])

    def test_empty_denominators_are_unknown_not_perfect(self):
        score=score_mail({}, {'groups':{}})
        self.assertIsNone(score['priority_accuracy'])
        self.assertIsNone(score['important_or_critical_recall'])
        self.assertIsNone(score['important_or_critical_precision'])

if __name__=='__main__':unittest.main()
