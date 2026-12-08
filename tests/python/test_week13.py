import copy
import json
import sys
import unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'src'))
from study_radar.core import AppError
from study_radar.mail_triage import validate_triage, triage_mail, temporal_hint, quote_match, materialize_evidence, nonconditional_metadata
from study_radar.week13 import main, render

MESSAGES = [{'id': 'gmail:abc', 'subject': 'Практика', 'snippet': 'Подпишите договор до пятницы.', 'received_at': '2026-11-23T03:00:00+00:00'}]
ITEM = {'source_id': 'gmail:abc', 'priority': 'important', 'kind': 'task', 'summary': 'Договор на практику',
        'reason': 'Нужна подпись', 'action': 'Подписать договор', 'evidence': 'Подпишите договор',
        'date_quote': 'до пятницы', 'date_kind': 'deadline', 'audience': 'general', 'condition_quote': None}

class MailTests(unittest.TestCase):
    def validate(self, **changes):
        return validate_triage({'items': [dict(ITEM, **changes)]}, MESSAGES)

    def test_optional_same_day_event_cannot_stay_critical(self):
        messages = [dict(MESSAGES[0], subject='Приглашение', snippet='Сегодня в 12:00 встреча клуба письма.')]
        item = dict(ITEM, kind='event', priority='critical', evidence=messages[0]['snippet'],
                    date_quote='Сегодня в 12:00', date_kind='event')
        result = validate_triage({'items': [item]}, messages, '2026-11-23T05:00:00+00:00')
        self.assertEqual(result['counts']['critical'], 0)
        self.assertIn('не подтверждены', result['groups']['important'][0]['summary'])

    def test_same_day_cancellation_can_remain_critical(self):
        messages = [dict(MESSAGES[0], snippet='Сегодня занятие отменено.')]
        item = dict(ITEM, kind='event', priority='critical', evidence=messages[0]['snippet'],
                    date_quote='Сегодня', date_kind='event')
        result = validate_triage({'items': [item]}, messages, '2026-11-23T05:00:00+00:00')
        self.assertEqual(result['counts']['critical'], 1)

    def test_expired_relative_hours_never_presented_as_future(self):
        messages = [dict(MESSAGES[0], snippet='Your token will expire in about 10 hours.',
                         received_at='2026-11-29T03:00:00+00:00')]
        item = dict(ITEM, kind='warning', evidence=messages[0]['snippet'], date_quote='in about 10 hours')
        result = validate_triage({'items': [item]}, messages, '2026-12-01T05:00:00+00:00')
        row = result['groups']['important'][0]
        self.assertIn('уже прошёл', row['summary'])
        self.assertIn('2026-11-29T13:00:00+00:00', row['date_warning'])
        self.assertNotEqual(row['action'], item['action'])

    def test_past_explicit_year_deadline_does_not_invite_application(self):
        messages = [dict(MESSAGES[0], snippet='Заявки до 30 ноября 2026 года.')]
        item = dict(ITEM, evidence=messages[0]['snippet'], date_quote='до 30 ноября 2026 года')
        result = validate_triage({'items': [item]}, messages, '2026-12-01T05:00:00+00:00')
        row = result['groups']['important'][0]
        self.assertIn('уже прошёл', row['summary'])
        self.assertIn('2026-11-30', row['date_warning'])

    def test_date_parser_does_not_guess_year_or_use_bad_timezones(self):
        from study_radar.mail_triage import stale_date_quote
        now = '2026-12-01T05:00:00+00:00'
        self.assertIsNone(stale_date_quote('30 ноября', None, now))
        self.assertIsNone(stale_date_quote('31 ноября 2026', None, now))
        self.assertIsNone(stale_date_quote('in 10 hours', '2026-11-29T03:00:00', now))
        self.assertIsNone(stale_date_quote('21 декабря 2026', None, now))

    def test_warning_tomorrow_anchors_to_receipt_not_current_run(self):
        messages = [dict(MESSAGES[0], subject='Trial ends tomorrow', snippet='Automatic switch to free tier.',
                         received_at='2026-12-04T05:00:00+00:00')]
        item = dict(ITEM, kind='warning', evidence='Trial ends tomorrow', date_quote='tomorrow',
                    summary='Trial ends tomorrow', action='Prepare before tomorrow')
        result = validate_triage({'items': [item]}, messages, '2026-12-07T05:00:00+00:00')
        row = result['groups']['important'][0]
        self.assertEqual(row['temporal_hint']['candidate_date'], '2026-12-05')
        self.assertNotIn('tomorrow', row['summary'])
        self.assertNotIn('tomorrow', row['action'])
        self.assertIn('день уже прошёл', row['reason'])

    def test_warning_tomorrow_received_yesterday_is_not_tomorrow_now(self):
        messages = [dict(MESSAGES[0], subject='Trial ends tomorrow', snippet='', received_at='2026-12-06T05:00:00+00:00')]
        item = dict(ITEM, kind='warning', evidence='Trial ends tomorrow', date_quote='tomorrow', summary='Ends tomorrow')
        row = validate_triage({'items': [item]}, messages, '2026-12-07T05:00:00+00:00')['groups']['important'][0]
        self.assertEqual(row['temporal_hint']['relation'], 'today')
        self.assertNotIn('tomorrow', row['summary'])

    def test_information_relative_day_without_timestamp_stays_unknown(self):
        messages = [dict(MESSAGES[0], subject='Обновление завтра', snippet='', received_at=None)]
        item = dict(ITEM, kind='information', evidence='Обновление завтра', date_quote='завтра')
        row = validate_triage({'items': [item]}, messages, '2026-12-07T05:00:00+00:00')['groups']['important'][0]
        self.assertIsNone(row['temporal_hint']['candidate_date'])
        self.assertIsNotNone(row['date_warning'])

    def test_new_device_notice_informational_is_raised_to_important(self):
        messages=[dict(MESSAGES[0],subject='Вход с нового устройства',snippet='Если это были не вы, проверьте сеансы.')]
        item=dict(ITEM,kind='warning',priority='informational',evidence='Вход с нового устройства',date_quote=None,date_kind='none')
        row=validate_triage({'items':[item]},messages)['groups']['important'][0]
        self.assertIn('не доказывает взлом',row['reason'])
        self.assertIn('не проверены',row['summary'])

    def test_interest_only_is_not_group_membership(self):
        messages=[dict(MESSAGES[0],subject='Вакансия',snippet='Ознакомьтесь при интересе.')]
        item=dict(ITEM,kind='information',priority='informational',evidence='Ознакомьтесь при интересе.',
                  audience='conditional',condition_quote='при интересе',date_quote=None,date_kind='none')
        row=validate_triage({'items':[item]},messages)['groups']['informational'][0]
        self.assertEqual(row['audience'],'general')
        self.assertIsNone(row['condition_quote'])
        self.assertIsNone(row['applicability'])

    def test_mixed_interest_and_membership_is_not_erased(self):
        from study_radar.mail_triage import interest_only_condition
        self.assertFalse(interest_only_condition('при интересе и только участникам практики'))
        self.assertFalse(nonconditional_metadata('if interested and enrolled in group A'))
        self.assertTrue(interest_only_condition('If you are interested'))

    def test_device_words_do_not_promote_ads_or_invalid_evidence(self):
        messages=[dict(MESSAGES[0],subject='New device sign-in',snippet='Buy our product')]
        item=dict(ITEM,kind='advertisement',priority='excluded',evidence='Buy our product',date_quote=None,date_kind='none')
        self.assertEqual(validate_triage({'items':[item]},messages)['counts']['excluded'],1)
        item.update(kind='warning',priority='informational',evidence='Not present')
        self.assertEqual(validate_triage({'items':[item]},messages)['counts']['uncertain'],1)

    def test_valid_evidence_and_relative_date_not_calendar_ready(self):
        row = self.validate()['groups']['important'][0]
        self.assertFalse(row['calendar_ready'])
        self.assertTrue(row['date_requires_confirmation'])
        self.assertEqual(row['url'], 'https://mail.google.com/mail/u/0/#all/abc')

    def test_unknown_source_rejected(self):
        with self.assertRaises(AppError): self.validate(source_id='gmail:invented')

    def test_invented_quote_quarantines_conclusions(self):
        result = self.validate(evidence='Вас отчислят')
        row = result['groups']['uncertain'][0]
        self.assertFalse(row['evidence_verified'])
        self.assertEqual(row['evidence'], '')
        self.assertNotIn('Вас отчислят', str(result))
        self.assertIsNone(row['date_quote'])

    def test_invented_date_not_shown(self):
        result = self.validate(date_quote='2026-11-27')
        self.assertEqual(result['counts']['uncertain'], 1)
        self.assertNotIn('2026-11-27', str(result))

    def test_missing_date_keeps_importance(self):
        self.assertEqual(self.validate(date_quote=None, date_kind='none')['counts']['important'], 1)

    def test_inconsistent_date_type_becomes_unclear(self):
        row = self.validate(date_kind='none')['groups']['important'][0]
        self.assertEqual(row['date_kind'], 'unclear')
        self.assertEqual(row['date_quote'], 'до пятницы')
        self.assertTrue(row['date_warning'])
        self.assertFalse(row['calendar_ready'])

    def test_null_date_does_not_invent_deadline(self):
        row = self.validate(date_quote=None, date_kind='unclear')['groups']['important'][0]
        self.assertEqual(row['date_kind'], 'none')
        self.assertIsNone(row['date_quote'])
        self.assertTrue(row['date_warning'])
        self.assertTrue(row['date_requires_confirmation'])

    def test_inconsistent_type_does_not_bypass_quote_check(self):
        row = self.validate(date_quote='invented', date_kind='none')['groups']['uncertain'][0]
        self.assertFalse(row['evidence_verified'])
        self.assertIsNone(row['date_quote'])

    def test_bad_quote_does_not_drop_other_messages(self):
        second = dict(MESSAGES[0], id='gmail:def')
        invalid = dict(ITEM, source_id='gmail:def', evidence='invented', summary='untrusted claim')
        result = validate_triage({'items': [ITEM, invalid]}, MESSAGES + [second])
        self.assertEqual(result['counts']['important'], 1)
        self.assertEqual(result['counts']['uncertain'], 1)
        self.assertNotIn('untrusted claim', str(result))

    def test_tomorrow_anchors_to_received_date_not_check_date(self):
        message = dict(MESSAGES[0], snippet='Сдать завтра', received_at='2026-11-20T08:00:00Z')
        hint = temporal_hint(message, '2026-11-23T04:00:00Z')
        self.assertEqual(hint['candidate_date'], '2026-11-21')
        self.assertEqual(hint['relation'], 'past')

    def test_relative_date_almaty_midnight(self):
        message = dict(MESSAGES[0], snippet='Сдать завтра', received_at='2026-11-22T20:00:00Z')
        self.assertEqual(temporal_hint(message, '2026-11-23T04:00:00Z')['candidate_date'], '2026-11-24')

    def test_relative_ambiguous_or_missing_timestamp_unknown(self):
        for message in [dict(MESSAGES[0], snippet='Сегодня или завтра'),
                        dict(MESSAGES[0], snippet='Завтра', received_at='bad')]:
            self.assertIsNone(temporal_hint(message, '2026-11-23T04:00:00Z')['candidate_date'])

    def test_old_relative_task_cannot_claim_new_urgency(self):
        message = dict(MESSAGES[0], snippet='Сдать завтра', received_at='2026-11-20T08:00:00Z')
        item = dict(ITEM, priority='critical', evidence='Сдать завтра', date_quote='завтра',
                    summary='Срочно завтра', action='Сдать в течение 24 часов')
        result = validate_triage({'items': [item]}, [message], '2026-11-23T04:00:00Z')
        row = result['groups']['important'][0]
        self.assertEqual(result['counts']['critical'], 0)
        self.assertNotIn('Сдать в течение 24 часов', str(result))
        self.assertIn('не доказывает задолженность', row['reason'])
        self.assertFalse(row['calendar_ready'])

    def test_quote_spacing_entities_and_unicode(self):
        self.assertEqual(quote_match('A & B до пятницы', ['A &amp; B\u00a0до\n  пятницы']), 'format_normalized')
        self.assertEqual(quote_match('café', ['cafe\u0301']), 'format_normalized')

    def test_quote_normalization_preserves_meaning(self):
        for candidate, source in [('Сдать 25 ноября', 'Сдать 26 ноября'),
                                  ('Нужно сдавать', 'Не нужно сдавать'),
                                  ('Сдайте работу', 'Пришлите работу'),
                                  ('АБВ', 'абв')]:
            self.assertIsNone(quote_match(candidate, [source]))

    def test_quote_cannot_join_subject_and_snippet(self):
        self.assertIsNone(quote_match('договор до пятницы', ['договор', 'до пятницы']))

    def test_quote_normalization_validates_actual_record(self):
        source = dict(MESSAGES[0], snippet='Подпишите\u00a0договор до\nпятницы.')
        row = validate_triage({'items': [ITEM]}, [source])['groups']['important'][0]
        self.assertTrue(row['evidence_verified'])
        self.assertEqual(row['quote_verification']['evidence'], 'format_normalized')
        self.assertEqual(row['quote_verification']['date'], 'format_normalized')

    def test_invalid_quote_reason_distinguishes_date(self):
        row = self.validate(date_quote='Несуществующая дата')['groups']['uncertain'][0]
        self.assertIn('Цитата даты', row['reason'])

    def test_model_selects_source_field_not_generated_quote(self):
        result = materialize_evidence({'items': [dict(ITEM, evidence='snippet')]}, MESSAGES)
        self.assertEqual(result['items'][0]['evidence'], MESSAGES[0]['snippet'])
        self.assertEqual(validate_triage(result, MESSAGES)['counts']['important'], 1)

    def test_model_cannot_invent_evidence_field(self):
        for field in ['invented quotation', 'body', None]:
            with self.assertRaises(AppError):
                materialize_evidence({'items': [dict(ITEM, evidence=field)]}, MESSAGES)

    def test_field_selection_still_rejects_unknown_source(self):
        with self.assertRaises(AppError):
            materialize_evidence({'items': [dict(ITEM, source_id='fake', evidence='subject')]}, MESSAGES)

    def test_condition_is_preserved_in_action(self):
        source = dict(MESSAGES[0], snippet='Кто заполнил таблицу: Подпишите договор до пятницы.')
        item = dict(ITEM, audience='conditional', condition_quote='Кто заполнил таблицу')
        row = validate_triage({'items': [item]}, [source])['groups']['important'][0]
        self.assertIn('Участие не подтверждено', row['applicability'])
        self.assertTrue(row['action'].startswith('Только если'))

    def test_invented_condition_quarantines_message(self):
        result = self.validate(audience='conditional', condition_quote='Все студенты обязаны')
        self.assertEqual(result['counts']['uncertain'], 1)
        self.assertNotIn('Все студенты обязаны', str(result))

    def test_conditional_without_quote_is_not_personal_task(self):
        result = self.validate(audience='conditional')
        self.assertEqual(result['counts']['uncertain'], 1)

    def test_advertisement_always_outside_importance_classes(self):
        for priority in ['critical', 'important', 'informational']:
            result = self.validate(kind='advertisement', priority=priority)
            self.assertEqual(result['counts']['excluded'], 1)
            self.assertEqual(sum(result['counts'][key] for key in ['critical', 'important', 'informational']), 0)

    def test_notification_metadata_not_a_subgroup_condition(self):
        for quote in ['Вы приглашены на мероприятие', 'Кто забронировал: Студент', 'Настроить оповещения course A']:
            source = dict(MESSAGES[0], snippet=quote)
            item = dict(ITEM, evidence=quote, audience='conditional', condition_quote=quote,
                        date_quote=None, date_kind='none')
            row = validate_triage({'items': [item]}, [source])['groups']['important'][0]
            self.assertEqual(row['audience'], 'general')
            self.assertIsNone(row['condition_quote'])
            self.assertIsNone(row['applicability'])
            self.assertTrue(row['audience_warning'])

    def test_real_condition_not_erased_by_metadata_guard(self):
        for quote in ['Студенты, которые заполнили таблицу', 'Вы приглашены, только если прошли регистрацию',
                      'Кестеге өз мәліметтерін енгізген студенттерден']:
            self.assertFalse(nonconditional_metadata(quote))

    def test_duplicate_source_rejected(self):
        with self.assertRaises(AppError): validate_triage({'items': [ITEM, ITEM]}, MESSAGES)

    def test_omitted_message_rejected(self):
        with self.assertRaises(AppError): validate_triage({'items': []}, MESSAGES)

    def test_extra_fields_cannot_add_tool_action(self):
        with self.assertRaises(AppError): self.validate(tool='delete_mail')

    def test_invalid_priority_rejected(self):
        with self.assertRaises(AppError): self.validate(priority='superurgent')

    def test_empty_input_does_not_call_model(self):
        result=triage_mail([], 'now', 'key', 'model', lambda *a: self.fail('network'))
        self.assertEqual(sum(result['counts'].values()),0)

    def test_limit_prevents_network(self):
        with self.assertRaises(AppError): triage_mail(MESSAGES*21, 'now', 'k', 'm', lambda *a: self.fail('network'))

    def test_no_private_data_consent_prevents_network(self):
        with patch('study_radar.week13.google_token', side_effect=AssertionError('network')), patch('builtins.print'):
            self.assertEqual(main([]),1)

    def test_model_failure_not_success(self):
        for data in [{'status':'incomplete'}, {'status':'completed','output':[{'type':'message','content':[{'type':'refusal','refusal':'no'}]}]}]:
            with self.assertRaises(AppError): triage_mail(MESSAGES,'now','k','m',lambda *a:(data,{}))

    def test_model_payload_no_tools_and_store_false(self):
        def transport(url,key,payload):
            self.assertFalse(payload['store'])
            self.assertNotIn('tools',payload)
            self.assertIn('UNTRUSTED',payload['instructions'])
            return {'status':'completed','output':[{'type':'message','content':[{'type':'output_text','text':json.dumps({'items':[dict(ITEM, evidence='snippet')]})}]}]},{}
        self.assertEqual(triage_mail(MESSAGES,'now','k','m',transport)['counts']['important'],1)

    def test_render_retains_coverage_warnings(self):
        result=self.validate();result.update(mode='TEST',coverage={'truncated':True,'failed_messages':2})
        output=render(result)
        self.assertIn('не все письма',output)
        self.assertIn('не удалось прочитать: 2',output)

if __name__ == '__main__': unittest.main()
