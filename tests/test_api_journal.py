import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from urllib.error import HTTPError

from differential_feedback.api_journal import archive_call,prepare_archive
from differential_feedback.openai_generation import APIRequestError,post_once
from differential_feedback.spend_ledger import DurableSender,SpendLedger
from test_spend_ledger import CONFIG


class APIJournalTests(unittest.TestCase):
    def test_prior_response_survives_later_provider_rejection_without_retry(self):
        with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as folder:
            ledger=SpendLedger(Path(folder)/'ledger.jsonl');calls=[]
            def transport(payload,key):
                calls.append(payload)
                if len(calls)>1:raise APIRequestError(400,'invalid_json_schema',detail='bad schema test-secret',param='text.format.schema')
                return {'id':'response_saved','model':CONFIG.model,'usage':{'input_tokens':10,'output_tokens':20},
                        'output':[{'text':'paid candidate retained'}]}
            sender=DurableSender(ledger,'issue',CONFIG,'test-secret',transport=transport,archive_requests=True)
            sender({'input':'first'})
            with self.assertRaises(APIRequestError):sender({'input':'second'})
            directory=Path(folder)/'request_records'
            responses=list(directory.glob('*.response.json'));failures=list(directory.glob('*.failure.json'))
            self.assertEqual(len(responses),1);self.assertEqual(len(failures),1)
            self.assertIn('paid candidate retained',responses[0].read_text())
            failure=json.loads(failures[0].read_bytes())
            self.assertEqual(failure['http_status'],400)
            self.assertEqual(failure['provider_param'],'text.format.schema')
            self.assertNotIn('test-secret',failures[0].read_text())
            self.assertEqual(len(calls),2);self.assertIsNotNone(ledger.state().pending_id)
            with self.assertRaisesRegex(RuntimeError,'reconcile'):sender({'input':'not sent'})
            self.assertEqual(len(calls),2)

    def test_response_is_durable_before_settlement_and_unknown_usage_is_retained(self):
        with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as folder:
            ledger=SpendLedger(Path(folder)/'ledger.jsonl')
            sender=DurableSender(ledger,'issue',CONFIG,'test-secret',archive_requests=True,
                transport=lambda *_:{'model':CONFIG.model,'output':'response without usage'})
            with self.assertRaisesRegex(RuntimeError,'uncertain pricing'):sender({'input':'request'})
            record=next((Path(folder)/'request_records').glob('*.response.json'))
            self.assertEqual(json.loads(record.read_bytes())['response']['output'],'response without usage')
            self.assertIsNotNone(ledger.state().pending_id)

    def test_unknown_exception_message_is_not_archived(self):
        with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as folder:
            def transport(*_):raise RuntimeError('private arbitrary exception test-secret')
            sender=DurableSender(SpendLedger(Path(folder)/'ledger.jsonl'),'issue',CONFIG,'test-secret',
                                 transport=transport,archive_requests=True)
            with self.assertRaises(RuntimeError):sender({'input':'request'})
            raw=next((Path(folder)/'request_records').glob('*.failure.json')).read_text()
            self.assertNotIn('private arbitrary',raw);self.assertNotIn('test-secret',raw)

    def test_archive_is_exclusive_and_redacts_nested_key_values(self):
        with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as folder:
            directory=prepare_archive(Path(folder))
            path=archive_call(directory,'a'*32,'request',{'nested':[{'value':'prefix test-secret suffix'}]},'test-secret')
            self.assertNotIn('test-secret',path.read_text())
            with self.assertRaises(FileExistsError):archive_call(directory,'a'*32,'request',{},'test-secret')
            with self.assertRaises(ValueError):archive_call(directory,'../outside','request',{},'test-secret')

    def test_provider_detail_is_available_without_exposing_it_in_console_error(self):
        secret='test-secret';body=json.dumps({'error':{'code':'invalid_json_schema',
            'param':'text.format.schema','message':'enum rejected '+secret}}).encode()
        def opener(*args,**kwargs):raise HTTPError('https://api.openai.com/v1/responses',400,'Bad request',{},io.BytesIO(body))
        with self.assertRaises(APIRequestError) as caught:post_once({'model':CONFIG.model},secret,opener=opener)
        self.assertNotIn(secret,str(caught.exception));self.assertNotIn('enum rejected',str(caught.exception))
        self.assertIn('enum rejected',caught.exception.detail)
        self.assertNotIn(secret,caught.exception.detail)

    def test_archive_failure_before_network_cannot_send_a_request(self):
        with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as folder:
            ledger=SpendLedger(Path(folder)/'ledger.jsonl')
            with patch('differential_feedback.spend_ledger.archive_call',side_effect=OSError('disk failure')), \
                    patch('builtins.print'):
                transport=lambda *_:self.fail('network call after failed archive')
                sender=DurableSender(ledger,'issue',CONFIG,'test-secret',transport=transport,archive_requests=True)
                with self.assertRaises(OSError):sender({'input':'request'})
            self.assertIsNotNone(ledger.state().pending_id)


if __name__=='__main__':unittest.main()
