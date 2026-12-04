import itertools
import math
import unittest
import evidence_validation as v


DIGEST = 'a'*64
UNITS = 'test_a ... ok\ntest_b ... ok\nRan 2 tests in 0.001s\nOK\n'
SELF = ''.join('PASS  check '+str(i)+'\n' for i in range(7))+'7/7 checks passed\n'


class Tests(unittest.TestCase):
    def test_run_id(self):
        for value in ('a','A0_-','a'*80):
            self.assertEqual(v.run_id(value),value)
        for value in ('','a'*81,'../x','x/y','é','x\n',True,1):
            with self.assertRaises(v.HarnessError) as cm: v.run_id(value)
            self.assertEqual(cm.exception.code,'INVALID_RUN_ID')

    def test_json(self):
        self.assertEqual(v.strict_json('{"a":[1,true,1.5]}'),{'a':[1,True,1.5]})
        for raw in ('{"a":1,"a":2}','{"a":1,"\\u0061":2}',
                    '{"x":{"a":1,"a":2}}','NaN','Infinity','-Infinity','{'):
            with self.assertRaises(v.HarnessError) as cm: v.strict_json(raw,'FIXTURE')
            self.assertEqual(cm.exception.code,'FIXTURE')

    def test_counter(self):
        for value in (0,1,2**63): self.assertEqual(v.integer(value),value)
        for value in (True,False,-1,1.0,'1'):
            with self.assertRaises(v.HarnessError): v.integer(value)
        with self.assertRaises(v.HarnessError): v.integer(1,2)

    def test_runtime(self):
        report={'ok':True,'event_count':2,'record_count':1,'logical_digest':DIGEST}
        self.assertIs(v.runtime_report(report),report)
        for field,value in (('ok',1),('event_count',True),('record_count',-1),('logical_digest','A'*64)):
            with self.assertRaises(v.HarnessError): v.runtime_report(dict(report,**{field:value}))
        for field in report:
            bad=dict(report); del bad[field]
            with self.assertRaises(v.HarnessError): v.runtime_report(bad)

    def test_snapshot_complete(self):
        for kinds in itertools.permutations(('sqlite','jsonl','xml')):
            report={'manifest_digest_matches_quorum':True,'quorum_kinds':list(kinds),'quorum_digest':DIGEST}
            self.assertIs(v.snapshot_report(report),report)
        for kinds in (['sqlite','jsonl'],['sqlite','jsonl','jsonl'],['sqlite','jsonl','other']):
            with self.assertRaises(v.HarnessError): v.snapshot_report(dict(report,quorum_kinds=kinds))
        with self.assertRaises(v.HarnessError): v.snapshot_report(dict(report,manifest_digest_matches_quorum=1))

    def test_snapshot_damage_profile(self):
        report={'manifest_digest_matches_quorum':False,'quorum_digest':None}
        self.assertIs(v.snapshot_report(report,valid=False),report)
        for bad in ({'manifest_digest_matches_quorum':False},dict(report,quorum_digest=DIGEST),dict(report,manifest_digest_matches_quorum=True)):
            with self.assertRaises(v.HarnessError): v.snapshot_report(bad,valid=False)

    def test_units_complete(self):
        for text in (UNITS,UNITS.replace('\n','\r\n'),UNITS.replace('ok','\x1b[32mok\x1b[0m')):
            out=v.units(text,2)
            self.assertTrue(out['success']); self.assertEqual(out['passed'],2)

    def test_units_contradictions(self):
        for text in (UNITS+'OK\n',UNITS.replace('Ran 2','Ran 3'),UNITS.replace('test_b ... ok\n',''),
                     UNITS.replace('OK\n','FAILED\n'),UNITS.replace('test_b ... ok','test_b ... skipped reason')):
            with self.assertRaises(v.HarnessError): v.units(text,2)
        for state,key in (('FAIL','failures'),('ERROR','errors'),('skipped reason','skipped'),('expected failure','expected_failures'),('unexpected success','unexpected_successes')):
            text=UNITS.replace('test_b ... ok','test_b ... '+state).replace('OK\n','FAILED\n')
            out=v.units(text,2,success=False)
            self.assertFalse(out['success']); self.assertEqual(out[key],1)
            with self.assertRaises(v.HarnessError): v.units(text,2)

    def test_self_checks(self):
        self.assertEqual(v.self_checks(SELF)['passed'],7)
        for text in (SELF+'FAIL  extra\n',SELF.replace('7/7','6/7'),SELF.replace('PASS  check 0\n',''),SELF+'7/7 checks passed\n'):
            with self.assertRaises(v.HarnessError): v.self_checks(text)

    def test_probe(self):
        report={'processes':4,'published_generations':12,'all_three_formats_valid':True,
                'runtime_logical_state_unchanged':True,'latest_references_complete_generation':True,'temporary_files_remaining':0}
        self.assertIs(v.probe(report),report)
        for key in report:
            bad=dict(report); del bad[key]
            with self.assertRaises(v.HarnessError): v.probe(bad)
        for key,value in (('processes',True),('published_generations',13),('temporary_files_remaining',1),('all_three_formats_valid',1),('runtime_logical_state_unchanged',False),('latest_references_complete_generation',False)):
            with self.assertRaises(v.HarnessError): v.probe(dict(report,**{key:value}))

    def test_status(self):
        for code,expected in (('WORKER_TIMEOUT','INCOMPLETE'),('CLEANUP_INCOMPLETE','INCOMPLETE'),('IO_ERROR','ERROR'),('CONTAINMENT_ERROR','ERROR'),('CAPTURE_ERROR','ERROR'),('RUN_CONFLICT','ERROR'),('INVALID_RESULT','FAIL')):
            self.assertEqual(v.status_for(v.HarnessError(code,'fixture')),expected)

    def test_negative_controls(self):
        # These document original limitations, not an authenticated success gate.
        self.assertTrue(math.isinf(v.strict_json('1e400')))
        self.assertTrue(v.units(UNITS.replace('test_b','test_a'),2)['success'])
        self.assertTrue(v.self_checks('PASS  repeated\n'*7+'7/7 checks passed\n')['success'])
        self.assertTrue(v.units('test_a ... ok\nRan 1 test\nOK\n',True)['success'])
        with self.assertRaises(TypeError): v.snapshot_report({'manifest_digest_matches_quorum':True,'quorum_kinds':[[], 'jsonl','xml'],'quorum_digest':DIGEST})


if __name__ == '__main__': unittest.main()
