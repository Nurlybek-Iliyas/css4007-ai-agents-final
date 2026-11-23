import copy
import sys
import tempfile
import unittest
from pathlib import Path
from datetime import datetime, timedelta, timezone
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'src'))
from study_radar.core import AppError
from study_radar.calendar_flow import (parse_invitation, make_plan, decision, apply_plan,
                                      check_confirmation, digest, Calendar, save_plan, main, same_reminders)
NOW=datetime(2026,11,23,4,tzinfo=timezone.utc)
MAIL={'id':'gmail:test123','subject':'Приглашение: Exam Prep - ср, 25 нояб 2026 7PM - 10PM (GMT+5)','snippet':''}

class FakeCalendar:
    def __init__(self, events=None):
        self.rows=events or [];self.writes=[]
    def primary(self): return 'student@example.invalid'
    def events(self,cid,now): return copy.deepcopy(self.rows)
    def create_verified(self,cid,event):
        self.writes.append(event);self.rows.append(event)
        return {'id':event['id'],'verified':True}

class CalendarTests(unittest.TestCase):
    def plan(self, existing=None):
        return make_plan([MAIL],'student@example.invalid',existing or [],NOW,{})

    def test_exact_invitation_time_and_offset(self):
        row,reason=parse_invitation(MAIL,NOW)
        self.assertIsNone(reason)
        self.assertEqual(row['event']['start']['dateTime'],'2026-11-25T19:00:00+05:00')
        self.assertEqual(row['event']['end']['dateTime'],'2026-11-25T22:00:00+05:00')
        self.assertNotIn('attendees',row['event'])

    def test_missing_timezone_relative_or_invalid_date_skipped(self):
        for subject in ['Задание завтра',MAIL['subject'].replace(' (GMT+5)',''),
                        MAIL['subject'].replace('25 нояб','31 нояб'),
                        MAIL['subject'].replace('GMT+5','GMT+99')]:
            self.assertIsNone(parse_invitation(dict(MAIL,subject=subject),NOW)[0])

    def test_past_and_overnight_are_not_invented(self):
        self.assertIsNone(parse_invitation(MAIL,NOW+timedelta(days=4))[0])
        self.assertIsNone(parse_invitation(dict(MAIL,subject=MAIL['subject'].replace('10PM','6PM')),NOW)[0])

    def test_subgroup_condition_is_not_calendar_ready(self):
        self.assertIsNone(parse_invitation(dict(MAIL,snippet='Только если заполнил таблицу'),NOW)[0])

    def test_venue_condition_is_preserved_not_confused_with_audience(self):
        venue = '(At lesson venue, if not during the lesson time, at openspace)'
        row, reason = parse_invitation(dict(MAIL, snippet=venue), NOW)
        self.assertIsNone(reason)
        self.assertEqual(row['event']['location'], venue[1:-1])

    def test_venue_exception_does_not_remove_actual_audience_condition(self):
        snippet = '(At lesson venue, if not during the lesson time, at openspace) Only if registered.'
        self.assertIsNone(parse_invitation(dict(MAIL, snippet=snippet), NOW)[0])

    def test_duplicate_and_possible_move(self):
        candidate=parse_invitation(MAIL,NOW)[0]
        existing=copy.deepcopy(candidate['event'])
        self.assertEqual(decision(candidate,[existing]),'duplicate')
        existing['start']['dateTime']='2026-11-25T20:00:00+05:00'
        self.assertEqual(decision(candidate,[existing]),'possible_change')

    def test_exact_duplicate_wins_over_older_same_title(self):
        candidate = parse_invitation(MAIL, NOW)[0]
        old = copy.deepcopy(candidate['event'])
        old['id'] = 'old'
        old.pop('extendedProperties')
        old['start']['dateTime'] = '2026-11-18T19:00:00+05:00'
        old['end']['dateTime'] = '2026-11-18T22:00:00+05:00'
        for events in [[old, candidate['event']], [candidate['event'], old]]:
            self.assertEqual(decision(candidate, events), 'duplicate')

    def test_other_title_overlap(self):
        candidate=parse_invitation(MAIL,NOW)[0]
        other=copy.deepcopy(candidate['event']);other['id']='other';other['summary']='Other';other.pop('extendedProperties')
        self.assertEqual(decision(candidate,[other]),'conflict')

    def test_repeated_mail_does_not_duplicate_plan(self):
        plan=make_plan([MAIL,dict(MAIL,id='gmail:another')],'x',[],NOW,{})
        self.assertEqual([r['decision'] for r in plan['rows']],['create','duplicate'])

    def test_confirmation_required_before_any_remote_call(self):
        with patch.object(FakeCalendar,'primary',side_effect=AssertionError('network')):
            with self.assertRaises(AppError): apply_plan(self.plan(),None,FakeCalendar(),lambda sid: MAIL,NOW)

    def test_tamper_and_expiry_and_demo_rejected(self):
        plan=self.plan();code=digest(plan)
        changed=copy.deepcopy(plan);changed['rows'][0]['event']['summary']='Tampered'
        with self.assertRaises(AppError): check_confirmation(changed,code,NOW)
        with self.assertRaises(AppError): check_confirmation(plan,code,NOW+timedelta(hours=2))
        plan['demo']=True
        with self.assertRaises(AppError): check_confirmation(plan,digest(plan),NOW)

    def test_wrong_account_blocks_write(self):
        plan=self.plan();calendar=FakeCalendar();calendar.primary=lambda:'other'
        with self.assertRaises(AppError): apply_plan(plan,digest(plan),calendar,lambda sid:MAIL,NOW)
        self.assertEqual(calendar.writes,[])

    def test_changed_source_blocks_write(self):
        plan=self.plan();calendar=FakeCalendar()
        with self.assertRaises(AppError):
            apply_plan(plan,digest(plan),calendar,lambda sid:dict(MAIL,snippet='changed'),NOW)
        self.assertEqual(calendar.writes,[])

    def test_new_conflict_blocks_write(self):
        plan=self.plan();other=copy.deepcopy(plan['rows'][0]['event']);other['summary']='Other';other['id']='other';other.pop('extendedProperties')
        calendar=FakeCalendar([other])
        with self.assertRaises(AppError): apply_plan(plan,digest(plan),calendar,lambda sid:MAIL,NOW)
        self.assertEqual(calendar.writes,[])

    def test_apply_and_repeat_idempotent(self):
        plan=self.plan();calendar=FakeCalendar()
        first=apply_plan(plan,digest(plan),calendar,lambda sid:MAIL,NOW)
        second=apply_plan(plan,digest(plan),calendar,lambda sid:MAIL,NOW)
        self.assertEqual(first[0]['status'],'created')
        self.assertEqual(second[0]['status'],'already_exists')
        self.assertEqual(len(calendar.writes),1)

    def test_google_omitted_empty_reminders_are_equivalent(self):
        self.assertTrue(same_reminders({'useDefault': False}, {'useDefault': False, 'overrides': []}))
        self.assertFalse(same_reminders({'useDefault': True}, {'useDefault': False, 'overrides': []}))
        self.assertFalse(same_reminders({'useDefault': False, 'overrides': [{'method': 'popup', 'minutes': 30}]},
                                       {'useDefault': False, 'overrides': []}))

    def test_readback_verifies_fields(self):
        event=parse_invitation(MAIL,NOW)[0]['event'];calls=[]
        def transport(url,token,payload=None):
            calls.append((url,payload));return copy.deepcopy(event),{}
        self.assertTrue(Calendar('fake',transport).create_verified('test',event)['verified'])
        self.assertIn('sendUpdates=none',calls[0][0]);self.assertIsNone(calls[1][1])
        def wrong(url,token,payload=None): return dict(event,summary='Changed'),{}
        with self.assertRaises(AppError): Calendar('fake',wrong).create_verified('test',event)

    def test_failed_write_not_claimed_success(self):
        event=parse_invitation(MAIL,NOW)[0]['event']
        def failure(*args): raise AppError('secret raw body')
        with self.assertRaises(AppError) as caught: Calendar('fake',failure).create_verified('test',event)
        self.assertNotIn('secret',str(caught.exception))

    def test_private_plan_permissions(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'plan.json';save_plan(path,self.plan())
            self.assertEqual(path.stat().st_mode & 0o777,0o600)

    def test_demo_and_missing_confirm_do_not_access_google(self):
        with patch('study_radar.calendar_flow.google_token',side_effect=AssertionError('network')),patch('builtins.print'):
            self.assertEqual(main('calendar-plan',['--demo']),0)
            self.assertEqual(main('calendar-apply',[]),1)

if __name__=='__main__': unittest.main()
