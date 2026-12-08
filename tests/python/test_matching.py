import copy
import json
import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'src'))
from study_radar.matching import relate_records, canonical_assignment_url

ROOT = Path(__file__).resolve().parents[2]


class MatchingTests(unittest.TestCase):
    def test_twelve_authored_scenarios(self):
        fixture = json.loads((ROOT/'data/fixtures/matching-demo.json').read_text())
        for case in fixture['cases']:
            with self.subTest(case=case['name']):
                before = copy.deepcopy(case['records'])
                result = relate_records(case['records'])
                actual = [{k:r[k] for k in ['assignment_id','basis','ambiguous']} for r in result['links']]
                self.assertEqual(actual, case['expected'])
                self.assertEqual(case['records'], before)
                self.assertEqual(result['automatic_merges'], 0)
                self.assertTrue(all(r['requires_review'] for r in result['links']))

    def test_url_permissions_and_exact_host(self):
        for value in ['http://canvas.narxoz.kz/courses/1/assignments/2',
                      'https://user@canvas.narxoz.kz/courses/1/assignments/2',
                      'https://canvas.narxoz.kz:444/courses/1/assignments/2',
                      'https://canvas.narxoz.kz/courses/1/assignments/2/other',
                      'https://evil.invalid/courses/1/assignments/2', None]:
            self.assertIsNone(canonical_assignment_url(value))

    def test_limit_reports_partial_links(self):
        fixture=json.loads((ROOT/'data/fixtures/matching-demo.json').read_text())
        result=relate_records(fixture['cases'][-1]['records'],max_links=1)
        self.assertEqual(len(result['links']),1)
        self.assertTrue(result['truncated'])

    def test_generated_text_cannot_create_relationship(self):
        rows=[{'id':'canvas:1:2','title':'Task 8','url':'https://canvas.narxoz.kz/courses/1/assignments/2'},
              {'id':'gmail:x','summary':'Task 8','reason':'Task 8','action':'Task 8','evidence':'Task 8'}]
        self.assertEqual(relate_records(rows)['links'],[])

    def test_link_never_overwrites_conflicting_status(self):
        rows=[{'id':'canvas:1:2','title':'Task 8','url':'https://canvas.narxoz.kz/courses/1/assignments/2','status':'submitted'},
              {'id':'gmail:x','source_snippet':'Not submitted: https://canvas.narxoz.kz/courses/1/assignments/2'}]
        result=relate_records(rows)
        self.assertEqual(len(result['links']),1)
        self.assertEqual(rows[0]['status'],'submitted')
        self.assertNotIn('status',result['links'][0])

if __name__=='__main__':unittest.main()
