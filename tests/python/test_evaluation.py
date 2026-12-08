import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'src'))
from study_radar.evaluation import score_mail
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

    def test_empty_denominators_are_unknown_not_perfect(self):
        score=score_mail({}, {'groups':{}})
        self.assertIsNone(score['priority_accuracy'])
        self.assertIsNone(score['important_or_critical_recall'])
        self.assertIsNone(score['important_or_critical_precision'])

if __name__=='__main__':unittest.main()
